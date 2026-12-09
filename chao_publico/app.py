"""Chão Público: chat com agentes que documentam imóveis ociosos e a função social deles.

streamlit run app.py
"""

import json
import logging
import re
from datetime import datetime
from pathlib import Path

import anthropic
import pandas as pd
import streamlit as st

import agentes
import conferencia
import exportar
import fontes
import historico

logging.getLogger("fontTools").setLevel(logging.ERROR)  # avisos de fonte do PDF, sem efeito no resultado
MARCA = Path(__file__).parent / "marca" / "png"  # identidade visual: marca/gerar_marca.py e .streamlit/config.toml
st.set_page_config(page_title="Chão Público", page_icon=str(MARCA / "icone.png"), layout="wide")
# o tema não tem cor de título: os títulos ficam no azul da marca por CSS
st.html("<style>[data-testid='stMain'] :is(h1, h2, h3, h4) { color: #1D5266 !important; }</style>")

ETAPAS = {
    "triagem": "🚦 Triagem: o imóvel parece mesmo ocioso?",
    "pesquisador": "🔎 Pesquisador: consultando bases públicas",
    "redator": "✍️ Redator: escrevendo o laudo",
    "regra_7b": "🔢 Conferindo cada número do laudo no trecho da fonte citada (regra, sem IA)",
    "revisor": "🧐 Revisor: conferindo cada número",
    "correcao": "✍️ Redator: corrigindo o que o revisor apontou",
    "conservador": "✍️ Redator: retirando o que não pôde ser confirmado",
    "lai": "📨 Escrevendo os pedidos de acesso à informação",
    "leitor": "📎 Lendo os documentos enviados",
    "acompanhamento": "🔄 Procurando novidades desde o laudo",
    "conversa": "💬 Respondendo com base no laudo e no dossiê",
}

AVISO_ENVIO = ("O pedido e os documentos enviados vão para a Anthropic (EUA), que roda o modelo. Não escreva nome "
               "nem dados de pessoas. O app mascara CPF no texto antes de enviar, mas não reconhece nomes, e foto ou "
               "PDF escaneado vai inteiro.")

# CPF formatado (123.456.789-01) ou 11 dígitos logo depois da palavra CPF. Número solto de 11 dígitos sem a
# palavra não é mascarado, para não apagar inscrição, processo ou outro número público do laudo.
_CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|(\bCPF[\s:nº°.]{0,6})\d{11}\b", flags=re.I)


def mascarar_cpf(texto):
    """Troca CPF por ***.***.***-** antes de o texto sair deste computador."""
    return _CPF.sub(lambda m: (m.group(1) or "") + "***.***.***-**", texto)


ROTULOS_FERRAMENTA = {
    "web_search": "busca na web", "web_fetch": "lendo página", "ler_pagina": "lendo página (leitura própria)",
    "geocodificar_endereco": "geocodificando", "suscetibilidade_inundacao": "cartas de inundação (SGB)",
    "contratos_federais": "contratos federais (Compras.gov.br)", "ckan_buscar": "dados abertos (CKAN)",
    "ckan_ler_recurso": "lendo dados abertos", "iptu_recife": "IPTU do Recife",
    "iptu_recife_proximos": "IPTU do Recife (lotes próximos)", "consultar_cnpj": "CNPJ", "municipio_ibge": "IBGE",
    "portal_transparencia": "Portal da Transparência", "registrar_evidencia": "evidência registrada",
    "imoveis_uniao_proximos": "cadastro da SPU", "dados_gov_buscar": "catálogo dados.gov.br",
    "dados_gov_conjunto": "conjunto dados.gov.br",
}

ss = st.session_state
ss.setdefault("conversa", [])   # [{papel, texto, resultado?}]
ss.setdefault("dossie", [])
ss.setdefault("documento", None)
ss.setdefault("custo_total", 0.0)
ss.setdefault("chave_ok", None)
ss.setdefault("id_laudo", None)      # laudo desta consulta no histórico (ajustes atualizam o mesmo)
ss.setdefault("coordenadas", None)
ss.setdefault("tela", "inicio")
ss.setdefault("modo_conversa", False)  # perguntas sobre o laudo, sem mudar o laudo
ENV = fontes.ler_env()  # chaves locais de quem roda o app (chao_publico/.env, fora do Git)
DEV = ENV.get("MODO_DESENVOLVEDOR") == "1"  # mostra revisões e notas internas; a população não vê

URL_CHAVE_IA = "https://platform.claude.com/settings/keys"
URL_TRANSPARENCIA = "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email"
URL_DADOS_GOV = "https://dados.gov.br"


def campo_chave(rotulo, nome_env, ajuda):
    """Chave de base pública. A que vem do .env local fica no servidor: o valor nunca vai para o navegador."""
    if ENV.get(nome_env):
        st.caption(f"✅ {rotulo}: usando a do `.env` deste computador.")
        return ENV[nome_env]
    return st.text_input(rotulo, type="password", help=ajuda)


