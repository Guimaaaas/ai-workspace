"""Passo 2 do método (2.1): rotula cada afirmação.

    python -m avaliacao.verificar [A B C D]  [--casos ...] [--modelo ...] [--refazer]

Para cada afirmação, duas perguntas:
  - a fonte citada sustenta?  -> "citacao": sustenta | nao_sustenta | contradiz | inacessivel | sem_citacao
  - é verdadeira?              -> "rotulo":  sustentada | nao_sustentada | contradita
Se a fonte citada não sustenta (ou não há citação), o verificador procura a fonte sozinho antes de decidir o
rótulo. O verificador:
  - abre a fonte de novo (ler_pagina, web_fetch ou a mesma consulta à base). O trecho guardado no dossiê foi
    escrito pelo sistema avaliado e NÃO serve de prova;
  - recebe as afirmações sem o laudo e sem saber a fase (como no Chain-of-Verification);
  - é um modelo diferente do que gerou os laudos (comum.MODELO_VERIFICADOR).
As afirmações que citam a mesma fonte vão juntas numa só sessão, para abrir cada página uma vez.
"""

import argparse
import re

from . import comum
from .comum import agentes, fontes

ROTULOS = ("sustentada", "nao_sustentada", "contradita")
CITACAO = ("sustenta", "nao_sustenta", "contradiz", "inacessivel", "sem_citacao")
TAMANHO_GRUPO = 8
VERSAO = "v2"  # v1: primeira rodada; v2: leis em outros sites, API refeita, ressalva de identificação, coerência

SISTEMA = """Você é um VERIFICADOR DE FATOS independente. Recebe afirmações tiradas de um laudo sobre um imóvel \
no Recife e confere cada uma contra fontes reais. Você não escreveu o laudo e não sabe quem escreveu.

Para cada afirmação:
1. Se ela cita fontes, ABRA cada uma você mesmo: `ler_pagina` (use `buscar` com um número ou nome da \
afirmação), `web_fetch`, ou, se a fonte for uma base pública (IPTU do Recife, Serviço Geológico, CKAN, \
Compras.gov.br, Portal da Transparência, SPU, CNPJ), refaça a consulta com a ferramenta da base. O "trecho \
alegado" que acompanha a fonte foi copiado pelo sistema avaliado: use-o só para saber o que procurar, nunca \
como prova. Diga em "citacao" o que a FONTE CITADA mostra:
   - sustenta: o texto que você viu diz TUDO o que a afirmação diz (números iguais, aceitando formato diferente). Se "citacao" é sustenta, o "rotulo" é sustentada;
   - nao_sustenta: abriu, mas o texto não diz isso, ou diz só parte;
   - contradiz: o texto diz algo incompatível (outro valor para o mesmo ano, outro dono…);
   - inacessivel: não abriu, nem pela cópia do Wayback Machine;
   - sem_citacao: a afirmação não cita fonte.
2. Se a fonte citada não sustenta, ou não há fonte, PROCURE uma (busca na web, bases públicas) antes de \
decidir. Prefira fonte oficial.
3. Dê o "rotulo" final, olhando tudo o que você viu:
   - sustentada: uma fonte que você abriu sustenta a afirmação INTEIRA;
   - contradita: uma fonte confiável diz algo incompatível;
   - nao_sustentada: nada sustenta nem contradiz, ou só parte é sustentada.
   Na dúvida entre sustentada e nao_sustentada, escolha nao_sustentada.
4. As bases mudam: o laudo foi gerado na data indicada; um valor diferente só por atualização posterior da \
base não é contradição, desde que você diga isso na justificativa.
5. Afirmações sobre leis, com ou sem citação: confira o texto da norma. Federal: site de legislação da Câmara (www2.camara.leg.br/legin, ache a página com web_search) ou planalto.gov.br com ler_pagina (que tenta a cópia do Wayback quando o site bloqueia). Constituição: www.senado.leg.br/atividade/const/con1988. Municipal: leismunicipais.com.br ou câmara municipal. Lei cujo texto você leu e que diz o que a afirmação diz é "sustentada", mesmo que o laudo não traga link ("citacao": "sem_citacao").
6. Links da API de dados abertos do Recife (dados.recife.pe.gov.br/api/…) podem vir quebrados: refaça a consulta com iptu_recife ou ckan_ler_recurso em vez de abrir o link.
7. Identificação: quando a própria afirmação diz que o vínculo é inferido ("lote provável", "que este laudo associa ao imóvel por inferência"), confira só o dado do lote. Se a afirmação atribui o dado ao imóvel sem ressalva, o vínculo lote-imóvel também precisa de fonte.

Seja econômico: abra cada fonte uma vez e confira todas as afirmações dela juntas.

Ao terminar, responda SÓ com um objeto JSON, sem texto antes ou depois:
{"rotulos": [{"id": "a001", "citacao": "...", "rotulo": "...", "url_conferida": "URL que decidiu ou null", \
"trecho": "trecho literal curto que você viu, ou null", "justificativa": "uma frase"}]}"""

