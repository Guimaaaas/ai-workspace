"""Regra 7b do fluxo (projeto_disciplina/va2/flx.md): confere os números do laudo contra o dossiê, sem IA.

Para cada número do laudo, procura o mesmo número no `trecho`, no `valor` ou no `periodo` das evidências [E#]
citadas na mesma frase (ou, se a frase não cita nenhuma, na mesma linha ou no item de lista acima). Em linha
marcada "conta do laudo", um número que não está na fonte passa se for o resultado de uma conta (+ − × ÷)
entre dois números da mesma linha.

    problemas = conferir(documento, dossie)   # [] = tudo bate: o laudo segue sem o revisor

A regra é conservadora de propósito: na dúvida, acusa. Um alarme falso só faz o revisor rodar, como rodava
antes; um número errado que ela deixasse passar sairia sem revisão.
"""

import itertools
import re

_CITACAO = re.compile(r"\[(E\d+(?:\s*[,;]\s*E\d+)*)\]")
_ID = re.compile(r"(?<![\w/])E\d+(?!\w)")  # [E3], [E3, E5] ou E3 solto (tabelas às vezes trazem "E4, E5")
_LINK = re.compile(r"\]\((?:https?|mailto):[^)]*\)|https?://\S+")
# um número: dígitos com separadores . e , no meio; sinal só se vier colado a um espaço ou ao início
_NUM = re.compile(r"(?<![\w.,])-?\d(?:[\d.,]*\d)?")
_ESCALA = re.compile(r"\s*(mil|milhão|milhões|mi|bilhão|bilhões|bi)\b", re.I)
_ESCALAS = {"mil": 1e3, "milhão": 1e6, "milhões": 1e6, "mi": 1e6, "bilhão": 1e9, "bilhões": 1e9, "bi": 1e9}
_FRASE = re.compile(r"(?<=[.!?;:])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ(\[*\-–])")
_CONTA = re.compile(r"conta do laudo", re.I)
# o número que identifica uma norma ou uma seção do laudo não é dado do imóvel: "Lei 18.966/2022",
# "art. 182, §§ 2º e 4º", "ver seção 3"
_NORMA = re.compile(r"(?<!\w)(?:Lei(?:\s+Complementar|\s+Org[aâ]nica)?(?:\s+(?:municipal|estadual|federal))?|LC|"
                    r"Decreto(?:-Lei)?(?:\s+(?:municipal|estadual|federal))?|Resolu[cç][aã]o|Portaria|"
                    r"Instru[cç][aã]o\s+Normativa|Emenda\s+Constitucional|CF/|Constitui[cç][aã]o(?:\s+Federal)?\s+de|"
                    r"arts?\.|artigos?|§§?|incisos?|par[aá]grafo|se[cç][aã]o|se[cç][oõ]es)\s*(?:n[º°o.]*\s*)?"
                    r"(?:\d[\d.]*(?:/\d{2,4})?[º°]?(?:\s*(?:,|e|a)\s*)?)+", re.I)
# seções que não afirmam fatos do imóvel: a lista de fontes e as lacunas (o que pedir por LAI)
_SECAO_PULADA = re.compile(r"fontes|lacunas|refer[eê]ncias", re.I)


def _valores(token):
    """Leituras possíveis de um número escrito, com as casas decimais mostradas: [(valor, casas), ...]."""
    t = token.lstrip("-")
    sinal = -1 if token.startswith("-") else 1
    leituras = []
    if "," in t and "." in t:
        if t.rfind(",") > t.rfind("."):  # 1.234,56
            inteiro, dec = t.replace(".", "").split(",", 1) if t.count(",") == 1 else (None, None)
        else:  # 1,234.56
            inteiro, dec = t.replace(",", "").split(".", 1) if t.count(".") == 1 else (None, None)
        if inteiro is not None:
            leituras.append((f"{inteiro}.{dec}", len(dec)))
    elif "," in t:
        partes = t.split(",")
        if len(partes) == 2:
            leituras.append((f"{partes[0]}.{partes[1]}", len(partes[1])))  # 5,5 (decimal brasileiro)
        if all(len(p) == 3 for p in partes[1:]):
            leituras.append((t.replace(",", ""), 0))  # 1,445 (milhar em inglês)
    elif "." in t:
        partes = t.split(".")
        if all(len(p) == 3 for p in partes[1:]):
            leituras.append((t.replace(".", ""), 0))  # 1.445 (milhar brasileiro)
        if len(partes) == 2:
            leituras.append((t, len(partes[1])))  # 5523121.95 ou -8.0632682
    else:
        leituras.append((t, 0))
    out = []
    for s, casas in leituras:
        try:
            out.append((sinal * float(s), casas))
        except ValueError:
            pass
    return out


def _numeros(texto):
    """[(token, [(valor, casas)], escala)] de cada número do texto, fora links e citações [E#]."""
    limpo = _NORMA.sub(" ", _CITACAO.sub(" ", _LINK.sub(" ", texto)))
    achados = []
    for m in _NUM.finditer(limpo):
        esc = _ESCALA.match(limpo, m.end())
        mult = _ESCALAS[esc.group(1).lower()] if esc else 1
        achados.append((m.group(), _valores(m.group()), mult))
    return achados


def _texto_evidencia(ev):
    return " ".join(str(ev.get(c) or "") for c in ("trecho", "valor", "periodo", "fonte"))