# ---------------------------------------------------------------- barra lateral
with st.sidebar:
    st.image(str(MARCA / "logo-horizontal.png"), width=190)
    st.caption("Imóvel ocioso vira prova: quanto o abandono custa, se a lei está sendo aplicada e se o imóvel "
               "pode cumprir função social.")
    laudados = historico.listar()
    # menu de telas: botões em pílula, com ícone; a tela aberta fica destacada
    with st.container(key="nav", gap="small"):
        for nome, rotulo, icone in (("inicio", "Como começar", ":material/home:"),
                                    ("consulta", "Consulta", ":material/search:"),
                                    ("laudados", f"Laudados ({len(laudados)})", ":material/map:")):
            if st.button(rotulo, icon=icone, key=f"nav_{nome}", type="tertiary", width="stretch"):
                ss.tela = nome
                st.rerun()
    tela = ss.tela
    st.html(f"""<style>
      .st-key-nav button {{ justify-content: flex-start; border-radius: 999px; padding: 0.5rem 1rem;
                            color: #1B2A31; }}
      .st-key-nav button > div {{ justify-content: flex-start; }}
      .st-key-nav {{ gap: 0.2rem; }}
      .st-key-nav button p {{ font-size: 1.05rem; }}
      .st-key-nav button [data-testid="stIconMaterial"] {{ font-size: 1.4rem; margin-right: 0.35rem; }}
      .st-key-nav button:hover {{ background: #E2EAEE; color: #1D5266; }}
      .st-key-nav_{tela} button {{ background: #DCE6EB; color: #1D5266; }}
      .st-key-nav_{tela} button p {{ font-weight: 700; }}
    </style>""")
    st.divider()

    # o modo assinatura só existe com MODO_ASSINATURA=1 no .env local: um app publicado nunca o mostra
    usar_assinatura = ENV.get("MODO_ASSINATURA") == "1" and st.radio(
        "Como rodar os agentes", ["assinatura", "chave"], horizontal=True,
        format_func={"assinatura": "Minha assinatura (testes)", "chave": "Chave da API"}.get) == "assinatura"
    chave = None
    if usar_assinatura:
        st.info("Usando o login do seu Claude Code. Não gasta crédito de API, mas consome o limite da assinatura.")
    else:
        chave = st.text_input("Sua chave da API da Anthropic", type="password", placeholder="sk-ant-…",
                              help="Fica só na memória desta sessão do navegador. Não é gravada em disco nem "
                                   "enviada a nenhum outro serviço. Passo a passo em **Como começar**.")
        if chave and ss.get("chave_validada") != chave:
            with st.spinner("conferindo a chave…"):
                ok, msg = agentes.validar_chave(chave)
            ss.chave_validada, ss.chave_ok, ss.chave_msg = chave, ok, msg
        if chave and ss.chave_ok is not None:
            (st.success if ss.chave_ok else st.error)(ss.chave_msg)
    pronto = usar_assinatura or bool(chave and ss.chave_ok)

    with st.expander("Chaves das bases públicas (opcionais)", expanded=False):
        st.caption("Como conseguir cada uma: veja **Como começar**.")
        chave_transp = campo_chave("Chave do Portal da Transparência", "PORTAL_TRANSPARENCIA_CHAVE",
                                   "Gratuita, pedida com seu e-mail no site do Portal da Transparência.")
        chave_dados_gov = campo_chave("Token do dados.gov.br", "DADOS_GOV_TOKEN",
                                      "Gratuito: dados.gov.br > Entrar com gov.br > Minha Conta.")
        if fontes.ARQUIVO_SPU.exists():
            st.caption("✅ Cadastro georreferenciado da SPU carregado.")
        else:
            st.caption(f"⚠️ Sem o cadastro da SPU. [Baixe no navegador]({fontes.URL_SPU}) e salve como "
                       "`chao_publico/dados/spu_pontos.geojson`.")
        st.caption("Sem essas chaves, o agente usa as outras bases.")
    modelo = st.selectbox("Modelo", list(agentes.MODELOS), format_func=agentes.MODELOS.get)
    esforco = st.select_slider("Profundidade", ["low", "medium", "high"], value="medium",
                               format_func={"low": "rápida", "medium": "padrão", "high": "minuciosa"}.get,
                               help="Mais profundidade = mais buscas e mais custo.")
    # para a população a revisão é sempre interna e com correção; só quem desenvolve pode desligar
    corrigir = st.toggle("[dev] Corrigir automaticamente após a revisão", value=True) if DEV else True

    st.divider()
    st.metric("Custo equivalente na API (não cobrado)" if usar_assinatura else "Custo estimado nesta sessão",
              f"US$ {ss.custo_total:.2f}")
    st.caption(f"{len(ss.dossie)} evidências no dossiê")
    if st.button("🧹 Nova consulta (limpa tudo)", width="stretch"):
        for k in ("conversa", "dossie", "documento", "id_laudo", "coordenadas"):
            ss.pop(k)
        ss.custo_total, ss.modo_conversa = 0.0, False
        st.rerun()
    st.caption("Protótipo acadêmico. O documento gerado é ponto de partida: confira cada fonte antes de protocolar.")


# ---------------------------------------------------------------- utilidades
def novo_cliente():
    return agentes.assinatura.Assinatura() if usar_assinatura else anthropic.Anthropic(api_key=chave, max_retries=4)


def com_tratamento(acao, atual):
    """Roda `acao()` mostrando erros de forma legível. Devolve o resultado ou None."""
    def falhou(msg):
        if atual.get("status"):
            atual["status"].update(state="error")
        st.error(msg)
    try:
        return acao()
    except agentes.Recusa as e:
        falhou(f"O modelo recusou esta tarefa: {e}")
    except anthropic.RateLimitError:
        falhou("Limite de uso da sua chave atingido. Espere um pouco ou use um modelo mais barato.")
    except anthropic.APIStatusError as e:
        falhou(f"Erro da API da Anthropic ({e.status_code}): {e.message}")
    except anthropic.APIConnectionError:
        falhou("Sem conexão com a API da Anthropic.")
    except Exception as e:  # modo assinatura: limite atingido, login vencido, Claude Code ausente…
        if not usar_assinatura:
            raise
        falhou(f"Falha no modo assinatura: {e}\n\nSe for login, rode `claude` no terminal e entre de novo.")
    return None


