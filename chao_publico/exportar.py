"""Exporta o laudo (Markdown) para PDF, com tabelas, links, cabeçalho e numeração de páginas."""

import os
import re
from datetime import datetime
from pathlib import Path

import markdown
from fpdf import FPDF, FontFace, TextStyle

# identidade visual (marca/gerar_marca.py): azul da marca, logo e Montserrat SemiBold nos títulos
AZUL = "#1D5266"
AZUL_RGB = (0x1D, 0x52, 0x66)
_PASTA = Path(__file__).parent
LOGO = _PASTA / "marca" / "png" / "logo-horizontal.png"
FONTE_TITULO = _PASTA / "static" / "fontes" / "Montserrat-SemiBold.ttf"

# fontes TrueType com acentos e símbolos (≈, ÷, −). A primeira que existir é usada.
_FONTES = [
    {"": r"C:\Windows\Fonts\arial.ttf", "B": r"C:\Windows\Fonts\arialbd.ttf",
     "I": r"C:\Windows\Fonts\ariali.ttf", "BI": r"C:\Windows\Fonts\arialbi.ttf"},
    {"": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "B": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "I": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
     "BI": "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"},
    {"": "/System/Library/Fonts/Supplemental/Arial.ttf", "B": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
     "I": "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
     "BI": "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf"},
]
_SIMBOLOS = [r"C:\Windows\Fonts\seguisym.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


class _PDF(FPDF):
    rodape = ""
    corpo = "helvetica"  # família do texto; a do cabeçalho é a dos títulos
    titulo = "helvetica"

    def header(self):
        familia, estilo, tamanho = self.font_family, self.font_style, self.font_size_pt
        if self.page_no() == 1 and LOGO.exists():
            self.image(str(LOGO), x=self.l_margin, y=9, h=12)  # 2000 × 787 px: cerca de 30 × 12 mm
            self.set_y(24)
        else:
            self.set_font(self.titulo, "", 8)
            self.set_text_color(*AZUL_RGB)
            self.cell(0, 6, "Chão Público · laudo de imóvel ocioso", align="L")
            self.set_y(self.get_y() + 6.5)
        self.set_draw_color(*AZUL_RGB)
        self.set_line_width(0.4)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.set_y(self.get_y() + 3)
        self.set_draw_color(0)
        self.set_line_width(0.2)
        self.set_text_color(0)
        self.set_font(familia, estilo, tamanho)

    def footer(self):
        self.set_y(-12)
        self.set_font(self.corpo, "I", 8)
        self.set_text_color(*AZUL_RGB)
        self.cell(0, 6, f"{self.rodape}   ·   página {self.page_no()}/{{nb}}", align="C")
        self.set_text_color(0)


def _estilos(titulo):
    """Títulos em Montserrat azul (no lugar do vermelho-escuro padrão do fpdf2) e links no azul da marca."""
    def t(tamanho, antes, depois):
        return TextStyle(font_family=titulo, font_style="" if titulo == "Marca" else "B", font_size_pt=tamanho,
                         color=AZUL, t_margin=antes, b_margin=depois)
    return {"h1": t(16, 2, 2), "h2": t(12.5, 6, 1.5), "h3": t(11, 4.5, 1), "h4": t(10, 3.5, 0.8),
            "a": FontFace(color=AZUL, emphasis="UNDERLINE")}


def _limpa(md):
    md = re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F]", "", md)  # emojis não cabem na fonte do PDF
    # o Markdown exige linha em branco antes de tabela e de lista; o modelo às vezes esquece
    md = re.sub(r"([^\n|])\n(\|)", r"\1\n\n\2", md)
    md = re.sub(r"([^\n])\n(\s*[-*] |\s*\d+\. )", r"\1\n\n\2", md)
    return md


def _larguras(tabela):
    """Põe width (%) no cabeçalho, proporcional ao texto de cada coluna (colunas curtas ficam estreitas)."""
    linhas = re.findall(r"<tr>(.*?)</tr>", tabela, flags=re.S)
    celulas = [re.findall(r"<t[dh](?:\s[^>]*)?>(.*?)</t[dh]>", ln, flags=re.S) for ln in linhas]
    n = max((len(c) for c in celulas), default=0)
    if n < 2:
        return tabela
    peso = []
    for j in range(n):
        tams = sorted(len(re.sub(r"<[^>]+>", "", c[j])) for c in celulas if j < len(c))
        media = sum(tams) / len(tams)
        peso.append(max(media, 6) ** 0.75)  # amortece: coluna longa ganha mais, sem esmagar as outras
    total = sum(peso)
    pct = [max(8, round(100 * p / total)) for p in peso]
    pct[pct.index(max(pct))] += 100 - sum(pct)
    it = iter(pct)
    cab = re.sub(r"<th(\s[^>]*)?>", lambda m: f'<th width="{next(it, 10)}%">', linhas[0])
    return tabela.replace(linhas[0], cab, 1)


def laudo_pdf(texto_md, titulo_rodape=None):
    """Devolve os bytes do PDF."""
    html = markdown.markdown(_limpa(texto_md), extensions=["tables", "sane_lists"])
    html = re.sub(r"<table>", '<table width="100%" border="1" cellpadding="3">', html)
    # o fpdf2 não aceita tags dentro de célula: fica só o texto (links viram texto com a URL)
    html = re.sub(r"<(td|th)(\s[^>]*)?>(.*?)</\1>",
                  lambda m: f"<{m[1]}{m[2] or ''}>{re.sub(r'<[^>]+>', '', m[3])}</{m[1]}>", html, flags=re.S)
    html = re.sub(r"<table.*?</table>", lambda m: _larguras(m[0]), html, flags=re.S)
    html = re.sub(r"<blockquote>\s*<p>(.*?)</p>\s*</blockquote>", r"<p><i>\1</i></p>", html, flags=re.S)

    pdf = _PDF(format="A4")
    pdf.set_margins(16, 14, 16)
    pdf.set_auto_page_break(True, margin=16)
    fonte = next((f for f in _FONTES if all(os.path.exists(p) for p in f.values())), None)
    if fonte:
        for estilo, caminho in fonte.items():
            pdf.add_font("Corpo", estilo, caminho)
        familia = "Corpo"
        simb = next((p for p in _SIMBOLOS if os.path.exists(p)), None)
        if simb:
            pdf.add_font("Simbolos", "", simb)
            pdf.set_fallback_fonts(["Simbolos"])
    else:  # sem TTF: fonte padrão (só Latin-1)
        familia = "helvetica"
        html = html.encode("latin-1", "replace").decode("latin-1")
    titulo = familia
    if fonte and FONTE_TITULO.exists():
        pdf.add_font("Marca", "", str(FONTE_TITULO))
        titulo = "Marca"
    pdf.corpo, pdf.titulo = familia, titulo
    pdf.set_font(familia, size=9.5)
    pdf.rodape = titulo_rodape or f"gerado em {datetime.now():%d/%m/%Y %H:%M}"
    pdf.add_page()
    pdf.write_html(html, font_family=familia, table_line_separators=True, tag_styles=_estilos(titulo))
    return bytes(pdf.output())
