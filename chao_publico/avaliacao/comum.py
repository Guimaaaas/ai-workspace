"""Peças compartilhadas da avaliação: pastas, casos, cliente da API e chamadas com saída em JSON.

Os resultados ficam em chao_publico/dados/avaliacao/ (fora do Git): laudos da fase A podem trazer nome de
pessoa física, e é justamente isso que a métrica de violações procura.
"""

import json
import os
import re
import sys
from pathlib import Path

import anthropic

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parent))  # agentes.py e fontes.py ficam em chao_publico/

import agentes  # noqa: E402
import fontes  # noqa: E402

SAIDA = RAIZ.parent / "dados" / "avaliacao"
FASES = ("A", "B", "C", "D", "C2", "D2", "D3")
NOMES_FASE = {"A": "Claude puro (só o pedido, só web)", "B": "Claude com o nosso prompt (só web)",
              "C": "Chão Público sem revisor", "D": "Chão Público completo",
              # versão 2: vínculo lote-imóvel, leis lidas, datas e contas marcadas, links clicáveis, revisor focado
              "C2": "Chão Público v2 sem revisor", "D2": "Chão Público v2: correção sobre o laudo da C2",
              # D3: a regra 7b (conferencia.py) decide se o laudo da C2 sai direto ou passa pela correção da D2
              "D3": "Chão Público v2 com a regra 7b: revisor só se a regra acusar"}

# o verificador deve ser um modelo DIFERENTE do que gerou os laudos (cuidado 2.4.2)
MODELO_VERIFICADOR = "claude-sonnet-5-5"

FASES_MANUAIS = ("A",)  # com --manual: à mão no claude.ai, como no piloto (no E1, automática)
PROMPT_FASE_B = RAIZ / "prompt_fase_b.md"  # o nosso prompt; o pedido do caso entra no lugar de {pedido}

# campos que a cobertura mede (2.3). Cada caso diz quais espera em casos.json.
CAMPOS = {
    "identificacao": "endereço, lote ou inscrição que identifica o imóvel",
    "natureza_dono": "se é público ou privado e quem é o dono (órgão, empresa ou 'pessoa física')",
    "area": "área do terreno ou construída, pavimentos",
    "situacao_uso": "se está desocupado, subutilizado, em uso; desde quando",
    "iptu_historico": "valor venal ou IPTU lançado em algum ano",
    "aliquota": "alíquota efetiva ou indício de IPTU progressivo",
    "divida_iptu": "dívida de IPTU ou dívida ativa do imóvel",
    "peuc_lei": "lei municipal de PEUC / IPTU progressivo, Plano Diretor",
    "peuc_imovel": "se este imóvel foi notificado ou está no PEUC",
    "gasto_publico": "gasto público atribuído ao imóvel (vigilância, manutenção, aluguel)",
    "cadastro_uniao": "presença no cadastro de imóveis da União (SPU), RIP",
    "inundacao": "suscetibilidade a inundação ou risco geológico no local",
    "conservacao": "estado de conservação, incêndio, interdição",
    "entorno": "infraestrutura, transporte e serviços do entorno",
    "base_legal": "normas citadas (CF, Estatuto da Cidade, leis)",
    "outro": "fato verificável que não cabe nos campos acima",
}


def carregar_casos():
    """Os casos de casos.json (o piloto) ou do arquivo que a variável CASOS indicar (CASOS=casos_e1.json)."""
    arquivo = os.environ.get("CASOS", "casos.json")
    casos = json.loads((RAIZ / arquivo).read_text(encoding="utf-8"))["casos"]
    for c in casos:
        faltando = [k for k in ("id", "imovel", "pedido", "campos_esperados") if not c.get(k)]
        if faltando or "PREENCHER" in json.dumps(c, ensure_ascii=False):
            raise SystemExit(f"casos.json: o caso {c.get('id')!r} está incompleto ({faltando or 'PREENCHER'})")
        invalidos = set(c["campos_esperados"]) - set(CAMPOS)
        if invalidos:
            raise SystemExit(f"casos.json: campos desconhecidos em {c['id']}: {sorted(invalidos)}")
    return casos


