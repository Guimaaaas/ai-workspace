# Arquitetura do Chão Público

Do gesto de quem usa até o que essa pessoa recebe. Folha que explica cada passo:
[projeto_disciplina/va2/flx.md](../projeto_disciplina/va2/flx.md).

Legenda: pessoa `([ ])` · IA `{{ }}` · regra `[ ]` · dado guardado `[( )]`.

```mermaid
flowchart TD
    P1(["1 · a liderança descreve o imóvel no chat<br/>(endereço, nome do prédio, dono)"])
    I2{{"2 · pesquisador identifica o imóvel<br/>e decide o que consultar"}}
    R3["3 · geocodificar o endereço<br/>(OpenStreetMap)"]
    R4["4 · consultar as bases fixas<br/>IPTU do Recife · SGB · SPU · CNPJ · Transparência"]
    I5{{"5 · ler páginas, PDFs e leis<br/>e achar o trecho que prova o fato"}}
    R6["6 · registrar cada fato no dossiê<br/>(URL + trecho)"]
    D6[("dossiê da consulta")]
    I7{{"7 · redator escreve o laudo<br/>só com o dossiê"}}
    R7b["7b · conferir se cada número do laudo<br/>está no trecho da evidência citada<br/>(conferencia.py)"]
    I8{{"8 · só se a 7b acusar: revisor confere<br/>cada afirmação na fonte e dá o veredito"}}
    R9["9 · veredito REVISAR? até 2 correções;<br/>se sobrar erro, versão conservadora"]
    I10{{"10 · redator corrige<br/>ou retira o que não confirmou"}}
    R11["11 · salvar no histórico e gerar o PDF"]
    D11[("laudos salvos<br/>dados/laudos/*.json")]
    P12(["12 · a liderança lê o laudo,<br/>baixa o PDF e o dossiê"])
    P13(["13 · opcional: envia documentos<br/>(matrícula, ofício, foto)"])
    I14{{"14 · leitor extrai os fatos<br/>dos documentos"}}
    I15{{"15 · opcional: redige os pedidos de LAI<br/>para o que faltou"}}
    P16(["16 · a liderança protocola<br/>ou leva ao órgão"])

    P1 --> I2
    I2 --> R3 --> R4
    I2 --> I5
    R4 --> R6
    I5 --> R6
    R6 --> D6
    D6 --> I7 --> R7b
    R7b -- "tudo bate" --> R11
    R7b -- "acusou problema" --> I8 --> R9
    R9 -- "APROVADO" --> R11
    R9 -- "REVISAR" --> I10 --> I8
    R11 --> D11
    R11 --> P12
    P12 --> P13 --> I14 --> D6
    P12 --> I15 --> P12
    P12 --> P16
```
