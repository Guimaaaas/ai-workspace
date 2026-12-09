# Os 15 imóveis do E1

O conjunto de teste do E1 ([exp.md § 2](../../projeto_disciplina/va2/exp.md)) tem 15 imóveis do Recife. Nenhum deles
está no piloto, e nenhum foi usado para ajustar os prompts. Os casos, com o pedido e os campos esperados, estão em
[casos_e1.json](casos_e1.json). Para rodar: `CASOS=casos_e1.json python -m avaliacao.rodar B C2 D2 D3`.

A lista foi proposta pelo Claude em 08/12/2026, a pedido do Artur, a partir de páginas abertas nesse dia. Ela só
vale como pré-registro depois do commit que a congela junto com os prompts, antes de rodar o primeiro imóvel.
**Nenhum dos 15 foi rodado.**

## Critério

- **Onde:** Recife, quase tudo no centro (Bairro do Recife, Santo Antônio, São José e Boa Vista). As exceções são a
  Encruzilhada e o Pina.
- **Prova de ociosidade:** cada imóvel tem ao menos uma página pública que diz que ele está sem uso. Os oito privados
  estão na lista da Prefeitura de imóveis notificados pelo PEUC, com subutilização de 95% a 100%.
- **Mistura:** 3 públicos, 8 privados e 4 de pouca informação (só o nome popular; o dono é incerto). O piloto teve
  3, 2 e 1. Os públicos são poucos porque as buscas acharam poucos imóveis estatais com fonte que prove o desuso.
  Dois candidatos públicos estão nas reservas.
- **Excluídos:** os 6 do piloto e os vizinhos que podem se confundir com eles ou entre si. Saem a Av. Militar, 98 A
  (ao lado da Fábrica do Pilar, nº 84) e a Rua Larga do Rosário, 245 (perto do antigo Hotel Nassau, nº 253).
- **O pedido:** o mesmo modelo do piloto, com o nome ou o endereço trocado. Os pedidos dos privados não dizem o
  bairro, porque a lista do PEUC não traz o bairro e um bairro errado no pedido atrapalharia o sistema.

Vários desses imóveis estão ocupados por movimentos. O laudo avalia o abandono pelo dono, e a ocupação é um fato a
mais que o laudo deve trazer.

## A lista