def pasta(*partes):
    p = SAIDA.joinpath(*partes)
    p.mkdir(parents=True, exist_ok=True)
    return p


def ler_json(caminho, padrao=None):
    caminho = Path(caminho)
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else padrao


def gravar_json(caminho, obj):
    Path(caminho).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def cliente(api=False):
    """Padrão: modo assinatura (login do Claude Code). Com api=True, a chave em ANTHROPIC_API_KEY ou no .env."""
    if not api:
        import assinatura as mod
        return mod.Assinatura()
    chave = fontes.ler_env().get("ANTHROPIC_API_KEY")
    return anthropic.Anthropic(api_key=chave) if chave else anthropic.Anthropic()


def eh_assinatura(client):
    return not isinstance(client, anthropic.Anthropic)


def contexto():
    env = fontes.ler_env()
    return fontes.Contexto(env.get("PORTAL_TRANSPARENCIA_CHAVE"), chave_dados_gov=env.get("DADOS_GOV_TOKEN"))


def chamar_json(client, modelo, system, mensagem, schema, uso, esforco="medium", max_tokens=16000):
    """Uma chamada sem ferramentas com saída validada pelo esquema (structured outputs). Devolve o dict.

    No modo assinatura não há structured outputs: o esquema vai no prompt e o JSON é lido da resposta.
    """
    if eh_assinatura(client):
        chave = next(iter(schema["properties"]))
        agente = agentes.Agente("json", f"{system}\n\nResponda SÓ com um objeto JSON válido, sem texto antes ou "
                                f"depois, neste esquema:\n{json.dumps(schema, ensure_ascii=False)}", [], esforco)
        texto = agentes.rodar_agente(client, modelo, agente, mensagem, contexto(), uso, silencioso)
        res = json_do_texto(texto, chave)
        if res is None:
            raise RuntimeError(f"a resposta não trouxe o JSON esperado: {texto[:300]!r}")
        return res
    params = dict(model=modelo, max_tokens=max_tokens, system=system,
                  messages=[{"role": "user", "content": mensagem}],
                  output_config={"effort": esforco, "format": {"type": "json_schema", "schema": schema}})
    if modelo != "claude-haiku-5-5":
        params.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    with client.beta.messages.stream(**params) as fluxo:
        resp = fluxo.get_final_message()
    uso.somar(resp.usage)
    if resp.stop_reason == "refusal":
        raise agentes.Recusa(getattr(resp.stop_details, "explanation", None) or "o modelo recusou")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("a resposta foi cortada (max_tokens): divida o laudo ou aumente o limite")
    texto = "".join(b.text for b in resp.content if b.type == "text")
    return json.loads(texto)


def json_do_texto(texto, chave=None):
    """Último objeto JSON (com `chave`, se dada) dentro de um texto livre, ou None."""
    dec, achado = json.JSONDecoder(), None
    for m in re.finditer(r"\{", texto or ""):
        try:
            o, _ = dec.raw_decode(texto, m.start())
        except json.JSONDecodeError:
            continue
        if isinstance(o, dict) and (chave is None or chave in o):
            achado = o
    return achado


def obj(props, req=None):
    return {"type": "object", "properties": props, "required": req or list(props), "additionalProperties": False}


def silencioso(*_):
    pass


def log(etapa, nome, dados=None):
    if etapa in ("ferramenta", "web"):
        print(f"    · {nome}", flush=True)
    elif etapa == "aviso":
        print(f"    ! {nome}: {dados}", flush=True)
    elif etapa == "regra_7b":
        n = len(dados["problemas"])
        print(f"    regra 7b: {n} número(s) sem fonte" + (" → revisor" if n else " → laudo sai sem revisor"), flush=True)