def painel_de_etapas():
    """Cria (atual, ao_etapa, ao_evento) para mostrar o trabalho dos agentes em tempo real."""
    atual = {"status": None}

    def ao_etapa(nome):
        if atual["status"]:
            atual["status"].update(state="complete", expanded=False)
        atual["status"] = st.status(ETAPAS[nome], expanded=True)

    def ao_evento(tipo, nome, dados):
        box = atual["status"]
        rot = ROTULOS_FERRAMENTA.get(nome, nome)
        if tipo in ("web", "ferramenta"):
            if nome == "registrar_evidencia":
                box.write(f"📌 {dados.get('afirmacao', '')}" + (f" — **{dados['valor']}**" if dados.get("valor") else ""))
            else:
                detalhe = dados.get("query") or dados.get("url") or dados.get("endereco") or dados.get("termo") or ""
                if not detalhe and nome == "contratos_federais":
                    detalhe = ", ".join(dados.get("palavras_chave") or [])
                box.write(f"· {rot}: `{str(detalhe)[:120]}`" if detalhe else f"· {rot}")
        elif tipo == "resultado" and dados["erro"]:
            box.write(f"  ⚠️ {rot} falhou: {dados['resumo'][:160]}")
        elif tipo == "aviso":
            box.warning(f"{nome}: {dados}")
        elif tipo == "fim":
            box.write(f"**{dados['novas_evidencias']} evidências novas no dossiê.**")
        elif tipo == "regra_7b":
            n = len(dados["problemas"])
            box.write("**Todos os números batem com as fontes citadas.** O laudo sai sem passar pelo revisor."
                      if not n else f"**{n} número(s) sem confirmação no trecho citado.** O revisor vai conferir o laudo.")
        elif tipo == "triagem":
            box.write({"BARRAR": "**O imóvel não parece ocioso.** A pesquisa não vai começar.",
                       "AVISAR": "**Boa notícia: o imóvel já parece ter um destino social.** A pesquisa espera você "
                                 "decidir."}.get(dados["decisao"], "**Segue para a pesquisa.**"))

    return atual, ao_etapa, ao_evento


@st.cache_data(show_spinner=False, max_entries=50)
def pdf_de(texto_md):
    return exportar.laudo_pdf(texto_md)


def botoes_download(texto_md, nome, chave_widget, rotulo="laudo"):
    data = datetime.now().strftime("%Y%m%d-%H%M")
    c1, c2 = st.columns(2)
    try:
        c1.download_button(f"⬇️ Baixar {rotulo} (PDF)", pdf_de(texto_md), f"{nome}-{data}.pdf", "application/pdf",
                           key=f"pdf_{chave_widget}", width="stretch", type="primary")
    except Exception as e:  # o PDF nunca pode derrubar a tela; o .md continua disponível
        c1.caption(f"Não foi possível gerar o PDF ({type(e).__name__}). Use o .md.")
    c2.download_button(f"⬇️ Baixar {rotulo} (.md)", texto_md, f"{nome}-{data}.md", "text/markdown",
                       key=f"md_{chave_widget}", width="stretch")


def secao_pedidos_lai(res, chave_widget):
    """Pedidos de LAI do laudo: mostra se já existem, ou oferece gerar."""
    if res.get("pedidos_lai"):
        with st.expander("📨 Pedidos de acesso à informação (LAI), prontos para protocolar", expanded=False):
            st.markdown(res["pedidos_lai"])
            botoes_download(res["pedidos_lai"], "pedidos-lai-chao-publico", f"lai_{chave_widget}", "pedidos")
        return
    if not pronto:
        return
    if st.button("📨 Gerar os pedidos de LAI que fecham as lacunas do laudo", key=f"gerar_lai_{chave_widget}"):
        atual, ao_etapa, ao_evento = painel_de_etapas()
        ctx = fontes.Contexto(chave_transp, list(res.get("dossie") or []), chave_dados_gov)

        def gerar():
            ao_etapa("lai")
            return agentes.gerar_pedidos_lai(novo_cliente(), modelo, res["documento"], ctx, ao_evento, esforco)
        saida = com_tratamento(gerar, atual)
        if saida:
            res["pedidos_lai"], custo = saida
            ss.custo_total += custo
            if res.get("id_historico"):
                historico.anexar_pedidos_lai(res["id_historico"], res["pedidos_lai"])
            st.rerun()


MIN_CARACTERES_DOC = 80  # sem contar espaços; abaixo disso o arquivo não tem fato a extrair


def preparar_documentos(arquivos):
    """Converte os arquivos enviados no formato do leitor. Devolve (documentos, problemas)."""
    import base64
    import io
    from pypdf import PdfReader
    docs, problemas = [], []
    curto = ("**{}**: tem só {} caracteres de texto, pouco demais para ser uma resposta de LAI, matrícula ou "
             "certidão. O arquivo não foi enviado ao leitor.")
    for arq in arquivos:
        dados, nome = arq.getvalue(), arq.name
        tipo = nome.lower().rsplit(".", 1)[-1]
        if tipo in ("txt", "md"):
            texto = dados.decode("utf-8", errors="replace")
            n = len("".join(texto.split()))
            if n < MIN_CARACTERES_DOC:  # um "teste" não deve custar uma rodada de leitor, redator e revisor
                problemas.append(curto.format(nome, n))
            else:
                docs.append({"nome": nome, "texto": mascarar_cpf(texto)})
            continue
        if tipo == "pdf":
            try:
                texto = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(dados)).pages)
            except Exception:
                texto = ""
            if len(texto.strip()) >= 200:  # PDF digital: o texto basta
                docs.append({"nome": nome, "texto": mascarar_cpf(texto[:60000])})
                continue
            bloco = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                                    "data": base64.standard_b64encode(dados).decode()}}
        else:  # foto do documento
            mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}.get(tipo)
            bloco = {"type": "image", "source": {"type": "base64", "media_type": mime,
                                                 "data": base64.standard_b64encode(dados).decode()}}
        if usar_assinatura:
            problemas.append(f"**{nome}**: é escaneado ou foto, e o modo assinatura só lê documento com texto. "
                             "Use o modo chave de API para este arquivo.")
        else:
            docs.append({"nome": nome, "bloco": bloco})
    return docs, problemas


