"""Gera os laudos das 4 fases (2.2) sobre os mesmos casos.

    python -m avaliacao.rodar A          # fase manual: escreve os textos para colar no claude.ai
    python -m avaliacao.rodar B C D      # fases automáticas (modo assinatura; --api para usar a chave)
    opções: --casos id1,id2  --modelo claude-opus-5-5  --api  --refazer

Fase A, no claude.ai: conta sem histórico, memória desligada, busca na web ligada, sem instruções
personalizadas, UMA CONVERSA NOVA POR LAUDO. Salve a resposta inteira, com os links, em
dados/avaliacao/laudos/<fase>/<id>.md e o tempo em <id>.json: {"tempo_s": 95, "modelo": "o que o claude.ai mostrar"}.
"""

import argparse
import time
from datetime import datetime

from . import comum
from .comum import agentes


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


def _rodar_b(client, modelo, caso):
    uso = agentes.Uso()
    texto = agentes.rodar_agente(client, modelo, AGENTE_B, texto_fase("B", caso), comum.contexto(), uso,
                                 comum.log, max_iter=60)
    tokens = {"entrada": uso.entrada, "saida": uso.saida, "cache_lido": uso.cache_lido,
              "cache_gravado": uso.cache_gravado, "buscas_web": uso.buscas}
    return {"documento": texto, "custo_usd": uso.custo(modelo), "tokens": tokens, "status": "ok"}, []


def rodar_caso(fase, caso, client, modelo):
    inicio = time.time()

    def etapa(nome):
        print(f"  [{nome}]", flush=True)
    base_c2 = None
    if fase == "B":
        res, dossie = _rodar_b(client, modelo, caso)
    elif fase == "D2":
        # mesma pesquisa, mesmo laudo e mesma revisão da C2; só a correção é nova
        base_c2 = comum.ler_json(comum.SAIDA / "laudos" / "C2" / f"{caso['id']}.json")
        md_c2 = comum.SAIDA / "laudos" / "C2" / f"{caso['id']}.md"
        if not base_c2 or not md_c2.exists() or not base_c2.get("revisoes"):
            raise SystemExit(f"D2/{caso['id']}: rode a C2 deste caso antes")
        ctx = comum.contexto()
        ctx.dossie = list(base_c2["dossie"])
        res = agentes.corrigir_laudo(client, modelo, caso["pedido"], base_c2.get("resumo_pesquisa") or "",
                                     md_c2.read_text(encoding="utf-8"), base_c2["revisoes"][0], ctx, etapa,
                                     comum.log)
        dossie = ctx.dossie
    else:
        ctx = comum.contexto()
        res = agentes.executar_consulta(client, modelo, caso["pedido"], ctx, etapa, comum.log,
                                        corrigir=(fase == "D"))  # C e C2: uma revisão, sem correção
        dossie = ctx.dossie
    meta = {"fase": fase, "caso": caso["id"], "modelo": modelo, "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "modo": "assinatura" if comum.eh_assinatura(client) else "api",
            "tempo_s": round(time.time() - inicio), "custo_usd": round(res.get("custo_usd") or 0, 4),
            "tokens": res.get("tokens"), "status": res.get("status"), "revisoes": res.get("revisoes"),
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
    a = ap.parse_args()

    casos = comum.carregar_casos()
    if a.casos:
        casos = [c for c in casos if c["id"] in a.casos.split(",")]
    client = None
    for fase in a.fases:
        if fase in comum.FASES_MANUAIS:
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
            custo = "custo equivalente na API" if meta["modo"] == "assinatura" else "custo"
            print(f"  ok: {meta['tempo_s']} s, {custo} US$ {meta['custo_usd']:.2f}")


if __name__ == "__main__":
    main()
