"""Cuidado 2.4.1: valida o verificador automático contra anotação humana.

    python -m avaliacao.calibrar amostrar [--n 100] [--semente 7]
    (preencha a coluna rotulo_humano de dados/avaliacao/calibracao/amostra.csv)
    python -m avaliacao.calibrar medir

A amostra é estratificada por fase e embaralhada; a planilha não mostra a fase nem o rótulo do verificador, para
a anotação ser cega. O gabarito fica em amostra_gabarito.json.

Rótulo humano: sustentada | nao_sustentada | contradita (as mesmas definições do verificar.py: sustentada só se
uma fonte sustenta a afirmação INTEIRA). Deixe em branco o que não deu para decidir: fica fora da conta.

O relatório mede:
  - concordância e kappa de Cohen entre humano e verificador, com a matriz de confusão;
  - o erro do FActScore: |FActScore humano - FActScore do verificador| na amostra, por fase. O FActScore
    original ficou abaixo de 2 pontos; acima de uns 5, a nota automática não deve ser usada sozinha.
"""

import argparse
import random

import pandas as pd

from . import comum
from .verificar import ROTULOS

DESTINO = comum.SAIDA / "calibracao"


def amostrar(n, semente):
    rng = random.Random(semente)
    por_fase = {}
    for fase in comum.FASES:
        for arq in sorted((comum.SAIDA / "rotulos" / fase).glob("*.json")):
            rot = comum.ler_json(arq)
            for af in rot["afirmacoes"]:
                if af.get("rotulo"):
                    por_fase.setdefault(fase, []).append((fase, rot["caso"], af))
    if not por_fase:
        raise SystemExit("nenhuma afirmação rotulada ainda")
    cota = max(1, n // len(por_fase))
    escolhidas = []
    for itens in por_fase.values():
        escolhidas += rng.sample(itens, min(cota, len(itens)))
    rng.shuffle(escolhidas)
    linhas, gabarito = [], {}
    for i, (fase, caso, af) in enumerate(escolhidas[:n], 1):
        chave = f"c{i:03d}"
        urls = [f.get("url") or f.get("marca") for f in af.get("fontes", [])]
        linhas.append({"chave": chave, "caso": caso, "afirmacao": af["texto"], "fontes_citadas": " ; ".join(
            u for u in urls if u), "rotulo_humano": "", "fonte_que_decidiu": "", "observacao": ""})
        gabarito[chave] = {"fase": fase, "caso": caso, "id": af["id"], "rotulo": af["rotulo"],
                           "citacao": af.get("citacao")}
    DESTINO.mkdir(parents=True, exist_ok=True)
    arq = DESTINO / "amostra.csv"
    if arq.exists():
        raise SystemExit(f"{arq} já existe: apague antes, se quiser sortear outra amostra")
    pd.DataFrame(linhas).to_csv(arq, index=False, encoding="utf-8-sig")  # utf-8-sig: abre certo no Excel
    comum.gravar_json(DESTINO / "amostra_gabarito.json", gabarito)
    print(f"{len(linhas)} afirmações em {arq}")


def kappa(h, m):
    n = len(h)
    po = sum(a == b for a, b in zip(h, m)) / n
    pe = sum((h.count(r) / n) * (m.count(r) / n) for r in ROTULOS)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def ler_amostra(caminho):
    """Aceita o CSV como foi gerado ou como o Excel salva (separador ';' e, às vezes, uma linha Column1;Column2…)."""
    df = pd.read_csv(caminho, dtype=str, keep_default_na=False, encoding="utf-8-sig", sep=None, engine="python")
    if "chave" not in df.columns and len(df) and df.iloc[0].tolist()[:2] == ["chave", "caso"]:
        df.columns = df.iloc[0].tolist()
        df = df.iloc[1:].reset_index(drop=True)
    return df


def _rotulos_atuais(gab):
    """Rótulo que o verificador dá HOJE a cada afirmação da amostra (depois de reverificar)."""
    cache, saida = {}, {}
    for k, g in gab.items():
        chave = (g["fase"], g["caso"])
        if chave not in cache:
            rot = comum.ler_json(comum.SAIDA / "rotulos" / g["fase"] / f"{g['caso']}.json", {}) or {}
            cache[chave] = {af["id"]: af for af in rot.get("afirmacoes", [])}
        af = cache[chave].get(g["id"], {})
        saida[k] = {**g, "rotulo": af.get("rotulo"), "verificador": af.get("verificador", "v1")}
    return saida


def medir(atual=False):
    df = ler_amostra(DESTINO / "amostra.csv")
    # segunda passada: as discordâncias conferidas à mão substituem o rótulo da primeira
    disc = DESTINO / "discordancias.csv"
    if disc.exists():
        d = ler_amostra(disc)
        d = d[d.rotulo_humano.str.strip() != ""].set_index("chave")
        for col in ("rotulo_humano", "fonte_que_decidiu", "observacao"):
            df.loc[df.chave.isin(d.index), col] = df.chave.map(d[col])
        print(f"{len(d)} rótulos de discordancias.csv substituem os da amostra")
    gab = comum.ler_json(DESTINO / "amostra_gabarito.json")
    versao = "v1 (rótulos do sorteio)"
    if atual:
        gab = _rotulos_atuais(gab)
        faltam = [k for k, g in gab.items() if not g["rotulo"]]
        if faltam:
            raise SystemExit(f"{len(faltam)} afirmações da amostra ainda sem rótulo atual: rode avaliacao.verificar")
        versao = ", ".join(sorted({g["verificador"] for g in gab.values()}))
    df["rotulo_humano"] = df["rotulo_humano"].str.strip().str.lower().str.replace("ã", "a")
    invalidos = df[(df.rotulo_humano != "") & ~df.rotulo_humano.isin(ROTULOS)]
    if not invalidos.empty:
        raise SystemExit(f"rótulos inválidos nas chaves {list(invalidos.chave)}: use {ROTULOS}")
    df = df[df.rotulo_humano != ""].copy()
    if df.empty:
        raise SystemExit("nenhuma linha anotada ainda")
    df["rotulo_auto"] = df.chave.map(lambda k: gab[k]["rotulo"])
    df["fase"] = df.chave.map(lambda k: gab[k]["fase"])
    h, m = list(df.rotulo_humano), list(df.rotulo_auto)

    acerto = sum(a == b for a, b in zip(h, m)) / len(h)
    matriz = pd.crosstab(df.rotulo_humano, df.rotulo_auto, rownames=["humano"], colnames=["verificador"])
    fs = df.groupby("fase")[["rotulo_humano", "rotulo_auto"]].apply(lambda x: pd.Series({
        "n": len(x), "factscore_humano": (x.rotulo_humano == "sustentada").mean(),
        "factscore_auto": (x.rotulo_auto == "sustentada").mean()}))
    fs["erro_pp"] = 100 * (fs.factscore_auto - fs.factscore_humano).abs()
    erro_geral = 100 * abs((df.rotulo_auto == "sustentada").mean() - (df.rotulo_humano == "sustentada").mean())

    md = ["# Calibração do verificador", "",
          f"- verificador: {versao}",
          f"- afirmações anotadas: {len(df)}",
          f"- concordância: {100 * acerto:.0f}%",
          f"- kappa de Cohen: {kappa(h, m):.2f}",
          f"- erro do FActScore na amostra: {erro_geral:.1f} p.p. (FActScore original: < 2)",
          "- falsos 'sustentada' (verificador generoso): "
          f"{int(((df.rotulo_auto == 'sustentada') & (df.rotulo_humano != 'sustentada')).sum())}",
          "- contraditas que o verificador não pegou: "
          f"{int(((df.rotulo_humano == 'contradita') & (df.rotulo_auto != 'contradita')).sum())}",
          "", "## matriz de confusão", "", matriz.to_markdown(), "", "## por fase", "", fs.to_markdown(floatfmt=".2f"),
          "", "## discordâncias", ""]
    for _, x in df[df.rotulo_humano != df.rotulo_auto].iterrows():
        md.append(f"- **{x.chave}** humano *{x.rotulo_humano}*, verificador *{x.rotulo_auto}*: {x.afirmacao}")
    (DESTINO / ("relatorio_atual.md" if atual else "relatorio.md")).write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("acao", choices=["amostrar", "medir"])
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--semente", type=int, default=7)
    ap.add_argument("--atual", action="store_true",
                    help="compara com os rótulos atuais do verificador, e não com os do sorteio")
    a = ap.parse_args()
    amostrar(a.n, a.semente) if a.acao == "amostrar" else medir(a.atual)


if __name__ == "__main__":
    main()