def secao_anexar(res, chave_widget):
    """Envio de documentos (matrícula, resposta de LAI…) que atualizam o dossiê e o laudo."""
    if not pronto:
        return
    with st.expander("📎 Anexar documentos para atualizar o laudo (matrícula, resposta de LAI, certidão…)"):
        st.caption("O leitor extrai os fatos do documento para o dossiê. Se houver fato novo, o laudo é reescrito "
                   "e conferido; se não houver, o laudo fica como está. Nome e CPF de pessoas físicas não entram "
                   "no laudo.")
        st.warning(AVISO_ENVIO, icon="⚠️")
        arquivos = st.file_uploader("Documentos", type=["pdf", "txt", "md", "png", "jpg", "jpeg", "webp"],
                                    accept_multiple_files=True, key=f"up_{chave_widget}",
                                    label_visibility="collapsed")
        if arquivos and st.button("Atualizar o laudo com estes documentos", type="primary",
                                  key=f"atualizar_{chave_widget}"):
            docs, problemas = preparar_documentos(arquivos)
            for p in problemas:
                st.warning(p)
            if not docs:
                return
            atual, ao_etapa, ao_evento = painel_de_etapas()
            ctx = fontes.Contexto(chave_transp, ss.dossie, chave_dados_gov)
            pedido_original = next((m["texto"] for m in ss.conversa if m["papel"] == "user"), "")
            novo = com_tratamento(lambda: agentes.atualizar_com_documentos(
                novo_cliente(), modelo, docs, ctx, ao_etapa, ao_evento, res["documento"], pedido_original,
                corrigir=corrigir, esforco=esforco), atual)
            if novo and novo.get("status") == "sem_novidade":  # o laudo fica como está: nada a salvar
                atual["status"].update(state="complete", expanded=False)
                ss.custo_total += novo["custo_usd"]
                ss.conversa.append({"papel": "user", "texto": "📎 Documentos anexados: "
                                    + ", ".join(d["nome"] for d in docs)})
                ss.conversa.append({"papel": "assistant", "texto": "ℹ️ **Nenhum fato novo nos documentos: o laudo "
                                    "não mudou.**\n\n" + (novo.get("resumo_pesquisa") or "").strip()})
                st.rerun()
            elif novo:
                novo["dossie"] = list(ss.dossie)
                ss.id_laudo = historico.salvar(novo, pedido_original, ss.coordenadas, modelo, id_existente=ss.id_laudo)
                novo["id_historico"] = ss.id_laudo
                ss.documento = novo["documento"]
                ss.custo_total += novo["custo_usd"]
                ss.conversa.append({"papel": "user", "texto": "📎 Documentos anexados: "
                                    + ", ".join(d["nome"] for d in docs)})
                ss.conversa.append({"papel": "assistant", "texto": novo["documento"], "resultado": novo})
                st.rerun()


def mostrar_barrado(res, chave_widget, ultimo):
    """A triagem parou antes da pesquisa: só a justificativa, e a opção de seguir mesmo assim.

    status "barrado": o imóvel está claramente em uso. status "destinado": já tem destino social (boa notícia)."""
    if res.get("status") == "destinado":
        st.success("**Boa notícia: este imóvel já parece ter um destino social.** A triagem achou as fontes abaixo, "
                   "e a pesquisa completa (de 7 a 18 minutos) ainda não começou.", icon="🎉")
        dica = ("O laudo ainda pode ajudar a acompanhar e cobrar o que foi prometido: prazo da obra, número de "
                "famílias, se a obra parou.")
        botao = "Continuar mesmo assim"
    else:
        st.warning("**Laudo não gerado.** A triagem achou que este imóvel não está ocioso, então a pesquisa (de 7 a "
                   "18 minutos) nem começou.", icon="🚦")
        dica = ("Se você sabe de algo que a busca não mostrou (o prédio fechou, está vazio por dentro, a obra "
                "parou), gere o laudo mesmo assim.")
        botao = "Gerar o laudo mesmo assim"
    st.markdown(res["documento"])
    if ultimo and res.get("pedido"):
        st.caption(dica)
        if st.button(botao, key=f"forcar_{chave_widget}", type="primary"):
            ss.forcar_pedido = res["pedido"]
            st.rerun()


