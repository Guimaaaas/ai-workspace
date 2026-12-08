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

**fatos conferidos em 06/12/2026, para a justificativa (a escolha e o porquê são seus):**
- licenças conferidas na API do GitHub: claude-agent-sdk-python MIT, openai-agents-python MIT, langgraph MIT, smolagents Apache-2.0, streamlit Apache-2.0, fpdf2 LGPL-3.0, Nominatim GPL-3.0.
- o OpenAI Agents SDK usa a API da OpenAI, cobrada por uso, e não por uma assinatura do ChatGPT.
- LangGraph e smolagents também aceitam modelos Claude. Então "já tenho o Claude" não basta para descartá-los.
- o serviço público do Nominatim tem uma política de uso: no máximo 1 requisição por segundo, sem geocodificação em lote, com identificação do aplicativo. A GPL-3.0 é a licença do código, não a regra do serviço.

### tabela de peças (a preencher com a sua escolha)

| peça | central ou apoio | o que faz na ideia | link oficial | licença | por que esta, e não [as alternativas] |
|:--|:--|:--|:--|:--|:--|
| agente com *tools* | central | pesquisa as bases do imóvel e redige o laudo | Claude Agent SDK: [github.com/anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python) | MIT | Eu já possuo assinatura do Claude, enquanto usar o GPT me custaria mais uma assinatura |
| interface web | apoio | onde a pessoa descreve o imóvel e lê o laudo | [github.com/streamlit/streamlit](https://github.com/streamlit/streamlit) | Apache-2.0 | Já é uma biblioteca que usei em outra atividade, acredito que tenha uma interface bem amistosa, além de fazer o site em python, diferente do Flask que teria que fazer um HTML pra página |
| PDF do laudo | apoio | gera o laudo para baixar e protocolar | [github.com/py-pdf/fpdf2](https://github.com/py-pdf/fpdf2) | LGPL-3.0 | É Python puro, não precisa baixar nada, enquanto o WeasyPrint precisa baixar programa externo |
| geocodificação | apoio | endereço → coordenada, para cruzar com SPU e IPTU | serviço público do Nominatim/OpenStreetMap; código: [github.com/osm-search/Nominatim](https://github.com/osm-search/Nominatim) | GPL-3.0 (o código); os dados do OSM são ODbL | É gratuito e não precisa de chave, diferente do Google |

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

- **o commit:** [fceaae8](https://github.com/Guimaaaas/ai-workspace/commit/fceaae8). Ele só mexe em `mcp_calculator.py` e `saida_alterada.txt`. Diff em relação ao oficial: [a655564...fceaae8](https://github.com/Guimaaaas/ai-workspace/compare/a655564...fceaae8) (`git diff a655564 fceaae8 -- projeto_disciplina/tec/mcp_calculator.py`: 51 linhas entram, 9 saem). As *tools*, as opções do agente e o laço ficam iguais ao oficial.
  - **a tentativa anterior, [4fe7fb6](https://github.com/Guimaaaas/ai-workspace/commit/4fe7fb6), fica no histórico e não vale:** ela só trocava o texto de dois `print` (`Claude:` → `Laudo:`, `Using tool:` → `Conta feita pela ferramenta:`). A auditoria do § 6 reprovou isso.
- **a entrada:**
  - **antes:** 6 contas soltas ("Calculate 15 + 27").
  - **agora:** um imóvel real do piloto, a Fábrica do Pilar (Av. Militar, 84, Recife), com o valor venal e o IPTU de 2026 tirados dos dados abertos da Prefeitura do Recife (consulta de 25/11/2026). São 3 perguntas: a alíquota efetiva, o *máximo* que o IPTU progressivo poderia cobrar no 5º ano, e 3 linhas de laudo com a fonte de cada número. A pergunta 2 não traz mais a premissa falsa "a alíquota dobra a cada ano". Agora ela diz o que o art. 7º diz: a alíquota "não excede o dobro" da anterior, com máximo de 15%.
- **a saída:**
  - **antes:** `Claude:` / `Using tool:`. O texto do modelo e o nome de qualquer *tool*, tudo misturado.
  - **agora:** o código separa três coisas que o oficial mistura:
    - **`Conta pedida à calculadora:`** para as *tools* da calculadora.
    - **`Tool fora do escopo (não é conta):`** para as *tools* do sistema (`ToolSearch`, `Grep`…).
    - **`Texto do modelo (não conferido):`** para o que o modelo escreve.

    Ao fim de cada pergunta, o próprio código imprime uma **ficha do laudo**, com o imóvel, a fonte, as contas que a calculadora de fato fez (com o resultado dela) e as *tools* fora do escopo. É o princípio do Chão Público: o número do laudo vem de conta feita por código, com fonte, e não do texto do modelo.
- **o comando e a saída** (inteira em [`saida_alterada.txt`](../tec/saida_alterada.txt); 32 s, US$ 0,42 somando as 3 perguntas):

```text
$ python projeto_disciplina/tec/mcp_calculator.py
Pergunta sobre o imóvel: Fábrica do Pilar, Av. Militar, 84, ... Qual a alíquota efetiva do IPTU? Use a calculadora.
Tool fora do escopo (não é conta): ToolSearch
Conta pedida à calculadora: mcp__calc__divide
  Input: {'a': 110462.44, 'b': 5523121.95}
Texto do modelo (não conferido): A alíquota efetiva do IPTU 2026 da Fábrica do Pilar é de **2,00%**. [...]

--- ficha do laudo (montada pelo código) ---
Imóvel: Fábrica do Pilar, Av. Militar, 84, Bairro do Recife, Recife (PE)
Fonte dos dados: dados abertos do IPTU 2026, Prefeitura do Recife, consulta de 25/11/2026
Contas conferidas pela calculadora:
  - 110462.44 ÷ 5523121.95 = 0.02000000018105702
Tools fora do escopo tentadas: ToolSearch

Pergunta sobre o imóvel: ... qual o máximo que poderia ser cobrado no 5º ano ...? Use a calculadora.
Conta pedida à calculadora: mcp__calc__divide
Conta pedida à calculadora: mcp__calc__multiply
  Input: {'a': 5523121.95, 'b': 0.15}
Texto do modelo (não conferido): O máximo que poderia ser cobrado no 5º ano é **R$ 828.468,29** [...]
| 1º | 4% |
| 2º | 8% |
| 3º | 16%, limitada a **15%** |
[...]
--- ficha do laudo (montada pelo código) ---
Contas conferidas pela calculadora:
  - 110462.44 ÷ 5523121.95 = 0.02000000018105702
  - 5523121.95 × 0.15 = 828468.2925

Pergunta sobre o imóvel: ... Escreva 3 linhas de laudo ...
Texto do modelo (não conferido): [...] 3. O imposto corresponde a **2,00% do valor venal** [...] É uma conta nossa feita com os dois valores acima.

--- ficha do laudo (montada pelo código) ---
Fonte dos dados: dados abertos do IPTU 2026, Prefeitura do Recife, consulta de 25/11/2026
Contas conferidas pela calculadora: nenhuma (os números do texto acima não foram conferidos)
```

- **onde a saída erra:**
  1. **O laudo diz "conta nossa" sem ter feito a conta.** Na pergunta 3, o texto do modelo afirma que os 2,00% são "uma conta nossa", mas a ficha mostra que a calculadora não foi chamada nenhuma vez. O número está certo (veio da pergunta 1, em outra sessão), mas nesta resposta ele saiu "de cabeça". Sem a ficha, isso passaria despercebido. É o "erro silencioso" que o exp mede.
  2. **Só parte da tabela foi conferida.** Na pergunta 2, a calculadora fez só a alíquota atual e o valor do 5º ano. As alíquotas de 4%, 8% e 16% da tabela não passaram por nenhuma *tool*.
  3. **A fonte não é conferível.** A ficha imprime a fonte, mas ela é só um texto: não tem link do conjunto de dados nem número de inscrição do imóvel. O próprio modelo avisa: "Não consultei a base. Usei os números como você me passou."
  4. **O agente ainda usa *tools* fora do escopo.** O `ToolSearch` aparece nas perguntas 1 e 2, porque o exemplo oficial só pré-aprova as *tools* da calculadora e não restringe as do sistema. Agora isso aparece com rótulo próprio, em vez de se passar por conta. Mas a restrição de verdade (listar as *tools* de cada agente) fica para o Chão Público, fora da alteração mínima.

## 4 · o vídeo

- **link:** https://youtu.be/YQpLQjzIfNg
- **duração:** [1:07]
- **o que aparece:** o `git log --oneline -2` com os dois commits (`a655564` e `4fe7fb6`), o comando `python projeto_disciplina/tec/mcp_calculator.py` e a saída das 3 perguntas sobre a Fábrica do Pilar aparecendo.

## 5 · o que deu certo e o que errou, sem IA

CERTO: Calculou corretamente os valores e corrigiu um ponto da pergunta "a Lei não manda dobrar, só impõe o dobro como limite"
ERRADO: O laudo saiu sem link e sem data, e a IA tentou mexer na pasta do projeto
tempo/máquina: 32 s e US$ 0,42, sem GPU
o que isso muda na ideia: Ele provou alguns pontos que tinham sido implementados no Chão Público, a IA saiu do escopo e tentou vasculhar os dados do projeto, gerou um laudo sem link e sem data, e fez o calculo "de cabeça", sem usar a ferramenta da calculadora. No chão público esses problemas já foram tratados, conta é feita por código, todo dado tem que ter fonte e link e ele é focado na demanda.

## 6 · auditoria cega

> veredito do auditor (Claude Opus 5.5, conversa nova, 06/12/2026), colado sem edição de conteúdo.
> o auditor conferiu: os diffs de `a655564` e `4fe7fb6`, `saida_oficial.txt` e `saida_alterada.txt`, a API do GitHub para os 7 repositórios, o `mcp_calculator.py` da `main` oficial e a lista de commits dele, as páginas dos dois commits no GitHub, o vídeo (pelo oEmbed) e a página `tec-raso`. o guia `artefatos/3-tecnologia-base` retornou 404.

**Veredito: nenhum dos três itens passa.**

**Antes da tabela:** tudo o que a folha diz em § 1 (justificativas), § 4 e § 5 só existia na cópia local, sem commit. No `HEAD` publicado (`f545dde`), a folha ainda dizia `[preencha, sem IA]`, `[passo 4: a fazer]` e `[passo 6: conversa nova]`.

| item | passa ou não passa | trecho que prova | o que encontrei |
|:--|:--|:--|:--|
| **1. técnica com link, licença e justificativa** | **não passa** | "Eu já possuo assinatura do Claude, enquanto usar o GPT me custaria mais uma assinatura" | **Links e licenças:** os 4 links existem e as licenças conferem (MIT, Apache-2.0, LGPL-3.0, GPL-3.0); as 3 alternativas também (MIT, MIT, Apache-2.0).<br><br>**Justificativa da técnica central:** nomeia só a OpenAI. LangGraph e smolagents estão na tabela da própria folha e não são descartados. O motivo dado (já pagar o Claude) não descarta o LangGraph, que a folha mesma diz aceitar vários provedores.<br><br>**Premissa duvidosa:** o OpenAI Agents SDK cobra por uso de API, não por "assinatura".<br><br>**Motivo melhor ignorado:** "`import anthropic` falha aqui"; "`import claude_agent_sdk` funciona" está na folha e não foi usado.<br><br>**Nominatim:** "gratuito e não precisa de chave" ignora a política de uso do serviço público (limite de requisições, não é para uso em lote). GPL-3.0 é a licença do código, não a regra do serviço.<br><br>**Justificativas sem commit.** |
| **2. vídeo rodando a partir do código-fonte** | **não passa (não verificado)** | "o `git log --oneline -2` com os dois commits (`a655564` e `4fe7fb6`), o comando […] e a saída" | **O vídeo existe:** oEmbed respondeu 200, título "tec - Artur", canal Guimaaaas. O auditor não conseguiu assistir, então não confirmou duração nem conteúdo.<br><br>**Contradição verificável:** `f545dde` (20:38) é posterior a `4fe7fb6` (20:24). Se o vídeo foi gravado depois de `f545dde`, `git log --oneline -2` mostra `f545dde` e `4fe7fb6`, e não `a655564`.<br><br>**Onde roda:** "Windows 11, sem GPU" e o caminho `projeto_disciplina/tec/` indicam máquina própria, mas isso é afirmação da folha, não prova.<br><br>"duração: [1:07]" ainda entre colchetes de placeholder. § 4 sem commit. |
| **3. alteração mínima, onde erra e auditoria cega** | **não passa** | **saída:** "`Claude:` / `Using tool:`" → "`Laudo:` / `Conta feita pela ferramenta:`"<br>**§ 6:** "[passo 6: conversa nova]" | **O diff de `4fe7fb6`:** só `mcp_calculator.py` e `saida_alterada.txt`; tools, `options` e laço iguais ao original; exemplo reconhecível. ✔<br><br>**Entrada:** dado do problema (Fábrica do Pilar, valor venal e IPTU), não o dado do exemplo. ✔ Ressalvas: "consulta de 25/11/2026" sem link, conjunto de dados ou inscrição, então os números não são conferíveis; a pergunta 2 embute premissa falsa ("a alíquota dobra a cada ano").<br><br>**Saída:** ✘ o diff troca só duas f-strings de `print` — exatamente o que não passa ("só troca um texto impresso"). A própria folha admite: "A troca de rótulo foi rasa". O que parece laudo é texto livre do modelo.<br><br>**"Onde a saída erra":** existe e é honesto. ✔<br><br>**§ 5 contradiz a saída:** diz "fez o calculo 'de cabeça', sem usar a ferramenta da calculadora", mas na saída alterada ele usou a calculadora 6 vezes; o cálculo "de cabeça" foi na execução oficial.<br><br>**Auditoria cega (§ 6):** ✘ estava vazia. |

**Armadilhas da `tec-raso` em que a folha cai:**

1. **Nota 4 (§ 3, a saída), em cheio:** `print("Laudo: ...")` e `print("Conta feita pela ferramenta: ...")` são o mesmo caso do `print("Pedido recebido: " + texto)`.
2. **Nota 6 (§ 6, auditoria cega):** não havia auditoria, nem resposta item por item.
3. **Nota 1 (§ 1), parcialmente:** "custaria mais uma assinatura" compara com uma só das três alternativas, num critério de bolso, não da ideia. Links e licenças estão certos.
4. **Nota 5 (§ 5), num ponto:** a folha viu o erro, mas fecha com "No chão público esses problemas já foram tratados", declarando o problema resolvido sem mostrar onde.

Não cai na nota 2 (Space): há código e dois commits. Não cai na nota 3 (entrada de exemplo): a entrada é dado do problema.

### a minha resposta, sem IA, item por item

1. Fiquei bastante confuso com esses pontos do commit, mas acho que agora ta resolvido.
2. Ele rejeitou o video porque não conseguiu assistir, não por estar inválido.
