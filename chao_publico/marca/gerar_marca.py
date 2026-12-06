"""Gera a marca do Chão Público em SVG: símbolo (cobogó) + nome em Montserrat SemiBold convertido em curvas."""
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONTE, DESTINO = Path(sys.argv[1]), Path(sys.argv[2])
DESTINO.mkdir(parents=True, exist_ok=True)

AZUL = "#1D5266"
BRANCO = "#FFFFFF"
NOME = "Chão Público"

# ---------- símbolo, numa caixa 100 x 100 ----------
# folha de canto: lente simétrica na diagonal, do canto (8,8) até perto do centro (39,39)
FOLHA = "M8 8Q8 39 39 39Q39 8 8 8Z"
# gota: cabeça redonda junto à borda, ponta para o centro (tangentes calculadas para r=8.3, ponta a 18 do centro)
GOTA = "M50 34L42.64 19.83A8.3 8.3 0 1 1 57.36 19.83Z"
FUROS = "".join(
    f'<path d="{FOLHA}" transform="rotate({a} 50 50)"/><path d="{GOTA}" transform="rotate({a} 50 50)"/>'
    for a in (0, 90, 180, 270)) + '<circle cx="50" cy="50" r="9.8"/>'


def simbolo(id_, cor_bloco, cor_furo=None):
    """Bloco com os vazados. Sem cor_furo, os vazados são transparentes (máscara)."""
    if cor_furo:
        return (f'<rect width="100" height="100" fill="{cor_bloco}"/>'
                f'<g fill="{cor_furo}">{FUROS}</g>')
    return (f'<mask id="{id_}"><rect width="100" height="100" fill="#fff"/><g fill="#000">{FUROS}</g></mask>'
            f'<rect width="100" height="100" fill="{cor_bloco}" mask="url(#{id_})"/>')


# ---------- nome em curvas ----------
var = TTFont(FONTE)
fonte = instancer.instantiateVariableFont(var, {"wght": 600})
upm = fonte["head"].unitsPerEm
cmap, gs, hmtx = fonte.getBestCmap(), fonte.getGlyphSet(), fonte["hmtx"]
cap = fonte["OS/2"].sCapHeight


def nome_em_curvas(altura_maiuscula):
    """Path do nome; devolve (d, largura), com a linha de base em y=0 e escala para a altura das maiúsculas."""
    s = altura_maiuscula / cap
    x, partes = 0, []
    for ch in NOME:
        g = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        partes.append(pen.getCommands())
        x += hmtx[g][0] * s
    # largura real: sem a sobra lateral da última letra
    return " ".join(partes), x


def svg(largura, altura, corpo, titulo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {largura:.1f} {altura:.1f}" '
            f'role="img" aria-label="{titulo}"><title>{titulo}</title>{corpo}</svg>\n')


def gravar(nome, conteudo):
    (DESTINO / nome).write_text(conteudo, encoding="utf-8")
    print(DESTINO / nome)


# símbolo sozinho
gravar("simbolo.svg", svg(100, 100, simbolo("m", AZUL), "Chão Público"))
gravar("simbolo-branco.svg", svg(100, 100, simbolo("m", BRANCO), "Chão Público"))
# ícone de app/favicon: fundo azul, bloco branco, vazados azuis
# ícone de app/favicon: o próprio bloco com cantos arredondados e vazados brancos (lê melhor a 16 px)
gravar("icone.svg", svg(100, 100, f'<rect width="100" height="100" rx="14" fill="{AZUL}"/>'
                         f'<g fill="{BRANCO}" transform="translate(2 2) scale(0.96)">{FUROS}</g>',
                         "Chão Público"))

# vertical: símbolo em cima, nome centralizado embaixo
d, w = nome_em_curvas(17)
L = max(w, 100) + 20
corpo = (f'<g transform="translate({(L - 100) / 2:.2f} 10)">{simbolo("v", AZUL)}</g>'
         f'<path fill="{AZUL}" transform="translate({(L - w) / 2:.2f} 147)" d="{d}"/>')
gravar("logo-vertical.svg", svg(L, 162, corpo, "Chão Público"))

# horizontal: símbolo à esquerda, nome em duas linhas à direita
d1_s = 30
s = d1_s / cap
x, linhas = 0, []
for palavra in NOME.split(" "):
    x, partes = 0, []
    for ch in palavra:
        g = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        partes.append(pen.getCommands())
        x += hmtx[g][0] * s
    linhas.append((" ".join(partes), x))
larg_txt = max(lx for _, lx in linhas)
# as duas linhas ocupam a altura do bloco: base da 1ª em 10+40, base da 2ª em 10+94 (descendente nenhum)
corpo = (f'<g transform="translate(10 10)">{simbolo("h", AZUL)}</g>'
         f'<path fill="{AZUL}" transform="translate(128 52)" d="{linhas[0][0]}"/>'
         f'<path fill="{AZUL}" transform="translate(128 102)" d="{linhas[1][0]}"/>')
gravar("logo-horizontal.svg", svg(128 + larg_txt + 10, 120, corpo, "Chão Público"))
gravar("logo-horizontal-branco.svg", svg(128 + larg_txt + 10, 120, corpo.replace(AZUL, BRANCO), "Chão Público"))