def mostrar_resultado(res, chave_widget, ultimo=False):
    status = res.get("status", "aprovado" if res.get("veredito") == "APROVADO" else "pendente")
    if status in ("barrado", "destinado"):
        return mostrar_barrado(res, chave_widget, ultimo)
    if DEV and res.get("revisoes") is not None:  # quem desenvolve vê o veredito cru e todas as revisões
        rotulo = {"aprovado": "aprovado", "conservador": "pendente → versão conservadora", "pendente": "pendente",
                  "aprovado_regra": "aprovado pela regra 7b, sem revisor"}
        st.info(f"[dev] veredito: **{rotulo.get(status, status)}** · rodadas de correção: "
                f"{res.get('rodadas_correcao', '?')}")
    elif status == "aprovado":
        st.caption("✅ Laudo revisado: cada número foi conferido com a fonte citada.")
    elif status == "aprovado_regra":
        st.caption("✅ Cada número do laudo foi achado no trecho da fonte citada (conferência automática, sem IA). "
                   "O texto em volta dos números não passou pelo revisor.")
    elif status == "conservador":
        st.caption("✅ Laudo revisado. Pontos que não puderam ser confirmados nas fontes foram retirados.")
    else:
        st.caption("⚠️ Revisão incompleta: confira as fontes antes de usar o laudo.")
    st.markdown(res["documento"])
    botoes_download(res["documento"], "laudo-chao-publico", chave_widget)
    if ultimo and pronto and not ss.modo_conversa:
        if st.button("💬 Tirar dúvidas sobre este laudo", key=f"conversa_{chave_widget}", width="stretch"):
            ss.modo_conversa = True
            st.rerun()
    secao_pedidos_lai(res, chave_widget)
    if ultimo:  # só o laudo mais recente recebe documentos
        secao_anexar(res, chave_widget)
    dossie = res.get("dossie") or []
    with st.expander(f"Dossiê: {len(dossie)} evidências"):
        if dossie:
            st.dataframe(pd.DataFrame(dossie).reindex(columns=["id", "afirmacao", "valor", "periodo", "fonte",
                                                                "tipo", "url"]),
                         hide_index=True, width="stretch", column_config={"url": st.column_config.LinkColumn("url")})
            st.download_button("⬇️ Baixar dossiê (.json)", json.dumps(dossie, ensure_ascii=False, indent=2),
                               "dossie-chao-publico.json", "application/json", key=f"dos_{chave_widget}")
    if DEV:
        if res.get("conferencia_7b"):
            with st.expander(f"[dev] Regra 7b: {len(res['conferencia_7b'])} número(s) acusados"):
                st.markdown(conferencia.resumo(res["conferencia_7b"], limite=50))
        for i, rev in enumerate(res.get("revisoes") or [], 1):
            with st.expander(f"[dev] Revisão {i}" + (" (última)" if i == len(res["revisoes"]) > 1 else "")):
                st.markdown(rev)
        if res.get("resumo_pesquisa"):
            with st.expander("[dev] Notas do pesquisador"):
                st.markdown(res["resumo_pesquisa"])
    if res.get("tokens"):
        t = res["tokens"]
        st.caption(f"Custo estimado: US$ {res['custo_usd']:.2f} · "
                   f"{t['entrada'] + t['cache_lido'] + t['cache_gravado']:,} tokens de entrada · "
                   f"{t['saida']:,} de saída · {t['buscas_web']} buscas na web")