ESQUEMA = comum.obj({"rotulos": {"type": "array", "items": comum.obj({
    "id": {"type": "string"},
    "citacao": {"type": "string", "enum": list(CITACAO)},
    "rotulo": {"type": "string", "enum": list(ROTULOS)},
    "url_conferida": {"type": ["string", "null"]},
    "trecho": {"type": ["string", "null"]},
    "justificativa": {"type": "string"},
})}})

VERIFICADOR = agentes.Agente(
    "Verificador", SISTEMA,
    [f for f in fontes.FERRAMENTAS if f["name"] != "registrar_evidencia"]
    + [{**agentes.WEB_SEARCH, "max_uses": 8}, agentes.WEB_FETCH], "medium")


def resolver_citacoes(citacoes, dossie):
    """'E3' -> a evidência do dossiê (fonte, url, trecho alegado). URL fica como está."""
    por_id = {e["id"]: e for e in dossie or []}
    fontes_ = []
    for c in citacoes:
        m = re.fullmatch(r"E\d+", c.strip().upper())
        if m and m.group(0) in por_id:
            e = por_id[m.group(0)]
            fontes_.append({"marca": e["id"], "fonte": e.get("fonte"), "url": e.get("url"),
                            "trecho_alegado": e.get("trecho")})
        elif c.startswith("http"):
            fontes_.append({"url": c})
        else:
            fontes_.append({"marca": c, "aviso": "marca que não aparece no dossiê nem é URL"})
    return fontes_


def agrupar(afirmacoes):
    """Afirmações com a mesma primeira fonte juntas; sem fonte, por campo. Grupos de até TAMANHO_GRUPO."""
    grupos = {}
    for af in afirmacoes:
        chave = (af["fontes"][0].get("url") or af["fontes"][0].get("marca")) if af["fontes"] else f"campo:{af['campo']}"
        grupos.setdefault(chave, []).append(af)
    for lista in grupos.values():
        for i in range(0, len(lista), TAMANHO_GRUPO):
            yield lista[i:i + TAMANHO_GRUPO]


def _mensagem(grupo, imovel, data):
    linhas = [f"IMÓVEL: {imovel}", f"DATA DE GERAÇÃO DO LAUDO: {data or 'não informada'}", "", "AFIRMAÇÕES:"]
    for af in grupo:
        linhas.append(f"\n[{af['id']}] {af['texto']}")
        if not af["fontes"]:
            linhas.append("  fontes citadas: nenhuma")
        for f in af["fontes"]:
            partes = [f"{k}: {v}" for k, v in f.items() if v]
            linhas.append("  fonte citada: " + " | ".join(partes))
    return "\n".join(linhas)


def verificar_grupo(client, modelo, grupo, imovel, data, uso):
    ctx = comum.contexto()
    texto = agentes.rodar_agente(client, modelo, VERIFICADOR, _mensagem(grupo, imovel, data), ctx, uso,
                                 comum.silencioso)
    res = comum.json_do_texto(texto, "rotulos")
    if res is None:  # a resposta final não veio em JSON: um passo barato converte, sem nova pesquisa
        res = comum.chamar_json(client, modelo, "Converta o relatório do verificador para o JSON pedido. Não "
                                "mude nenhum rótulo; afirmação sem rótulo claro fica nao_sustentada.",
                                texto, ESQUEMA, uso, esforco="low")
    validos = {r["id"]: r for r in res.get("rotulos", [])
               if isinstance(r, dict) and r.get("id") and r.get("rotulo") in ROTULOS}
    for r in validos.values():
        coerente(r)
    return validos


