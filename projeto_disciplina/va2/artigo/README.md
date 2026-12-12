# artigo do Chão Público (ACM COMPASS)

Projeto LaTeX local, até ir para o Overleaf. O registro do argumento e da auditoria está em
[../artigo.md](../artigo.md).

- `main.tex`: o artigo, no formato ACM de uma coluna e anônimo (`manuscript,screen,review,anonymous`).
- `referencias.bib`: cada entrada vem do DOI ou da página oficial.
- `figuras/`: as figuras (o fluxograma do flx entra aqui no marco 3).

**Para levar ao Overleaf:** crie um projeto a partir do modelo "ACM Conference Proceedings Primary Article",
suba `main.tex`, `referencias.bib` e `figuras/`, e compile. A classe `acmart` já vem no Overleaf.

**Para compilar aqui:** `tectonic -X compile main.tex` (Tectonic 0.17.0, instalado em 12/12/2026 em `C:\Users\artur\.local\bin`). Na primeira vez ele baixa os pacotes.