# ---------------------------------------------------------------- tela: como começar
if tela == "inicio":
    st.title("Como começar")

    st.subheader("A ideia")
    st.markdown(
        "Muitos prédios e terrenos ficam vazios por anos enquanto falta moradia, abrigo e equipamento público. "
        "Quando são **públicos**, o abandono custa dinheiro: vigilância, manutenção, aluguel pago para "
        "funcionar em outro lugar. Quando são **privados**, a Constituição e o Estatuto da Cidade exigem que "
        "cumpram uma função social, e o município tem instrumentos para isso, como o IPTU progressivo.\n\n"
        "O Chão Público transforma um imóvel ocioso em um **laudo com fonte para cada número**, para que um "
        "movimento social, a Defesa Civil ou um órgão público possa levar o caso ao Ministério Público, à "
        "Defensoria, ao Tribunal de Contas, à Câmara ou ao próprio órgão dono do imóvel. O laudo responde a "
        "três perguntas:\n\n"
        "- **Quanto o abandono custa ao poder público?**\n"
        "- **A lei está sendo aplicada?** IPTU cobrado ano a ano, dívida, IPTU progressivo e demais "
        "instrumentos da função social.\n"
        "- **O imóvel pode cumprir uma função social?** Risco de enchente, área, conservação e entorno. O laudo "
        "não escolhe o uso: se vira moradia, abrigo ou creche é decisão do órgão responsável."
    )

    st.subheader("Como funciona")
    st.markdown(
        "Três agentes de IA trabalham em sequência, cada um com uma tarefa só:\n\n"
        "1. 🔎 **Pesquisador**: consulta bases públicas (cadastro da União, IPTU, cartas de inundação, "
        "contratos, Diário Oficial, Tribunais de Contas, imprensa) e registra cada fato num dossiê, com o link "
        "e o trecho exato da fonte.\n"
        "2. ✍️ **Redator**: escreve o laudo usando **só** o dossiê. Ele não pesquisa nada: o que não foi "
        "encontrado aparece como \"não encontrado\", nunca como suposição.\n"
        "3. 🧐 **Revisor**: confere cada número contra a fonte e refaz as consultas. Se achar erro, devolve ao "
        "redator. O que não puder ser confirmado sai do laudo.\n\n"
        "O laudo não nomeia pessoas físicas, não acusa ninguém e não substitui vistoria nem parecer jurídico. "
        "É um ponto de partida documentado: confira as fontes antes de protocolar."
    )

    st.subheader("O que você faz, passo a passo")
    st.markdown(
        "1. **Configure o acesso** (abaixo): cole a chave de IA na barra lateral e, se quiser, as chaves do "
        "governo.\n"
        "2. **Descreva o imóvel** na tela **Consulta**: endereço, nome do prédio, quem é o dono, há quanto "
        "tempo está vazio. Exemplo: *Prédio do antigo INSS na Av. Dantas Barreto, Santo Antônio, Recife (PE), "
        "vazio há anos.*\n"
        "3. **Acompanhe os agentes** trabalhando. Uma consulta leva alguns minutos.\n"
        "4. **Leia o laudo** e o dossiê com as fontes. Peça ajustes no próprio chat, se precisar.\n"
        "5. **Baixe o laudo** em PDF.\n"
        "6. **Gere os pedidos de acesso à informação (LAI)**: o app escreve um pedido para cada órgão que "
        "tem os dados que faltaram, com o canal de protocolo e os prazos. Você só copia e protocola.\n"
        "7. **Quando as respostas chegarem** (resposta da LAI, certidão de matrícula, vistoria), anexe os "
        "documentos embaixo do laudo. Ele é reescrito e revisado com os dados novos.\n"
        "8. **Veja os imóveis laudados** no mapa da tela **Laudados** e reabra qualquer um para continuar."
    )

    st.subheader("Configure o acesso")
    st.markdown(
        "O Chão Público não tem conta nem login. Ele funciona com **chaves de acesso** que você mesmo gera: "
        "uma chave de IA, que é obrigatória, e duas chaves de bases do governo, que são opcionais e gratuitas. "
        "Cada chave fica só na memória desta aba do navegador e é enviada apenas ao serviço que a emitiu. "
        "Nada é gravado: quando você fecha a aba, as chaves somem, e na próxima visita é preciso colar de novo."
    )
    if pronto:
        st.success("✅ Sua chave de IA está pronta. Vá para **Consulta** na barra lateral.")

    st.markdown(
        "| chave | precisa? | custa? | para que serve |\n"
        "|:--|:--|:--|:--|\n"
        "| **Chave de IA** | sim | paga por uso | roda os agentes que pesquisam, escrevem e revisam o laudo |\n"
        "| **Portal da Transparência** | não | grátis | contratos e despesas federais ligados ao imóvel "
        "(vigilância, manutenção, aluguel) |\n"
        "| **dados.gov.br** | não | grátis | procurar bases federais no catálogo, como os cadastros de "
        "Imóveis da União |"
    )

    st.markdown("#### 1. Chave de IA (obrigatória)")
    st.markdown(
        "É ela que paga o trabalho dos agentes. Hoje o Chão Público funciona com o **Claude**, da Anthropic. "
        "O suporte a outros modelos está nos planos.\n\n"
        "1. Crie uma conta na [plataforma da Anthropic](https://platform.claude.com).\n"
        "2. Na área de cobrança (*Billing*), adicione crédito. É pré-pago: você só gasta o que colocou.\n"
        f"3. Em [*API Keys*]({URL_CHAVE_IA}), clique em *Create Key* e copie a chave (começa com `sk-ant-`).\n"
        "4. Cole a chave na barra lateral, em **Sua chave da API da Anthropic**.\n\n"
        "**Quanto custa:** cada consulta faz várias chamadas ao modelo e várias buscas na web. A barra lateral "
        "mostra a estimativa em dólares. Para gastar menos, troque o modelo para o Sonnet ou baixe a "
        "profundidade para *rápida*.\n\n"
        "**Dica:** defina um limite de gasto mensal na própria plataforma. Assim, nenhum erro passa do valor "
        "que você escolheu."
    )

    st.markdown("#### 2. Chave do Portal da Transparência (opcional)")
    st.markdown(
        "O [Portal da Transparência](https://portaldatransparencia.gov.br), mantido pela Controladoria-Geral "
        "da União (CGU), reúne os gastos do governo federal. Com a chave, o pesquisador consegue procurar "
        "contratos e despesas ligados ao imóvel, que entram no cálculo de **quanto o abandono custa**.\n\n"
        f"1. Abra a [página de cadastro da API]({URL_TRANSPARENCIA}).\n"
        "2. Siga o cadastro. A chave chega no seu e-mail.\n"
        "3. Cole a chave na barra lateral, em **Chaves das bases públicas → Chave do Portal da Transparência**.\n\n"
        "A chave é ligada ao seu cadastro e só lê dados públicos: com ela não dá para alterar nada."
    )

    st.markdown("#### 3. Token do dados.gov.br (opcional)")
    st.markdown(
        f"O [dados.gov.br]({URL_DADOS_GOV}) é o catálogo de dados abertos do governo federal. Com o token, o "
        "pesquisador procura conjuntos de dados federais sobre o imóvel, como os cadastros de Imóveis da "
        "União da Secretaria do Patrimônio da União (SPU).\n\n"
        f"1. Entre no [dados.gov.br]({URL_DADOS_GOV}) com a sua conta **gov.br**.\n"
        "2. Abra **Minha Conta** e gere ou copie o token de acesso à API.\n"
        "3. Cole o token na barra lateral, em **Chaves das bases públicas → Token do dados.gov.br**.\n\n"
        "O token é ligado à sua conta gov.br e só lê o catálogo público."
    )

    st.markdown("#### Sem chave nenhuma do governo também funciona")
    st.markdown(
        "Estas bases não pedem chave e são consultadas sempre: cartas de inundação e risco geológico do "
        "Serviço Geológico do Brasil, IPTU da Prefeitura do Recife, contratos federais do Compras.gov.br, "
        "portais de dados abertos de estados e municípios, OpenStreetMap, IBGE e CNPJ (BrasilAPI), além de "
        "busca na web em Diário Oficial, TCU, TCE e imprensa. As chaves opcionais só acrescentam fontes."
    )

    with st.expander("Para quem roda o app no próprio computador"):
        st.markdown(
            "- **Cadastro da SPU:** o site da SPU bloqueia download automático. "
            f"[Baixe o arquivo no navegador]({fontes.URL_SPU}) e salve como "
            "`chao_publico/dados/spu_pontos.geojson`. Sem ele, o pesquisador não verifica se o prédio está "
            "no cadastro da União.\n"
            "- **Chaves fixas:** as chaves das bases podem ficar no arquivo `chao_publico/.env` "
            "(`PORTAL_TRANSPARENCIA_CHAVE=…` e `DADOS_GOV_TOKEN=…`). Elas ficam no servidor e não aparecem "
            "no navegador. Não use esse arquivo para colocar chaves pessoais num app aberto ao público."
        )
    st.stop()

