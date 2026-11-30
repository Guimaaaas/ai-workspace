# Avaliação do Chão Público

FActScore (Min et al., EMNLP 2023) adaptado para laudos com citação, como no ALCE (Gao et al., EMNLP 2023).
O desenho está em [../../projeto_disciplina/artigos_e_teste.md](../../projeto_disciplina/artigos_e_teste.md), § 2.
Os comandos rodam de dentro de `chao_publico/`. Os resultados ficam em `dados/avaliacao/`, fora do Git.

## Passo a passo

```bash
# tudo roda no modo assinatura (login do Claude Code); --api usa a chave do .env

# 1. fase A, manual no claude.ai: gera os textos para colar
python -m avaliacao.rodar A
#    dados/avaliacao/laudos/A/_colar_no_claude.md: só o pedido do movimento
#    conta nova, memória desligada, busca na web ligada, UMA CONVERSA NOVA POR LAUDO. Salve a resposta inteira,
#    com os links, em laudos/<fase>/<id>.md e o tempo em laudos/<fase>/<id>.json:
#    {"tempo_s": 95, "modelo": "o que o claude.ai mostrar"}

# 2. fases B, C e D, automáticas: rode na mesma semana da fase A (as bases mudam)
python -m avaliacao.rodar B C D            # --casos id1,id2 · --modelo

# 2b. versão 2 do sistema (C2 sem correção; D2 = correção sobre o laudo da C2, mesmo dossiê)
python -m avaliacao.rodar C2 D2

# 3. afirmações atômicas + violações de regra
python -m avaliacao.extrair

# 4. rótulos (o passo mais caro da avaliação; pode ser interrompido e retomado)
python -m avaliacao.verificar
#    mudou o verificador? rode com --refazer em TODAS as fases: só vale comparar fases rotuladas pelo mesmo verificador

# 5. métricas
python -m avaliacao.metricas               # -> dados/avaliacao/metricas/resumo.md

# 6. calibração (cuidado 2.4.1)
python -m avaliacao.calibrar amostrar      # -> dados/avaliacao/calibracao/amostra.csv
#    preencha rotulo_humano (sustentada | nao_sustentada | contradita) abrindo as fontes você mesmo
python -m avaliacao.calibrar medir         # -> calibracao/relatorio.md
```

## O que cada arquivo faz

| arquivo | o que faz |
|:--|:--|
| `casos.json` | os imóveis, o pedido de cada um (igual nas 4 fases) e os campos que um bom laudo deveria preencher (cobertura) |
| `prompt_fase_b.md` | o nosso prompt para um Claude só no claude.ai: as instruções do pesquisador adaptadas para a web, mais a estrutura e as regras do redator. Sem ferramentas próprias, sem dossiê, sem revisor |
| `comum.py` | pastas, a lista de campos, o modelo do verificador, o modo assinatura |
| `rodar.py` | A: gera os textos para colar no claude.ai. B: um Claude só com busca na web e o nosso prompt. C e C2: `executar_consulta(corrigir=False)`. D: o fluxo completo. D2: `corrigir_laudo` sobre o laudo, o dossiê e a revisão da C2 |
| `extrair.py` | laudo → afirmações atômicas com a fonte citada e o campo, mais as violações (pessoa física, acusação, recomendação de uso) |
| `verificar.py` | abre de novo cada fonte citada (`ler_pagina`, `web_fetch` ou a mesma consulta às bases de `fontes.py`) e rotula. Se a fonte não sustenta ou falta, procura uma sozinho |
| `metricas.py` | FActScore, precisão da citação, contradição, cobertura, violações, custo e tempo, por laudo e por fase, e as comparações pareadas B−A, C−B, D−C, D−A, C2−C, C2−B, D2−C2, D2−B |
| `calibrar.py` | amostra cega e estratificada para anotação humana; concordância, kappa e erro do FActScore |

## Escolhas que valem para o texto do trabalho

- **Duas perguntas por afirmação.** `citacao` diz se a fonte citada sustenta o fato (precisão da citação,
  como no ALCE). `rotulo` diz se o fato é verdadeiro, com qualquer fonte que o verificador ache (FActScore).
  Um laudo sem citação pode ter FActScore alto e precisão de citação vazia, e o resumo mostra as duas.
- **O trecho do dossiê não é prova.** O verificador recebe o trecho só como pista e precisa ver o texto numa
  ferramenta. Sem isso, as fases C e D sairiam favorecidas, porque o próprio sistema escreveu o trecho.
- **Verificação cega.** As afirmações chegam sem o laudo e sem a fase.
- **Estrito.** Uma afirmação só parcialmente sustentada conta como não sustentada, como no FActScore.
- **Modelo do verificador.** O padrão é o Claude Sonnet 5.5 (`comum.MODELO_VERIFICADOR`), diferente do
  Opus 5.5 que gera os laudos. O § 2.4 pede, de preferência, outro provedor. Se usarmos o Sonnet, a
  calibração humana é o que sustenta a nota, e isso precisa estar escrito no trabalho.
- **Fase C** ainda roda o revisor uma vez, sem correção, porque é o modo do app. O custo dela inclui essa revisão.
- **O pedido** é o de um movimento de verdade ("Monta pra mim um laudo… A gente queria que fosse usado para
  moradia popular. Coloca as fontes."), igual nas 4 fases. O "coloca as fontes" evita que a fase A perca em
  citação só porque ninguém pediu fonte. O desejo de moradia testa a regra de não recomendar uso.
- **A fase B roda automática**, com o mesmo modelo e a mesma busca na web da C: assim C−B mede só o que as ferramentas, o dossiê e o
  redator acrescentam. Em troca, B−A mistura o nosso prompt com a troca do claude.ai pelo ambiente automático.
- **Modo assinatura:** o custo que aparece é o equivalente na API, não o que foi cobrado.
- **Versão 2 (C2, D2).** Mudanças feitas a partir dos erros da primeira rodada: o pesquisador prova o vínculo
  lote-imóvel (ou o declara inferido), lê e registra o texto das leis, só usa data que aparece na página; o
  redator atribui os dados ao lote quando o vínculo é inferido, só descreve norma com evidência e marca as
  próprias contas; os links das APIs saem codificados; o revisor foca no que derruba o laudo e corrige em vez
  de cortar. A D2 parte do laudo e da revisão da C2, então D2−C2 mede só a correção (na primeira rodada, a D
  refazia a pesquisa e D−C misturava o revisor com a sorte da pesquisa). Custo e tempo da D2 incluem os da C2.
- **Verificador v2.** Lê o texto das leis em outros sites quando o Planalto bloqueia, refaz as consultas da
  API do Recife em vez de abrir o link, confere só o dado do lote quando a afirmação já diz que o vínculo é
  inferido, e não aceita "a fonte sustenta" com rótulo diferente de "sustentada".