def _bate(v, casas, mult, alvo):
    """O número do laudo (v, com `casas` decimais, × mult) é o alvo arredondado como o laudo mostra?"""
    tol = 0.5 * 10 ** -casas * mult + 1e-9 * max(1, abs(alvo))
    return abs(v * mult - alvo) <= tol


def _na_fonte(token, leituras, mult, ev_textos, ev_valores):
    if any(token in t for t in ev_textos):
        return True
    for v, casas in leituras:
        for alvo in ev_valores:
            # o laudo pode mostrar uma fração da fonte como porcentagem (0,02 → 2%)
            if _bate(v, casas, mult, alvo) or _bate(v, casas, mult, alvo * 100):
                return True
    return False


def _resultado_de_conta(leituras, mult, outros):
    """O número é a + b, a − b, a × b ou a ÷ b (também em %) de dois outros números da linha (ou do item pai)?"""
    for (a, _), (b, _) in itertools.permutations(outros, 2):
        candidatos = [a + b, a - b, a * b]
        if b:
            candidatos += [a / b, 100 * a / b, 100 * (a / b - 1)]
        for v, casas in leituras:
            if any(_bate(v, casas, mult, c) for c in candidatos):
                return True
    # soma de todos os outros (30 + 179 + 179 = 388)
    if len(outros) > 2:
        total = sum(a for a, _ in outros)
        return any(_bate(v, casas, mult, total) for v, casas in leituras)
    return False


def _blocos(documento):
    """(linha, citações, texto do item pai): um item recuado sem [E#] herda as citações do item de cima."""
    pai, pulando = None, False
    for linha in documento.splitlines():
        s = linha.strip()
        if s.startswith("#"):
            pulando, pai = bool(_SECAO_PULADA.search(s)), None
            continue
        if pulando or not s or set(s) <= set("|-: "):
            pai = None if not s else pai
            continue
        if s.startswith(">") and not _ID.search(s):
            continue  # o aviso do topo (data da consulta, "gerado com IA")
        proprias = _ID.findall(s)
        recuado = linha[:1] in (" ", "	") and s[:1] in "-*" or bool(re.match(r"\d+\.\s", s) and pai)
        if recuado and pai:
            yield s, proprias or pai[1], pai[0]
        else:
            yield s, proprias, ""
            pai = (s, proprias)


def _frases(linha):
    if linha.startswith("|"):  # linha de tabela: a linha inteira é a unidade
        return [linha]
    return _FRASE.split(linha)


def conferir(documento, dossie):
    """Lista de problemas: [{"numero", "trecho_laudo", "evidencias", "motivo"}]. Vazia = tudo bate."""
    por_id = {e.get("id"): e for e in dossie or []}
    problemas = []
    for linha, cit_linha, texto_pai in _blocos(documento or ""):
        texto_linha = re.sub(r"^(\d+\.|[-*])\s+", "", linha)  # o número do item de lista não é dado
        conta = bool(_CONTA.search(texto_linha) or _CONTA.search(texto_pai))
        # numa conta, os números do item pai também são operandos; "dobro" e "%" trazem 2 e 100 implícitos
        extras = [(l[0][0] * m, l[0][1]) for _, l, m in _numeros(texto_pai) if l] if conta else []
        if conta and re.search(r"dobr", texto_linha + texto_pai, re.I):
            extras.append((2.0, 0))
        for frase in _frases(texto_linha):
            nums = _numeros(frase)
            if not nums:
                continue
            ids = _ID.findall(frase) or cit_linha
            faltando = [i for i in ids if i not in por_id]
            for i in faltando:
                problemas.append({"numero": None, "trecho_laudo": frase[:200], "evidencias": [i],
                                  "motivo": f"{i} não existe no dossiê"})
            evs = [por_id[i] for i in ids if i in por_id]
            ev_textos = [_texto_evidencia(e) for e in evs]
            ev_valores = [v for t in ev_textos for _, ls, m in _numeros(t) for v, _ in ls]
            verificados, pendentes = [], []
            for token, leituras, mult in nums:
                if not leituras:
                    continue
                if evs and _na_fonte(token, leituras, mult, ev_textos, ev_valores):
                    verificados.append((leituras[0][0] * mult, leituras[0][1]))
                else:
                    pendentes.append((token, leituras, mult))
            for token, leituras, mult in pendentes:
                outros = verificados + extras + [(l[0][0] * m, l[0][1]) for t, l, m in pendentes if t != token]
                if conta and _resultado_de_conta(leituras, mult, outros):
                    continue
                motivo = ("conta do laudo que não fecha com os números da linha" if conta and evs else
                          f"não aparece no trecho de {', '.join(ids)}" if ids else "número sem [E#] ao lado")
                problemas.append({"numero": token, "trecho_laudo": frase[:200], "evidencias": ids,
                                  "motivo": motivo})
    return problemas


def resumo(problemas, limite=15):
    """Texto curto dos problemas, para o log e para quem desenvolve."""
    linhas = [f"- {p['numero'] or ''} ({p['motivo']}): {p['trecho_laudo'][:120]}" for p in problemas[:limite]]
    if len(problemas) > limite:
        linhas.append(f"- … e mais {len(problemas) - limite}")
    return "\n".join(linhas)
