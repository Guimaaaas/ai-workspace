"""Gera os laudos das fases (2.2) sobre os mesmos casos.

    python -m avaliacao.rodar A B C2 D3  # o E1 (emenda de 12/12/2026: a fase A também é automática)
    python -m avaliacao.rodar A --manual # fase A à mão: escreve os textos para colar no claude.ai
    python -m avaliacao.rodar B C2 D2 D3 # fases automáticas (modo assinatura; --api para usar a chave)
    opções: --casos id1,id2  --modelo claude-opus-5-5  --api  --refazer

C2, D2 e D3 partem da mesma pesquisa e do mesmo laudo (os da C2), para que a diferença entre elas seja só a
revisão. D2: o revisor roda sempre. D3: a regra 7b confere os números do laudo da C2; se nada falhar, o laudo
sai como está, sem revisor; se falhar, a D3 é a D2 (reaproveitada, se já existir). Rode C2 antes de D2 e D3.

Fase A automática (E1, emenda de 12/12/2026): o mesmo agente neutro da fase B (system "Você é o Claude",
busca e leitura na web, mesmo modelo e esforço), mas a mensagem é só o pedido do caso, sem o nosso prompt.
Assim A − B mede só o prompt.

Fase A à mão (--manual, como no piloto), no claude.ai: conta sem histórico, memória desligada, busca na web ligada, sem instruções
personalizadas, UMA CONVERSA NOVA POR LAUDO. Salve a resposta inteira, com os links, em
dados/avaliacao/laudos/<fase>/<id>.md e o tempo em <id>.json: {"tempo_s": 95, "modelo": "o que o claude.ai mostrar"}.
"""

import argparse
import time
from datetime import datetime

from . import comum
from .comum import agentes

import conferencia  # noqa: E402  (comum.py põe chao_publico/ no caminho)


def texto_fase(fase, caso):
    if fase == "A":
        return caso["pedido"]
    return comum.PROMPT_FASE_B.read_text(encoding="utf-8").replace("{pedido}", caso["pedido"])


def textos_manuais(fase, casos):
    destino = comum.pasta("laudos", fase)
    linhas = [f"# Fase {fase} · {comum.NOMES_FASE[fase]}", "",
              "Conta sem histórico, memória desligada, busca na web ligada, sem instruções personalizadas. "
              "**Uma conversa nova para cada caso.** Cole o bloco inteiro, salve a resposta inteira (com os links) "
              f"em `{fase}/<id>.md` e o tempo em `{fase}/<id>.json`.", ""]
    for c in casos:
        feito = "já salvo" if (destino / f"{c['id']}.md").exists() else "a fazer"
        linhas += [f"## {c['id']} ({feito})", "", "````", texto_fase(fase, c), "````", ""]
    arq = destino / "_colar_no_claude.md"
    arq.write_text("\n".join(linhas), encoding="utf-8")
    print(f"fase {fase}: textos em {arq}")


# Fase B: um Claude só, sem as ferramentas do Chão Público, sem dossiê e sem revisor; só busca e leitura na web.
# O system é neutro, como o de um assistente comum: todo o nosso método vai na mensagem, como se fosse colado.
SISTEMA_B = ("Você é o Claude, um assistente de IA. Use a busca e a leitura de páginas na web quando precisar. "
             "Quando terminar a pesquisa, escreva a resposta completa na sua última mensagem.")
AGENTE_B = agentes.Agente("Fase B", SISTEMA_B, [agentes.WEB_SEARCH, agentes.WEB_FETCH], "high")


def _rodar_b(client, modelo, caso, fase="B"):
    """Fases A e B: o mesmo agente neutro; a A recebe só o pedido, a B recebe o pedido dentro do nosso prompt."""
    uso = agentes.Uso()
    texto = agentes.rodar_agente(client, modelo, AGENTE_B, texto_fase(fase, caso), comum.contexto(), uso,
                                 comum.log, max_iter=60)
    tokens = {"entrada": uso.entrada, "saida": uso.saida, "cache_lido": uso.cache_lido,
              "cache_gravado": uso.cache_gravado, "buscas_web": uso.buscas}
    return {"documento": texto, "custo_usd": uso.custo(modelo), "tokens": tokens, "status": "ok"}, []


def _base_c2(fase, caso):
    base = comum.ler_json(comum.SAIDA / "laudos" / "C2" / f"{caso['id']}.json")
    md = comum.SAIDA / "laudos" / "C2" / f"{caso['id']}.md"
    if not base or not md.exists() or not base.get("revisoes"):
        raise SystemExit(f"{fase}/{caso['id']}: rode a C2 deste caso antes")
    return base, md.read_text(encoding="utf-8")