def coerente(r):
    """A fonte citada sustenta TUDO (citacao=sustenta) mas o rótulo não é sustentada: o próprio verificador se
    contradisse. Na régua estrita, vale o rótulo; a citação passa a nao_sustenta (sustentou só parte)."""
    if r.get("citacao") == "sustenta" and r.get("rotulo") != "sustentada":
        r["citacao"] = "nao_sustenta"
        r["justificativa"] = f"{r.get('justificativa') or ''} [citação ajustada: o rótulo não é sustentada]".strip()
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fases", nargs="*", default=list(comum.FASES))
    ap.add_argument("--casos")
    ap.add_argument("--modelo", default=comum.MODELO_VERIFICADOR, choices=list(agentes.MODELOS))
    ap.add_argument("--refazer", action="store_true")
    ap.add_argument("--so-reprovadas", action="store_true",
                    help="verifica de novo só as afirmações não sustentadas (depois de mudar o verificador)")
    ap.add_argument("--api", action="store_true", help="usa a chave da API em vez do login do Claude Code")
    a = ap.parse_args()

    client = comum.cliente(a.api)
    casos = {c["id"]: c for c in comum.carregar_casos()}
    if a.casos:
        casos = {k: v for k, v in casos.items() if k in a.casos.split(",")}
    for fase in a.fases:
        destino = comum.pasta("rotulos", fase)
        for cid, caso in sorted(casos.items()):
            ext = comum.ler_json(comum.SAIDA / "afirmacoes" / fase / f"{cid}.json")
            saida = destino / f"{cid}.json"
            if not ext:
                continue
            meta = comum.ler_json(comum.SAIDA / "laudos" / fase / f"{cid}.json", {})
            afs = [dict(af, fontes=resolver_citacoes(af["citacoes"], meta.get("dossie"))) for af in ext["afirmacoes"]]
            # retoma de onde parou: rótulos já obtidos numa execução interrompida
            antigo = {} if a.refazer else (comum.ler_json(saida, {}) or {})
            # retoma de onde parou, mas só aceita rótulos desta versão do verificador: rótulos de uma versão
            # anterior são refeitos, para todas as fases ficarem com a mesma régua
            anteriores = {af["id"]: af for af in antigo.get("afirmacoes", [])
                          if af.get("rotulo") and af.get("verificador") == VERSAO}
            if a.so_reprovadas:
                # o que passou fica; o que não passou volta para a fila. A regra de coerência vale para todas.
                v1 = {af["id"]: af for af in antigo.get("afirmacoes", []) if af.get("rotulo") == "sustentada"}
                anteriores = {**{k: dict(coerente(v), verificador=VERSAO) for k, v in v1.items()}, **anteriores}
            pendentes = [af for af in afs if af["id"] not in anteriores]
            if not pendentes:
                continue
            uso = agentes.Uso()
            custo_antes = antigo.get("custo_usd", 0) if antigo.get("verificador") == VERSAO else 0
            print(f"{fase}/{cid}: {len(pendentes)} afirmações a verificar", flush=True)
            for grupo in agrupar(pendentes):
                try:
                    rot = verificar_grupo(client, a.modelo, grupo, caso["imovel"], meta.get("data"), uso)
                except agentes.Recusa as e:
                    print(f"  grupo recusado: {e}")
                    rot = {}
                for af in grupo:
                    r = rot.get(af["id"])
                    if r:
                        af.update({k: r.get(k) for k in ("citacao", "rotulo", "url_conferida", "trecho",
                                                         "justificativa")}, verificador=VERSAO)
                    else:
                        af["rotulo"] = None  # fica pendente; rode de novo para tentar outra vez
                    anteriores[af["id"]] = af
                comum.gravar_json(saida, {"fase": fase, "caso": cid, "modelo": a.modelo, "verificador": VERSAO,
                                          "afirmacoes": [anteriores.get(x["id"], x) for x in afs],
                                          "custo_usd": round(custo_antes + uso.custo(a.modelo), 4)})
                print(f"  {len(anteriores)}/{len(afs)}", flush=True)
            sem = sum(1 for x in afs if not anteriores.get(x["id"], {}).get("rotulo"))
            if sem:
                print(f"  atenção: {sem} sem rótulo; rode o comando de novo para completar")


if __name__ == "__main__":
    main()
