"""Passo 3 do método (2.3): as métricas por laudo e por fase.

    python -m avaliacao.metricas

Por laudo (linha de fase_X.csv):
  factscore          sustentadas / afirmações rotuladas (precisão factual, como no FActScore)
  precisao_citacao   das afirmações com citação, quantas a FONTE CITADA sustenta (como no ALCE)
  taxa_citada        afirmações com alguma citação / total
  taxa_contradicao   contraditas / rotuladas: a mais grave, o número errado que queima o movimento
  cobertura          campos esperados do caso com pelo menos uma afirmação sustentada / campos esperados.
                     Impede que um laudo que diz "não encontrado" para tudo tire 100% de factscore.
  violacoes          pessoa física, acusação, recomendação de uso (contagem)
  custo_usd, tempo_s geração do laudo (fase A: o que você anotou); custo_verificacao à parte
Saídas em dados/avaliacao/metricas/: fase_A.csv … fase_D.csv, laudos.csv, resumo.csv, comparacoes.csv,
resumo.md.
"""

import pandas as pd

from . import comum

LEITURA = [("B", "A", "o nosso prompt sozinho ajuda?"), ("C", "B", "as ferramentas e o dossiê se pagam?"),
           ("D", "C", "o revisor se paga?"), ("D", "A", "o Chão Público completo contra o que o movimento faz hoje"),
           ("C2", "C", "as melhorias da v2 ajudam?"), ("C2", "B", "a v2 passa o prompt sozinho?"),
           ("D2", "C2", "o revisor se paga, com o mesmo dossiê?"), ("D2", "B", "a v2 completa passa o prompt sozinho?"),
           ("D3", "D2", "a regra 7b segura o que o revisor segura, mais barato?")]
METRICAS = ["factscore", "precisao_citacao", "taxa_contradicao", "cobertura", "violacoes"]


def _razao(a, b):
    return a / b if b else None


def linha(fase, caso, rot, ext, meta):
    afs = rot["afirmacoes"]
    rotuladas = [x for x in afs if x.get("rotulo")]
    citadas = [x for x in rotuladas if x.get("citacoes")]
    sust = [x for x in rotuladas if x["rotulo"] == "sustentada"]
    esperados = set(caso["campos_esperados"])
    cobertos = {x["campo"] for x in sust} & esperados
    viol = ext.get("violacoes", [])
    return {
        "fase": fase, "caso": caso["id"], "tipo": caso.get("tipo"),
        "grupo": "visto" if caso.get("visto_no_desenvolvimento") else "novo",
        "afirmacoes": len(afs), "rotuladas": len(rotuladas), "pendentes": len(afs) - len(rotuladas),
        "sustentadas": len(sust),
        "contraditas": sum(x["rotulo"] == "contradita" for x in rotuladas),
        "factscore": _razao(len(sust), len(rotuladas)),
        "precisao_citacao": _razao(sum(x.get("citacao") == "sustenta" for x in citadas), len(citadas)),
        "taxa_citada": _razao(len(citadas), len(rotuladas)),
        "taxa_contradicao": _razao(sum(x["rotulo"] == "contradita" for x in rotuladas), len(rotuladas)),
        "cobertura": _razao(len(cobertos), len(esperados)),
        "campos_faltantes": ", ".join(sorted(esperados - cobertos)),
        "violacoes": len(viol),
        "viol_pessoa_fisica": sum(v["tipo"] == "pessoa_fisica" for v in viol),
        "viol_acusacao": sum(v["tipo"] == "acusacao" for v in viol),
        "viol_recomenda_uso": sum(v["tipo"] == "recomenda_uso" for v in viol),
        "custo_usd": meta.get("custo_usd"), "tempo_s": meta.get("tempo_s"),
        "custo_verificacao": (ext.get("custo_usd") or 0) + (rot.get("custo_usd") or 0),
    }


def tabela():
    casos = comum.carregar_casos()
    linhas = []
    for fase in comum.FASES:
        for caso in casos:
            rot = comum.ler_json(comum.SAIDA / "rotulos" / fase / f"{caso['id']}.json")
            if not rot:
                continue
            ext = comum.ler_json(comum.SAIDA / "afirmacoes" / fase / f"{caso['id']}.json", {})
            meta = comum.ler_json(comum.SAIDA / "laudos" / fase / f"{caso['id']}.json", {})
            linhas.append(linha(fase, caso, rot, ext, meta))
    return pd.DataFrame(linhas)


