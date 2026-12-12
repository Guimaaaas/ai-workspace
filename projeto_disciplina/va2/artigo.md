# artigo · Artur D. Guimarães

> registro do artefato [artigo](https://lucassf.pages.dev/ai4good/?doc=artefatos%2F6-artigo.md). o texto do
> artigo fica no Overleaf; aqui ficam o argumento, de onde veio cada parte, a auditoria e a minha resposta.

## passo 0 · veículo e modelo

- **o veículo alvo:** COMPASS, a ACM SIGCAS/SIGCHI Conference on Computing and Sustainable Societies.
  conferência, na lista de veículos de excelência em "computação e sociedade" (sem estrato CAPES, como diz
  a lista). por que ele:
  - **tema:** aceita "AI, ML and Data Science for Sustainable Societies" e "Development, Economics and
    Policy", e um sistema para movimentos de moradia cobrarem a função social do imóvel cabe nos dois.
  - **formato:** o papers track aceita "systems building" e "deployment experiences", e não exige estudo
    com pessoas. o E1 é uma avaliação técnica do sistema, sem pessoas.
  - **prazo:** a chamada de 2027 ainda não saiu (conferido em 12/12/2026). a de 2026 teve prazo em
    21/03/2026 (prorrogado), notificação em 01/05/2026 e conferência online de 27 a 31/07/2026
    ([chamada](https://compass.acm.org/call-for-papers/)). se 2027 seguir o mesmo calendário, o prazo cai
    em março de 2027. **(a conferir quando a chamada de 2027 sair.)**
  - **regras de 2026, que valem até a de 2027 sair:** sem limite de páginas; o típico é de 7.000 a 8.000
    palavras, sem contar referências, legendas e apêndices, e abaixo de 4.000 ou acima de 12.000 palavras
    pode haver rejeição sem revisão. PDF no formato ACM de **uma coluna**
    (`\documentclass[manuscript,screen,review]{acmart}`), anônimo para revisão duplo-cega no modelo relaxado
    do CHI, sem autores, afiliações nem agradecimentos. uso de IA generativa precisa ser declarado (política de
    autoria da ACM), e o artigo aceito precisa ser apresentado.
- **o artigo base:** Rachel B. Warren, Lisa Pickoff-White, Aditya G. Parameswaran e Niloufar Salehi (2025).
  *RequestAtlas: Supporting the Slow and Iterative Process of Requesting Public Records*. Proceedings of the
  ACM on Human-Computer Interaction 9(2), CSCW, pp. 1–35. DOI
  [10.1145/3711056](https://doi.org/10.1145/3711056) (dados conferidos no DOI em 12/12/2026). por que é do
  mesmo tipo: é um sistema com avaliação, como o Chão Público, e o problema é parente: apoiar quem pede
  informação pública, como os pedidos de LAI que o laudo gera. já está no [cmp § 3](../cmp.md) como artigo
  completo da CSCW, A1. onde difere: a avaliação dele tem pessoas usando o sistema, e a do E1 é técnica, sem
  pessoas. **(a anotar: a ordem e o tamanho das seções dele, que o guia manda seguir; o PDF da ACM DL precisa
  ser aberto no navegador.)**
- **o modelo compila:** sim, localmente, em 12/12/2026: o projeto está em [artigo/](artigo/README.md)
  (`main.tex` com `\documentclass[manuscript,screen,review,anonymous]{acmart}` e `referencias.bib`) e compila
  com o Tectonic 0.17.0 (`tectonic -X compile main.tex`). fica local porque o Overleaf não dá acesso a quem
  redige aqui. **(falta: subir para o Overleaf e pôr aqui o link só de leitura.)**

## marco 1 · introdução

**o argumento, sem IA:**

> respostas do aluno em 12/12/2026, coladas como estão. nos tópicos 1, 2 e 4 ele indicou as folhas como fonte;
> o tópico 3 é o argumento dele.

1. **o problema e quem sofre:** "que numero que falta?" (indicou que o número sai das fontes já levantadas)
2. **o que se usa hoje e onde falha:** "ue, e n ta escolhido? vc disse 3" (os 3 grupos da frase do cmp § 6)
3. **a proposta e o óbvio abandonado:** "não é apenas um app de denuncia ne, é uma ferramenta que da "poder"
   pra população civil cobrar o governo"
4. **as contribuições:** "você sabe a contribuição" (a frase do cmp § 6)

**de onde veio cada frase** (rascunho em `artigo/main.tex`, seção 1, de 12/12/2026):

| parágrafo | frase | de onde veio |
|:--|:--|:--|
| 1 | 95 mil imóveis desocupados e déficit de 70 mil domicílios no Recife | [Celestino, Outras Palavras, 17/03/2026](https://outraspalavras.net/outras-cidades/recife-quando-a-habitacao-social-vai-parar-na-bolsa/), que credita o 95 mil ao Jornal do Commercio de 08/04/2025. **(a conferir: abrir a matéria do JC, a fonte primária.)** |
| 1 | 116 mil m² construídos, 38 imóveis, 26 notificados, 5 no IPTU progressivo | [Folha PE, 15/07/2026](https://www.folhape.com.br/esportes/prefeitura-do-recife-buscar-dar-funcao-social-a-predios-ociosos-e/500771/); os mesmos números no Diario de Pernambuco do mesmo dia |
| 1 | a Constituição e o Estatuto da Cidade dão PEUC, IPTU progressivo e desapropriação | cmp § 1 (cenário). **(a conferir: citar CF art. 182, § 4º, e Lei 10.257/2001, arts. 5º a 8º, no planalto.gov.br.)** |
| 1 | a prova está espalhada em registros que nenhuma base liga, e montá-la pede conhecimento jurídico e técnico | cmp § 1 (problema do usuário) e brw § 6b. a estimativa de "semanas de advogado e engenheiro por imóvel" saiu em 12/12/2026, por decisão do aluno: era estimativa sem fonte. |
| 2 | os três grupos (feito à mão uma vez; depende do órgão; ajuda a pedir o dado sem montar a prova) | a frase do cmp § 6, e as fichas do cmp § 2 |
| 2 | 42 imóveis com dívida de IPTU, Santo Antônio, 2018 | cmp § 2, Moradia no Centro |
| 3 | o óbvio é mais um app de denúncia; o governo já sabe que o prédio está vazio | resposta do aluno (tópico 3) e brw § 2, o clichê do app de denúncia |
| 3 | dar à sociedade civil o meio de cobrar o governo | resposta do aluno (tópico 3) e cmp § 8 ("dar poder a população") |
| 3 | o que o sistema faz (bases, dossiê, laudo com fonte, pedidos de LAI) | cmp § 0 e § 1 (tecnologia) |
| 4 | o sistema, e a avaliação em 15 imóveis contra o assistente de uso geral | cmp § 6 e exp § 2.1, com a emenda de 12/12/2026 |

**pendências do marco 1:** a contribuição 2 ainda não diz o resultado, porque o E1 não rodou: ela será
reescrita no marco 6. o "open-source" precisa de um repositório anônimo na submissão.

## marco 2 · trabalhos relacionados

**procedência:** os 10 artigos vêm do cmp § 3 e do artigos_e_teste.md § 1. em 12/12/2026 trocamos dois dos três
do arXiv por artigos revisados por pares que já estavam no artigos_e_teste.md: sai Veerbeek e Diakopoulos,
entra Magesh et al.; sai Steenhuis e Westermann, entra Jo et al. fica o EpiNarrate, o único arXiv. **as três
abordagens, a diferença e a concessão foram propostas pela IA e aprovadas por mim em 12/12/2026**, sem que eu
escrevesse os tópicos antes. no texto, cada parágrafo diz num comentário de qual folha veio.

| abordagem | os artigos | a diferença | a concessão |
|:--|:--|:--|:--|
| dado público na mão de movimentos sociais | RequestAtlas; Situating Datasets; Careful Data Tinkering; From Data Activism | eles param no pedido, ou dependem de pesquisadores preparando o dado à mão para um movimento numa cidade; o Chão Público consulta as bases sozinho e monta, para qualquer imóvel, um laudo que o movimento pode protocolar | todos foram feitos com quem vive o problema, ou estudaram essas pessoas; o nosso nenhum movimento usou ainda. o From Data Activism avisa que o laudo pode pesar mais que o saber do movimento: por isso o laudo não escolhe o uso |
| modelos de linguagem entre o cidadão e o Estado | ASHABot; Jo et al.; EpiNarrate; Magesh et al. | o Chão Público separa a prova do texto, como o EpiNarrate, e mede o erro que o Magesh achou (citação que não sustenta a afirmação); e produz um documento para cobrar o governo, não uma resposta | o ASHABot foi implantado em campo e o Jo et al. ouviu usuários reais; a nossa avaliação é offline, em 15 imóveis |
| achar imóvel vazio a partir de dados | Zou e Wang; Baba et al. | eles dizem se a casa está vazia, não de quem é, se o IPTU está sendo cobrado como a lei manda, nem o que fazer com ela; o Baba depende de dado que a prefeitura não publica | eles acham a vacância na cidade inteira sem ir ao local; o Chão Público começa de um imóvel que alguém já aponta |

**a ficha de cada artigo** (artigo · o que propõe · como · resultado · limitação para nós):

| artigo | o que propõe | como | resultado | limitação para nós | de onde |
|:--|:--|:--|:--|:--|:--|
| RequestAtlas (Warren et al., PACM HCI/CSCW 2025) | apoiar o pedido de registros públicos | ferramenta que acompanha cada pedido, ajuda a conferir se a resposta veio completa e a negociar com o órgão | as primeiras tentativas com IA não funcionaram; a expertise humana continuou essencial | não monta laudo nem cruza bases; EUA | cmp § 3 |
| Situating Datasets (Tran et al., CHI 2024) | tornar dados públicos de despejo úteis para a organização de inquilinos | com a Housing Justice League, em Atlanta | o dado público só serve ao movimento quando o pesquisador entra na luta ("data accomplices") | despejo, não imóvel vazio; sem IA | cmp § 3 |
| Careful Data Tinkering (Tran et al., PACM HCI/CSCW 2022) | descrever como um movimento de moradia trabalha com dados | estudo das práticas da Housing Justice League em torno da linha de atendimento a inquilinos | bases caseiras e fragmentadas | descreve, não propõe ferramenta; sem IA | cmp § 3 |
| From Data Activism (Andrus et al., PACM HCI/CSCW 2025) | criticar o centramento no dado nos movimentos sociais | estudo com ativistas, entre eles de moradia, na Bay Area | os ativistas perdem poder para o dado mesmo quando se apropriam dele | crítica, não ferramenta; é o risco do nosso laudo | cmp § 3 e § 7 |
| ASHABot (Ramjee et al., CHI 2025) | responder às agentes comunitárias de saúde na Índia | LLM no WhatsApp, só com diretrizes oficiais, que encaminha o que não sabe à enfermeira supervisora | implantado com 20 agentes por 2 meses; trata o LLM como recurso falível e complementar | saúde, não imóvel; responde pergunta, não produz documento | cmp § 3, artigos_e_teste § 1.1 |
| Jo et al. (FAccT 2025) | entender a confiança na IA de quem pede benefício social | entrevistas com quem pede o SNAP (alimentação, EUA) sobre a ajuda de LLMs | dá nome ao problema, a carga administrativa, e discute o risco de confiar demais | benefício, não imóvel; não propõe sistema | artigos_e_teste § 1.1 |
| EpiNarrate (Datta et al., arXiv 2026) | gerar relatórios de saúde pública a partir de projeções epidemiológicas | agentes que separam o cálculo dos números da escrita do texto | pedir direto a um LLM para resumir os dados gera inconsistências e omissões | saúde pública, para gestor; arXiv | cmp § 3, artigos_e_teste § 1.2 |
| Magesh et al. (J. Empirical Legal Studies 2025) | medir a confiabilidade de ferramentas jurídicas com IA | avaliação pré-registrada de Lexis+ AI e Westlaw AI | mesmo com busca em base jurídica, erram ou citam fonte que não sustenta a afirmação em 17% a 33% das respostas | fora da computação; jurídico, não imóvel | artigos_e_teste § 1.2 |
| Zou e Wang (ISPRS J. Photogramm. Remote Sens. 2021) | achar casa abandonada sem ir ao local | redes convolucionais em imagens de rua | mapa de casas abandonadas em Detroit | não diz de quem é nem o que fazer; casa privada | cmp § 3 |
| Baba et al. (ISPRS Annals 2020) | estimar onde estão as casas vazias | XGBoost sobre cadastro municipal e consumo de água, em Wakayama (Japão) | usa dado que a prefeitura já tem | precisa de dado fechado da prefeitura; casa privada | cmp § 3 |

**a tabela comparativa:** é a matriz do cmp § 5 sem mudar nenhuma célula (◐ virou "partly"): os 6 do cmp § 4
(LAIA, Moradia no Centro, 596 Acres, RequestAtlas, Situating Datasets, EpiNarrate) e o Chão Público, nos eixos
E1 a E6. o parágrafo depois da tabela diz onde ganhamos (E1 a E4 juntos) e onde perdemos (E5 e E6). o 596
Acres entrou no .bib por causa da tabela.

**referências conferidas em 12/12/2026:** os 9 DOIs por content negotiation no doi.org (Crossref), o
EpiNarrate na API do arXiv e o link do 596 Acres abrindo a página. o texto compila sem citação pendente
(4 páginas até aqui; o related work tem cerca de 1.000 palavras).

**pendências do marco 2:** os números citados do ASHABot (20 agentes, 2 meses), do Magesh (17% a 33%) e o
achado do EpiNarrate vêm das fichas, não da minha leitura do artigo: conferir no texto de cada um antes de
submeter. o E4 "yes" do Chão Público na tabela é o que o sistema promete; o quanto ele cumpre é o resultado do E1.

## marco 3 · método

**a figura:** [preencha: o fluxograma do flx e o parágrafo que o percorre]

| componente | recebe | faz, com | produz | onde roda | custo, medido ou estimado |
|:--|:--|:--|:--|:--|:--|
| [preencha] | | | | | |
| [preencha] | | | | | |

**a técnica base:** [preencha: referência, e o que mudei nela]

**reprodução:** [preencha: modelo e versão, onde estão os parâmetros, e um comando com entrada e saída]

## marco 4 · desenho dos experimentos

| hipótese | o número que a derruba | o commit, antes de 25/11 |
|:--|:--|:--|
| [preencha] | [preencha] | [preencha] |

**a receita:** [preencha: casos → condições → gabarito → métricas]

**dados:** [preencha: origem, tamanho, a separação entre ajuste e teste, e como a incerteza é reportada]

**linhas de base e ablação:** [preencha: o jeito de hoje, o competidor mais forte, e as peças tiradas]

**ética:** [preencha: consentimento, ou por que não há pessoas; e o que foi simulado]

**emendas:** [preencha: cada mudança depois do piloto, com data e motivo]

- **12/12/2026, antes de rodar qualquer um dos 15 imóveis:** o E1 fica com quatro fases, todas na versão
  atual do sistema. **A** e **B** como no piloto; **C** = Chão Público sem a correção do revisor (a fase C2
  do piloto, `rodar C2`); **D** = o Chão Público como o app roda hoje: a regra 7b confere os números e o
  revisor só entra quando ela acusa problema (a fase D3, `rodar D3`). saem C, D e D2 do piloto, que mediam
  a versão antiga e a troca de versão. **motivo:** o artigo descreve o app de hoje, e o E1 passa a medir esse
  mesmo sistema. a hipótese pré-registrada (D2 − B) vira **D − B**, com o mesmo limiar de 3 p.p. no erro
  silencioso. no piloto, a regra 7b acusou os 6 laudos, então a D3 sairia igual à D2 nos 6: a troca deve mudar
  pouco o número, e o resultado diz se mudou. as ablações que ficam: A − B (o prompt), C − B (as ferramentas e
  o dossiê), D − C (a revisão).
- **12/12/2026, segunda emenda, também antes de rodar:** a fase A roda por script, não à mão no claude.ai: o
  mesmo agente neutro da B (system "Você é o Claude", busca e leitura na web, Opus 5.5, mesmo esforço),
  recebendo só o pedido. **motivo:** à mão, uns 3 laudos por sessão da assinatura, cerca de 5 dias para os 15.
  **consequência:** A − B mede só o prompt; a A do E1 não é a do piloto (o claude.ai tem interface e busca
  próprias), e o artigo precisa dizer isso. a hipótese D − B não depende da A.

## marco 5 · resultados e discussão

| hipótese | resultado, com n e intervalo | veredito |
|:--|:--|:--|
| [preencha] | [preencha] | [preencha: sustentada, contrariada ou inconclusiva] |

**ablação e erros:** [preencha: exemplos reais dos dados, o que passou a funcionar e o que deixou de funcionar]

**a discussão:** observamos [ ]; comparado a [ ], isso sugere [ ]; não permite concluir [ ].

**limitações:** [preencha]

## marco 6 · pronto para submissão

- **título:** [preencha]
- **resumo, em cinco movimentos:** [preencha: problema → proposta → método → resultado com número → conclusão]
- **a conclusão responde a:** [preencha]
- **referências conferidas:** [preencha]
- **formato:** [preencha: páginas, modelo do veículo, anonimização]

## auditoria cega

**o veredito da conversa nova:** [cole a tabela, sem editar]

**a minha resposta, sem IA:** [preencha: uma linha por pendência]
