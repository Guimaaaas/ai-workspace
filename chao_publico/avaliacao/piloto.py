"""Tabela do piloto para o exp.md (§ 2.4): cada métrica uma vez, com intervalo de 95% por bootstrap.

    python -m avaliacao.piloto            # -> imprime e grava dados/avaliacao/metricas/piloto.md

Lê os rótulos já gravados (rode antes extrair e verificar); não chama modelo nenhum, então rodar de novo
dá a mesma tabela. O intervalo reamostra os IMÓVEIS (a unidade independente), 2000 vezes, semente fixa.

Métrica nova em relação ao metricas.py:
  erro_silencioso   das afirmações COM citação, quantas não são sustentadas. É o erro que ninguém nota:
                    quem lê vê a fonte ao lado do número e confia nele sem abrir o link.
"""

import sys
import types

import numpy as np
import pandas as pd

try:  # o piloto não chama modelo; se o SDK não carregar nesta máquina, um módulo vazio basta para importar
    import anthropic  # noqa: F401
except ImportError:
    sys.modules["anthropic"] = types.SimpleNamespace(Anthropic=type("Anthropic", (), {}))

from . import comum, metricas  # noqa: E402

REAMOSTRAS, SEMENTE = 2000, 7
FASES = ["A", "B", "C", "D", "C2", "D2"]
PARES = [("B", "A", "o prompt"), ("C", "B", "ferramentas e dossiê"), ("C2", "C", "melhorias da v2"),
         ("D2", "C2", "revisor (mesmo dossiê)"), ("D2", "B", "o sistema contra o prompt sozinho"),
         ("D2", "A", "o sistema contra o jeito de hoje")]
METRICAS = [("factscore", "FActScore", True), ("cobertura", "cobertura", True),
            ("precisao_citacao", "citação precisa", True), ("erro_silencioso", "erro silencioso", False),
            ("taxa_contradicao", "contradição", False), ("violacoes", "violações/laudo", False)]


def erro_silencioso(fase, caso):
    rot = comum.ler_json(comum.SAIDA / "rotulos" / fase / f"{caso}.json")
    citadas = [x for x in rot["afirmacoes"] if x.get("rotulo") and x.get("citacoes")]
    return sum(x["rotulo"] != "sustentada" for x in citadas) / len(citadas) if citadas else None


def ic(valores, rng):
    v = np.asarray([x for x in valores if x is not None and not pd.isna(x)], dtype=float)
    medias = rng.choice(v, size=(REAMOSTRAS, len(v)), replace=True).mean(axis=1)
    return v.mean(), np.percentile(medias, 2.5), np.percentile(medias, 97.5), len(v)


def fmt(m, lo, hi, pct):
    if pct:
        return f"{100 * m:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]"
    return f"{m:.2f} [{lo:.2f}, {hi:.2f}]"


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # o terminal do Windows (cp1252) não imprime o "−" da tabela
    df = metricas.tabela()
    df["erro_silencioso"] = [erro_silencioso(f, c) for f, c in zip(df.fase, df.caso)]
    rng = np.random.default_rng(SEMENTE)
    md = [f"# piloto · {len(df.caso.unique())} imóveis, IC de 95% por bootstrap nos imóveis "
          f"({REAMOSTRAS} reamostras, semente {SEMENTE})", "",
          "## por fase (média por laudo [IC 95%]; porcentagem, exceto violações)", "",
          "| fase | n | " + " | ".join(n for _, n, _ in METRICAS) + " |",
          "|:--|--:|" + "--:|" * len(METRICAS)]
    for fase in FASES:
        x = df[df.fase == fase]
        cel = []
        for col, _, _ in METRICAS:
            m, lo, hi, n = ic(x[col], rng)
            cel.append(fmt(m, lo, hi, col != "violacoes"))
        md.append(f"| {fase} | {len(x)} | " + " | ".join(cel) + " |")

    md += ["", "## diferenças pareadas (mesmo imóvel; p.p., exceto violações) [IC 95%]", "",
           "| comparação | o que isola | " + " | ".join(n for _, n, _ in METRICAS) + " |",
           "|:--|:--|" + "--:|" * len(METRICAS)]
    dif_d2b = None
    for nova, base, oque in PARES:
        a, b = df[df.fase == nova].set_index("caso"), df[df.fase == base].set_index("caso")
        comuns = a.index.intersection(b.index)
        cel = []
        for col, _, _ in METRICAS:
            d = (a.loc[comuns, col].astype(float) - b.loc[comuns, col].astype(float)).dropna()
            m, lo, hi, _ = ic(d, rng)
            cel.append(fmt(m, lo, hi, col != "violacoes").replace("[", "[").replace("]", "]"))
            if (nova, base, col) == ("D2", "B", "factscore"):
                dif_d2b = d
        md.append(f"| {nova} − {base} | {oque} | " + " | ".join(cel) + " |")

    # quantos imóveis o experimento precisa para o IC de D2 − B não cruzar o zero, se o efeito for o do piloto
    dp, media = dif_d2b.std(ddof=1), dif_d2b.mean()
    n = int(np.ceil((1.96 * dp / media) ** 2)) if media > 0 else None
    md += ["", f"D2 − B no FActScore: média {100 * media:.1f} p.p., desvio-padrão entre imóveis {100 * dp:.1f} p.p.; "
           f"imóveis para o IC 95% excluir o zero com esse efeito: {n} (aproximação normal)."]

    texto = "\n".join(md)
    (comum.SAIDA / "metricas" / "piloto.md").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