# ---------------------------------------------------------------- tela: imóveis laudados
if tela == "laudados":
    st.title("Imóveis laudados")
    if not laudados:
        st.info("Nenhum laudo salvo ainda. Cada consulta concluída aparece aqui e no mapa.")
        st.stop()
    def ultima_verificacao(r):
        return (r.get("acompanhamentos") or [None])[0]

    def tem_novidade(r):
        return bool((ultima_verificacao(r) or {}).get("novidade"))

    def abrir_na_consulta(r, conversar=False):
        """Carrega o laudo salvo na tela Consulta; com `conversar`, já no modo conversa."""
        res = {"documento": r["documento"], "dossie": r.get("dossie") or [], "status": r.get("status"),
               "pedidos_lai": r.get("pedidos_lai"), "id_historico": r["id"]}
        ss.conversa = [{"papel": "user", "texto": r.get("pedido") or r["titulo"]},
                       {"papel": "assistant", "texto": r["documento"], "resultado": res}]
        ss.dossie, ss.documento, ss.id_laudo = list(res["dossie"]), r["documento"], r["id"]
        ss.coordenadas = (r["lat"], r["lon"]) if r.get("lat") else None
        ss.modo_conversa = conversar
        ss.tela = "consulta"
        st.rerun()

    def verificar_novidades(regs):
        """Roda o agente de acompanhamento em cada laudo e guarda o resultado no histórico."""
        for r in regs:
            atual, ao_etapa, ao_evento = painel_de_etapas()
            ao_etapa("acompanhamento")
            atual["status"].update(label=f"{ETAPAS['acompanhamento']}: {r['titulo']}")
            reg = com_tratamento(lambda: agentes.acompanhar(novo_cliente(), r["titulo"], r.get("pedido"), r["data"],
                                                            r["documento"], ao_evento), atual)
            if not reg:
                return
            atual["status"].update(state="complete", expanded=False)
            ss.custo_total += reg["custo_usd"]
            historico.anexar_acompanhamento(r["id"], reg)
        st.rerun()

    pontos = pd.DataFrame([{"lat": r["lat"], "lon": r["lon"], "cor": "#E07A1F" if tem_novidade(r) else "#1D5266"}
                           for r in laudados if r.get("lat") and r.get("lon")])
    if not pontos.empty:
        st.map(pontos, latitude="lat", longitude="lon", color="cor", size=150, zoom=12)
    st.caption(f"{len(laudados)} laudos · {len(pontos)} no mapa"
               + (" · 🟠 laranja = novidade desde o laudo" if any(tem_novidade(r) for r in laudados) else "")
               + ". Ficam salvos só neste computador (`chao_publico/dados/laudos/`), com o pedido como foi escrito, "
               "até você apagar.")
    if pronto:
        if st.button(f"🔄 Verificar novidades de todos os {len(laudados)} imóveis", key="verificar_todos"):
            verificar_novidades(laudados)
        st.caption("Busca notícias e diários oficiais publicados depois de cada laudo: obra, leilão, cessão, "
                   "desabamento, IPTU progressivo. Usa um modelo barato, cerca de US$ 0,03 por imóvel. O laudo "
                   "não muda: para reescrevê-lo, abra na consulta e peça a atualização.")
    for r in laudados:
        ult = ultima_verificacao(r)
        titulo = (f"**{r['titulo']}** · {r['data']}" + (" · 📨 com pedidos de LAI" if r.get("pedidos_lai") else "")
                  + (" · 🆕 novidade" if tem_novidade(r) else ""))
        with st.expander(titulo):
            if ult:
                (st.warning if ult.get("novidade") else st.info)(
                    f"**{'🆕 Novidade' if ult.get('novidade') else 'Sem novidade'}** (verificado em {ult['data']})"
                    f"\n\n{ult['texto']}")
            # as ações ficam no topo: o laudo é longo, e embaixo dele ninguém acha os botões
            c1, c2, c3 = st.columns(3)
            if c1.button("💬 Tirar dúvidas sobre este laudo", key=f"conversar_{r['id']}", width="stretch",
                         type="primary", disabled=not pronto):
                abrir_na_consulta(r, conversar=True)
            if c2.button("✏️ Abrir na consulta (ajustar, pedidos de LAI)", key=f"abrir_{r['id']}", width="stretch"):
                abrir_na_consulta(r)
            if c3.button("🔄 Verificar novidades", key=f"verificar_{r['id']}", width="stretch", disabled=not pronto):
                verificar_novidades([r])
            st.markdown(r["documento"])
            botoes_download(r["documento"], "laudo-chao-publico", f"h_{r['id']}")
            if r.get("pedidos_lai"):
                st.divider()
                st.markdown(r["pedidos_lai"])
                botoes_download(r["pedidos_lai"], "pedidos-lai-chao-publico", f"hl_{r['id']}", "pedidos")
            if st.button("🗑️ Apagar este laudo deste computador", key=f"apagar_{r['id']}"):
                historico.apagar(r["id"])
                if ss.id_laudo == r["id"]:  # sem isso, o próximo ajuste regravaria o laudo apagado
                    ss.id_laudo = None
                st.rerun()
    st.stop()