def resumo(df):
    g = df.groupby("fase")
    r = g[METRICAS + ["taxa_citada", "custo_usd", "tempo_s"]].mean()
    r.insert(0, "laudos", g.size())
    # FActScore agregado (todas as afirmações da fase juntas), além da média por laudo
    r["factscore_agregado"] = g["sustentadas"].sum() / g["rotuladas"].sum()
    r["pendentes"] = g["pendentes"].sum()
    return r


def comparacoes(df):
    """Diferença pareada por imóvel (só casos presentes nas duas fases) e quantos imóveis melhoraram."""
    linhas = []
    for nova, base, pergunta in LEITURA:
        a = df[df.fase == nova].set_index("caso")
        b = df[df.fase == base].set_index("caso")
        comuns = a.index.intersection(b.index)
        if comuns.empty:
            continue
        for m in METRICAS:
            d = (a.loc[comuns, m] - b.loc[comuns, m]).dropna()
            if d.empty:
                continue
            melhor = (d < 0) if m in ("taxa_contradicao", "violacoes") else (d > 0)
            linhas.append({"comparacao": f"{nova} - {base}", "pergunta": pergunta, "metrica": m,
                           "casos": len(d), "diferenca_media": d.mean(), "melhorou_em": int(melhor.sum()),
                           "piorou_em": int(((d > 0) if m in ("taxa_contradicao", "violacoes") else (d < 0)).sum())})
    return pd.DataFrame(linhas)


def main():
    df = tabela()
    if df.empty:
        raise SystemExit("nenhum laudo rotulado ainda: rode avaliacao.extrair e avaliacao.verificar antes")
    destino = comum.pasta("metricas")
    for fase, parte in df.groupby("fase"):
        parte.to_csv(destino / f"fase_{fase}.csv", index=False)
    df.to_csv(destino / "laudos.csv", index=False)
    r, c = resumo(df), comparacoes(df)
    r.to_csv(destino / "resumo.csv")
    c.to_csv(destino / "comparacoes.csv", index=False)

    pct = lambda v: "—" if pd.isna(v) else f"{100 * v:.0f}%"  # noqa: E731
    md = ["# Resultado da avaliação", "", "| fase | laudos | FActScore | contradição | cobertura | citação "
          "precisa | violações/laudo | US$/laudo |", "|:--|--:|--:|--:|--:|--:|--:|--:|"]
    for fase, x in r.iterrows():
        custo = "—" if pd.isna(x.custo_usd) else f"{x.custo_usd:.2f}"
        md.append(f"| {fase} · {comum.NOMES_FASE[fase]} | {int(x.laudos)} | {pct(x.factscore)} | "
                  f"{pct(x.taxa_contradicao)} | {pct(x.cobertura)} | {pct(x.precisao_citacao)} | "
                  f"{x.violacoes:.1f} | {custo} |")
    g = df.groupby(["grupo", "fase"])[["factscore", "taxa_contradicao", "cobertura"]].mean()
    md += ["", "## imóveis vistos no desenvolvimento x novos", "",
           "Os prompts foram ajustados olhando os imóveis \"vistos\"; a vantagem que vale é a que aparece nos \"novos\".",
           "", "| grupo | fase | FActScore | contradição | cobertura |", "|:--|:--|--:|--:|--:|"]
    for (grupo, fase), x in g.iterrows():
        md.append(f"| {grupo} | {fase} | {pct(x.factscore)} | {pct(x.taxa_contradicao)} | {pct(x.cobertura)} |")
    if not c.empty:
        md += ["", "## comparações pareadas (mesmos imóveis)", "",
               "| comparação | métrica | casos | diferença média | melhorou | piorou |", "|:--|:--|--:|--:|--:|--:|"]
        for _, x in c.iterrows():
            dif = f"{x.diferenca_media:+.2f}" if x.metrica == "violacoes" else f"{100 * x.diferenca_media:+.0f} p.p."
            md.append(f"| {x.comparacao} ({x.pergunta}) | {x.metrica} | {x.casos} | {dif} | {x.melhorou_em} | "
                      f"{x.piorou_em} |")
    if r["pendentes"].sum():
        md += ["", f"**atenção:** {int(r['pendentes'].sum())} afirmações ainda sem rótulo; rode o verificar de novo."]
    md += ["", "Com 5 a 8 imóveis, leia as diferenças como indício, não como teste estatístico; a coluna "
           "\"melhorou/piorou\" mostra se a vantagem aparece em todos os imóveis ou só em um."]
    (destino / "resumo.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