def _rodar_d3(caso, client, modelo):
    """A regra 7b sobre o laudo da C2. Devolve (documento, meta) já com o custo e o tempo somados aos da C2."""
    base_c2, doc_c2 = _base_c2("D3", caso)
    problemas = conferencia.conferir(doc_c2, base_c2["dossie"])
    comum.log("regra_7b", "conferencia", {"problemas": problemas})
    comuns = {"fase": "D3", "caso": caso["id"], "modelo": modelo, "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
              "dossie": base_c2["dossie"], "resumo_pesquisa": base_c2.get("resumo_pesquisa"),
              "conferencia_7b": problemas, "revisor_rodou": bool(problemas)}
    if not problemas:
        # o laudo da C2 sai sem revisor: o custo é o da C2 sem a revisão que ela fez
        rev = base_c2.get("custo_revisor_usd")
        custo = round(base_c2["custo_usd"] - rev, 4) if rev is not None and base_c2.get("custo_usd") else None
        return doc_c2, {**comuns, "modo": base_c2.get("modo"), "tempo_s": None, "custo_usd": custo,
                        "custo_nota": None if custo is not None else
                        "a C2 deste caso não separou o custo do revisor (rodada antes de 08/12/2026)",
                        "tokens": None, "status": "aprovado_regra", "revisoes": []}
    md_d2 = comum.SAIDA / "laudos" / "D2" / f"{caso['id']}.md"
    meta_d2 = comum.ler_json(comum.SAIDA / "laudos" / "D2" / f"{caso['id']}.json")
    if meta_d2 and md_d2.exists():  # a regra acusou: a D3 é exatamente a D2, que já rodou
        return md_d2.read_text(encoding="utf-8"), {**meta_d2, **comuns, "reaproveitou_d2": True}
    documento, meta = rodar_caso("D2", caso, client, modelo)
    return documento, {**meta, **comuns}


def rodar_caso(fase, caso, client, modelo):
    inicio = time.time()

    def etapa(nome):
        print(f"  [{nome}]", flush=True)
    base_c2 = None
    if fase == "D3":
        return _rodar_d3(caso, client, modelo)
    if fase in ("A", "B"):
        res, dossie = _rodar_b(client, modelo, caso, fase)
    elif fase == "D2":
        # mesma pesquisa, mesmo laudo e mesma revisão da C2; só a correção é nova
        base_c2, doc_c2 = _base_c2("D2", caso)
        ctx = comum.contexto()
        ctx.dossie = list(base_c2["dossie"])
        res = agentes.corrigir_laudo(client, modelo, caso["pedido"], base_c2.get("resumo_pesquisa") or "",
                                     doc_c2, base_c2["revisoes"][0], ctx, etapa, comum.log)
        dossie = ctx.dossie
    else:
        ctx = comum.contexto()
        # C e C2: uma revisão, sem correção. Sem a regra 7b: a C2 precisa da revisão para a D2 partir dela
        res = agentes.executar_consulta(client, modelo, caso["pedido"], ctx, etapa, comum.log,
                                        corrigir=(fase == "D"), regra_7b=False, triar=False)
        dossie = ctx.dossie
    meta = {"fase": fase, "caso": caso["id"], "modelo": modelo, "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "modo": "assinatura" if comum.eh_assinatura(client) else "api",
            "tempo_s": round(time.time() - inicio), "custo_usd": round(res.get("custo_usd") or 0, 4),
            "tokens": res.get("tokens"), "status": res.get("status"), "revisoes": res.get("revisoes"),
            "custo_revisor_usd": res.get("custo_revisor_usd"),
            "dossie": dossie, "resumo_pesquisa": res.get("resumo_pesquisa")}
    if base_c2:  # o custo e o tempo da D2 incluem os da C2, de que ela parte
        meta.update(custo_correcao_usd=meta["custo_usd"], tempo_correcao_s=meta["tempo_s"],
                    custo_usd=round(meta["custo_usd"] + (base_c2.get("custo_usd") or 0), 4),
                    tempo_s=meta["tempo_s"] + (base_c2.get("tempo_s") or 0))
    return res["documento"], meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fases", nargs="+", choices=comum.FASES)
    ap.add_argument("--casos", help="ids separados por vírgula (padrão: todos)")
    ap.add_argument("--modelo", default="claude-opus-5-5", choices=list(agentes.MODELOS))
    ap.add_argument("--api", action="store_true", help="usa a chave da API em vez do login do Claude Code")
    ap.add_argument("--refazer", action="store_true")
    ap.add_argument("--manual", action="store_true", help="fase A à mão no claude.ai, como no piloto")
    a = ap.parse_args()

    casos = comum.carregar_casos()
    if a.casos:
        casos = [c for c in casos if c["id"] in a.casos.split(",")]
    client = None
    for fase in a.fases:
        if fase in comum.FASES_MANUAIS and a.manual:
            textos_manuais(fase, casos)
            continue
        client = client or comum.cliente(a.api)
        destino = comum.pasta("laudos", fase)
        for caso in casos:
            md = destino / f"{caso['id']}.md"
            if md.exists() and not a.refazer:
                print(f"{fase}/{caso['id']}: já existe")
                continue
            print(f"{fase}/{caso['id']}: rodando", flush=True)
            try:
                documento, meta = rodar_caso(fase, caso, client, a.modelo)
            except agentes.Recusa as e:
                print(f"  recusado: {e}")
                continue
            md.write_text(documento, encoding="utf-8")
            comum.gravar_json(destino / f"{caso['id']}.json", meta)
            custo = "custo equivalente na API" if meta.get("modo") == "assinatura" else "custo"
            valor = f"US$ {meta['custo_usd']:.2f}" if meta.get("custo_usd") is not None else "não separado"
            print(f"  ok: {meta.get('tempo_s')} s, {custo} {valor}")


if __name__ == "__main__":
    main()