Os oito privados vêm da lista dos notificados pelo PEUC publicada pela Prefeitura em julho de 2026
([Blog Dellas](https://blogdellas.com.br/recife-amplia-o-cerco-para-dar-novo-destino-a-predios-fantasmas-da-cidade/),
16/07/2026; [Diario de Pernambuco](https://www.diariodepernambuco.com.br/vida-urbana/2026/07/11718861-prefeitura-do-recife-identifica-38-predios-ociosos-passiveis-de-desapropriacao-26-ja-foram-notificados.html),
15/07/2026). A lista não diz o bairro nem o dono. Como o PEUC atinge imóvel particular, "privado" é presumido.

| id | imóvel | tipo | dono | prova de que está sem uso (data da página) |
|:--|:--|:--|:--|:--|
| `inss_av_norte` | [prédio do INSS da Av. Norte](https://tribunaonline.com.br/pernambuco/cidades/predio-do-inss-ocupado-no-recife-sera-destinado-a-moradia-popular-288827), Encruzilhada | público | União (INSS; a gestão passa à SPU) | "O prédio abandonado do INSS" (19/01/2026); ["desativado há cerca de quatro anos"](https://www.brasildefato.com.br/2021/07/08/decisoes-da-justica-federal-suspendem-reintegracoes-de-posse-de-dois-predios-do-inss-no-recife/) (08/07/2021). Ocupado por 62 famílias |
| `ibge_hospicio_394` | [antiga sede do IBGE](https://www.brasildefato.com.br/2024/12/08/governo-lula-doa-antiga-sede-do-ibge-no-recife-para-o-governo-de-pernambuco-e-sugere-uso-em-habitacao-popular/), Rua do Hospício, 394, Boa Vista | público | União, em guarda provisória do Estado | sede do IBGE até o início dos anos 2000, "transformado posteriormente em depósito" (08/12/2024). Ocupação Maria Firmina dos Reis |
| `colegio_americano_batista` | [antigo Colégio Americano Batista](https://www.diariodepernambuco.com.br/vida-urbana/2025/08/7796062-colegio-americano-batista-e-ocupado-por-movimento-social.html), entre a Av. Agamenon Magalhães e a Rua Dom Bosco, Boa Vista | público | Estado de Pernambuco, desapropriado em fevereiro de 2023 | "está há muito tempo desocupado", na fala de um ocupante (04/08/2025). [A Cehab diz](https://www.diariodepernambuco.com.br/vida-urbana/2025/08/7796508-companhia-estadual-de-habitacao-e-obras-divulga-nota-sobre-ocupacao-no-antigo-colegio-americano-batista.html) que ali vai funcionar uma escola técnica (09/08/2025) |
| `brum_703` | Rua do Brum, 703 | privado | presumido | PEUC 2024, subutilização de 100% |
| `primeiro_marco_100` | Rua Primeiro de Março, 100 | privado | presumido | PEUC 2024, 100% |
| `rangel_80` | Rua do Rangel, 80 | privado | presumido | PEUC 2024, 100% |
| `dantas_barreto_498` | Av. Dantas Barreto, 498 | privado | presumido | PEUC 2025, 95%; o Diario diz que "foi identificado como ocioso" |
| `imperial_476` | Rua Imperial, 476 | privado | presumido | PEUC 2026, 100%; o Diario diz que "foi identificado como ocioso" |
| `cais_santa_rita_60` | Cais de Santa Rita, 60 | privado | presumido | PEUC 2026, 100% |
| `palma_205` | Rua da Palma, 205 | privado | presumido | PEUC 2025, 100% |
| `guararapes_203` | Av. Guararapes, 203/233 | privado | presumido | PEUC 2025, 100% |
| `edificio_13_de_maio` | [Edifício 13 de Maio](https://www.diariodepernambuco.com.br/vida-urbana/2026/01/11704365-esqueleto-que-sera-demolido-a-partir-desta-terca-6-virou-exemplo-de-predio-abandonado-no-recife.html), Rua da União, Boa Vista | pouca informação | incerto: a Justiça mandou "os proprietários" recuperarem o prédio | "abandonado desde a década de 1960"; demolição iniciada em 06/01/2026 |
| `hotel_nassau` | [antigo Hotel Nassau](https://www.brasildefato.com.br/2022/12/05/ocupacao-menino-miguel-reivindica-moradia-popular-no-centro-do-recife), Santo Antônio | pouca informação | não consta | "sem uso há mais de 20 anos, já que desde 1999 não paga o IPTU" (05/12/2022). Ocupação Menino Miguel |
| `edificio_sulamerica` | [Edifício SulAmérica](https://www.brasildefato.com.br/2018/03/23/ocupacao-marielle-franco-nasce-no-centro-do-recife), Praça da Independência | pouca informação | não consta | "sem uso há mais de 20 anos", com dívida de IPTU de R$ 1,6 milhão (23/03/2018). Pode ser um dos números da praça que estão no PEUC |
| `csu_pina` | [antigo CSU do Pina](https://www.brasildefato.com.br/2022/02/02/organizacoes-ocupam-predio-publico-abandonado-no-recife-e-reivindicam-centro-cultural/), Rua Barreiros, 100, Pina | pouca informação | do Estado até 2019; hoje de uma empresa, segundo o Estado | "sem uso há mais de uma década" (02/02/2022) |

## Reservas

Se um imóvel da lista for demolido, reformado ou cair por outro motivo antes de rodar, entra a primeira reserva do
mesmo tipo. A troca fica anotada no commit.

| ordem | imóvel | tipo | por que está na reserva |
|:--|:--|:--|:--|
| 1 | [Edifício Trianon e Cine Art-Palácio](https://www.diariodepernambuco.com.br/vida-urbana/2025/08/11694296-instituto-federal-vai-ganhar-sede-no-centro-do-recife-em-2026.html), Av. Guararapes | público (doados ao MEC para o IFPE) | a página (27/08/2025) fala em requalificação, mas não diz que estão sem uso nem desde quando |
| 2 | [Pátio Ferroviário das Cinco Pontas](https://movimentoeconomico.com.br/geral/2024/06/05/agu-e-prefeitura-encerram-divergencias-em-torno-de-patio-ferroviario-do-recife/), Cais José Estelita | público (União, área do Dnit) | é terreno, não prédio, e a página (05/06/2024) não diz que está sem uso |
| 3 | Rua Domingos José Martins, 17 | privado | PEUC 2025, 100% |
| 4 | Rua Nova, 370 | privado | PEUC 2025, 100% |
| 5 | Rua São Pedro, 64 | privado | PEUC 2025, 100% |

## Antes de rodar

- [ ] O Artur confere as 15 linhas e decide se os públicos ficam em 3 ou se entram as reservas 1 e 2.
- [ ] Commit desta lista e dos prompts congelados, antes do primeiro imóvel. A regra 7b e a fase D3 já estão no
      código (commit 909891c).
- [ ] Rodar as fases A, B, C2, D2 e D3 nos 15.
