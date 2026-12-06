# tec · Artur Guimarães

> artefato "tecnologia base demonstrável" (IA for Good). guia: lucassf.pages.dev/ai4good/artefatos/3-tecnologia-base

## 0 · a minha ideia completa

**Chão Público** · Movimentos de moradia e Defesa Civil mapeiam prédios estatais vazios.
Agentes de IA auditam cada prédio e geram um laudo de quanto o abandono custa ao órgão
e uma ficha dizendo se ele serve de abrigo em enchentes.
O vazio vira estoque: argumento de economia para virar moradia e abrigo pronto na emergência.

**técnica do § 6b do brw:** sistemas multiagente com *tools* (agentes que consultam bases e redigem documentos).

## 1 · as peças

> opções levantadas com a IA em 06/12/2026; licença lida na API do GitHub (`/repos/<dono>/<repo>`) no mesmo dia. **abra cada link e confira antes de escolher.**

### opções para a técnica central (agente com *tools*)

| opção | link | licença | exemplo oficial curto? | máquina |
|:--|:--|:--|:--|:--|
| Claude Agent SDK (Python) | [github.com/anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python) | MIT | sim: pasta `examples/`, com `quick_start.py` e `mcp_calculator.py` (*tools* próprias do agente) | sem GPU; o modelo roda na nuvem da Anthropic (chave de API ou assinatura) |
| OpenAI Agents SDK | [github.com/openai/openai-agents-python](https://github.com/openai/openai-agents-python) | MIT | sim: pasta `examples/` | sem GPU; modelo na nuvem (chave OpenAI) |
| LangGraph | [github.com/langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | MIT | sim (README e docs) | sem GPU; aceita vários provedores de modelo |
| smolagents (Hugging Face) | [github.com/huggingface/smolagents](https://github.com/huggingface/smolagents) | Apache-2.0 | sim: pasta `examples/` | roda com modelo local (pede GPU/memória) ou via API |

**fato desta máquina, medido em 06/12/2026:** o `import anthropic` (SDK da API) falha aqui porque o Controle de Aplicativo do Windows bloqueia a DLL do `jiter`. O `import claude_agent_sdk` (versão 0.2.181) funciona. As outras três não foram instaladas nem testadas aqui.

### tabela de peças (a preencher com a sua escolha)

| peça | central ou apoio | o que faz na ideia | link oficial | licença | por que esta, e não [as alternativas] |
|:--|:--|:--|:--|:--|:--|
| agente com *tools* | central | pesquisa as bases do imóvel e redige o laudo | [preencha] | [preencha] | [preencha, sem IA] |
| interface web | apoio | onde a pessoa descreve o imóvel e lê o laudo | [github.com/streamlit/streamlit](https://github.com/streamlit/streamlit) | Apache-2.0 | [preencha, sem IA] |
| PDF do laudo | apoio | gera o laudo para baixar e protocolar | [github.com/py-pdf/fpdf2](https://github.com/py-pdf/fpdf2) | LGPL-3.0 | [preencha, sem IA] |
| geocodificação | apoio | endereço → coordenada, para cruzar com SPU e IPTU | serviço público do Nominatim/OpenStreetMap; código: [github.com/osm-search/Nominatim](https://github.com/osm-search/Nominatim) | GPL-3.0 (o código); os dados do OSM são ODbL | [preencha, sem IA] |

## 2 · o exemplo oficial, rodando

- **de onde veio o código:** `examples/mcp_calculator.py` do [claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python/blob/main/examples/mcp_calculator.py), último commit desse arquivo: `b3656b1` (28/09/2025). Copiado para [`projeto_disciplina/tec/`](../tec/). É o exemplo oficial em que o agente ganha *tools* criadas no próprio código (uma calculadora: somar, dividir, raiz, potência).
- **o que eu mudei nele:** nada. Roda com a assinatura do Claude (sem chave de API), `claude-agent-sdk` 0.2.181, Python 3.10, Windows 11, sem GPU.
- **o commit:** [a655564](https://github.com/Guimaaaas/ai-workspace/commit/a655564) (só o exemplo e a saída)
- **o comando e a saída** (inteira em [`saida_oficial.txt`](../tec/saida_oficial.txt); 27 s, US$ 0,53 somando as 6 perguntas):

```text
$ python projeto_disciplina/tec/mcp_calculator.py
==================================================
Prompt: Calculate 15 + 27
==================================================
Claude: 15 + 27 = **42**
Result ended
Cost: $0.067316

==================================================
Prompt: Calculate (12 + 8) * 3 - 10
==================================================
Claude: (12 + 8) × 3 − 10 = **50**

Parentheses first: 12 + 8 = 20. Then 20 × 3 = 60, and 60 − 10 = 50.
Result ended
Cost: $0.068447
```

**o que se viu:** em nenhuma das 6 perguntas o modelo chamou a calculadora (não aparece nenhuma linha `Using tool`). Respondeu de cabeça, e acertou. Ter a *tool* disponível não garante que ela seja usada.

## 3 · a alteração mínima

- **o commit:** [4fe7fb6](https://github.com/Guimaaaas/ai-workspace/commit/4fe7fb6) (16 linhas entram, 9 saem; as *tools*, as opções do agente e o laço ficam iguais ao oficial)
- **a entrada:**
  - **antes:** 6 contas soltas ("Calculate 15 + 27").
  - **agora:** um imóvel real do piloto, a Fábrica do Pilar (Av. Militar, 84, Recife), com o valor venal e o IPTU de 2026 tirados dos dados abertos da Prefeitura do Recife (consulta de 25/11/2026). São 3 perguntas: a alíquota efetiva, quanto o IPTU progressivo cobraria no 5º ano, e 3 linhas de laudo com a fonte de cada número.
- **a saída:**
  - **antes:** `Claude:` / `Using tool:`.
  - **agora:** `Laudo:` / `Conta feita pela ferramenta:`, para a resposta ler como trecho de laudo e mostrar qual conta a ferramenta fez.
- **o comando e a saída** (inteira em [`saida_alterada.txt`](../tec/saida_alterada.txt); 44 s, US$ 0,36 somando as 3 perguntas):

```text
$ python projeto_disciplina/tec/mcp_calculator.py
Pergunta sobre o imóvel: Fábrica do Pilar, Av. Militar, 84, ... Qual a alíquota efetiva do IPTU? Use a calculadora.
Conta feita pela ferramenta: mcp__calc__divide
  Input: {'a': 110462.44, 'b': 5523121.95}
Laudo: Pela calculadora, a **alíquota efetiva é 2,00%**.

Pergunta sobre o imóvel: ... quanto seria cobrado no 5º ano ...?
Conta feita pela ferramenta: mcp__calc__multiply
  Input: {'a': 5523121.95, 'b': 0.15}
Laudo: No 5º ano, o IPTU seria de **R$ 828.468,29**, cerca de 7,5 vezes o valor cobrado em 2026.
| 3º | 16%, limitada a **15%** | R$ 828.468,29 |
**O que a lei diz de fato:** o art. 7º, §1º, não manda dobrar a alíquota. [...] "não excederá a duas vezes" a do ano anterior [...]

Pergunta sobre o imóvel: ... Escreva 3 linhas de laudo ...
Conta feita pela ferramenta: Grep
  Input: {'pattern': '5523121|110462|Pilar', 'path': 'C:\\Users\\artur\\Documents\\GitHub\\ai-workspace\\projeto_disciplina', ...}
Tool Result: Claude requested permissions to read from C:\Users\artur\...
Laudo: 1. **Valor venal: R$ 5.523.121,95.** É o valor do imóvel calculado pela própria Prefeitura do Recife [...]
Não consegui confirmar os números: não tive permissão para ler a pasta do projeto e não consultei a base da Prefeitura.
```

- **onde a saída erra:**
  1. **A minha saída mente num rótulo.** "Conta feita pela ferramenta" aparece também para `ToolSearch` e `Grep`, que não fazem conta. A troca de rótulo foi rasa: precisava separar *tools* da calculadora de *tools* do sistema.
  2. **O agente saiu do escopo.** Na pergunta 3, sem calculadora a usar, ele tentou fazer `Grep` na pasta do projeto. O exemplo oficial não restringe as *tools* padrão do Claude Code, só pré-aprova as da calculadora, e a leitura foi barrada pela permissão. No Chão Público, as *tools* de cada agente precisam ser listadas uma a uma.
  3. **O laudo não tem fonte conferível.** As 3 linhas dizem "Portal de Dados Abertos" sem link, data ou inscrição do imóvel. O próprio agente avisa que não confirmou os números. É o "erro silencioso" que o exp mede, só que aqui ele foi declarado.
  4. **O que acertou e eu não esperava:** a alíquota (2,00%) e o teto de 15% estão certos, e ele corrigiu a premissa da minha pergunta: o art. 7º põe um *limite* ("não excederá a duas vezes"), não manda dobrar. Isso não foi conferido por nenhuma *tool*; veio do modelo.

## 4 · o vídeo

[passo 4: a fazer]

## 5 · o que deu certo e o que errou, sem IA

[preencha, sem IA]

## 6 · auditoria cega

[passo 6: conversa nova]