# ---------------------------------------------------------------- tela: consulta
if not ss.conversa:
    st.title("Chão Público")
    st.markdown(
        "Diga qual **imóvel ocioso** você quer documentar: prédio ou terreno **público** sem uso, ou imóvel "
        "**privado** abandonado. Três agentes trabalham em sequência:\n\n"
        "1. **Pesquisador** consulta bases públicas (cadastro da SPU, IPTU municipal, cartas de inundação do Serviço "
        "Geológico do Brasil, contratos federais, dados abertos, Portal da Transparência, Diário Oficial, TCU, "
        "imprensa) e registra cada fato com a fonte;\n"
        "2. **Redator** escreve o laudo: quanto o abandono custa ao poder público, a situação fiscal (dívida de "
        "IPTU, IPTU progressivo e demais instrumentos da função social) e a aptidão do imóvel para uma função "
        "social. O uso (moradia, abrigo, creche…) fica a cargo do órgão responsável;\n"
        "3. **Revisor** confere cada número contra a fonte e devolve para correção se precisar.\n\n"
        "No fim, você baixa o laudo em PDF e pode gerar os **pedidos de acesso à informação (LAI)** prontos "
        "para protocolar.\n\n"
        "Exemplos: *Prédio do antigo INSS na Av. Dantas Barreto, Santo Antônio, Recife (PE), vazio há anos.* · "
        "*Prédio privado abandonado na Rua da Concórdia, São José, Recife (PE): o IPTU progressivo está sendo cobrado?*"
    )

ultimo_laudo = max((i for i, m in enumerate(ss.conversa) if m.get("resultado")), default=None)
for i, m in enumerate(ss.conversa):
    with st.chat_message(m["papel"]):
        if m.get("resultado"):
            mostrar_resultado(m["resultado"], i, ultimo=(i == ultimo_laudo))
        else:
            st.markdown(m["texto"])

conversando = ss.modo_conversa and bool(ss.documento)
if conversando:
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    c1.info("💬 **Modo conversa:** pergunte sobre o laudo. As respostas saem só do laudo e do dossiê, e o laudo "
            "não muda.", icon=None)
    if c2.button("Sair do modo conversa", width="stretch"):
        ss.modo_conversa = False
        st.rerun()
pedido = st.chat_input("Pergunte sobre o laudo…" if conversando else
                       "Descreva o imóvel (endereço, nome do prédio, dono…) ou peça um ajuste no laudo",
                       disabled=not pronto)
if not ss.conversa:
    st.caption("⚠️ " + AVISO_ENVIO)
if pedido:
    pedido = mascarar_cpf(pedido)
if not pronto and not ss.conversa:
    st.info("Cole sua chave da API da Anthropic na barra lateral para começar. Não tem uma? O passo a passo "
            "está em **Como começar**, no topo da barra lateral.")

# "Gerar o laudo mesmo assim" depois de a triagem barrar: o mesmo pedido, sem triagem
forcar = False
if not pedido and pronto and ss.get("forcar_pedido"):
    pedido, forcar = ss.pop("forcar_pedido"), True

if pedido and conversando and not forcar:
    anteriores = [(m["papel"], m["texto"]) for m in ss.conversa if m.get("duvida")]
    ss.conversa.append({"papel": "user", "texto": pedido, "duvida": True})
    with st.chat_message("user"):
        st.markdown(pedido)
    with st.chat_message("assistant"):
        atual, ao_etapa, ao_evento = painel_de_etapas()
        ao_etapa("conversa")
        saida = com_tratamento(lambda: agentes.responder_duvida(novo_cliente(), modelo, ss.documento, ss.dossie,
                                                                anteriores, pedido, ao_evento), atual)
        if saida:
            resposta, custo = saida
            ss.custo_total += custo
            ss.conversa.append({"papel": "assistant", "texto": resposta, "duvida": True})
            st.rerun()
        else:  # sem resposta, a pergunta sai da conversa para não ficar pendurada
            ss.conversa.pop()
elif pedido:
    ss.modo_conversa = False  # um laudo novo ou um ajuste encerra a conversa sobre o laudo anterior
    if not forcar:
        ss.conversa.append({"papel": "user", "texto": pedido})
        with st.chat_message("user"):
            st.markdown(pedido)

    with st.chat_message("assistant"):
        ctx = fontes.Contexto(chave_transp, ss.dossie, chave_dados_gov)
        atual, ao_etapa, ao_evento = painel_de_etapas()
        res = com_tratamento(lambda: agentes.executar_consulta(
            novo_cliente(), modelo, pedido, ctx, ao_etapa, ao_evento, documento_anterior=ss.documento,
            corrigir=corrigir, esforco=esforco, triar=not forcar), atual)
        if res and res.get("status") in ("barrado", "destinado"):  # nada é salvo: não há laudo
            atual["status"].update(state="complete", expanded=False)
            ss.custo_total += res["custo_usd"]
            ss.conversa.append({"papel": "assistant", "texto": res["documento"], "resultado": res})
            mostrar_resultado(res, len(ss.conversa) - 1, ultimo=True)
        elif res:
            atual["status"].update(state="complete", expanded=False)
            res["dossie"] = list(ss.dossie)
            ss.coordenadas = ctx.coordenadas or ss.coordenadas
            ss.id_laudo = historico.salvar(res, pedido, ss.coordenadas, modelo, id_existente=ss.id_laudo)
            res["id_historico"] = ss.id_laudo
            ss.documento = res["documento"]
            ss.custo_total += res["custo_usd"]
            ss.conversa.append({"papel": "assistant", "texto": res["documento"], "resultado": res})
            mostrar_resultado(res, len(ss.conversa) - 1, ultimo=True)
