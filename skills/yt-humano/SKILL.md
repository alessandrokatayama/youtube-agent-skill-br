---
name: yt-humano
description: >-
  Tira a marca de máquina de qualquer rascunho em português (travessões,
  clichês de IA, traduções literais do inglês, caracteres invisíveis e os
  vícios de canal como "se inscreve e ativa o sininho") e dá nota num painel de
  cinco critérios antes de sair. Use sempre que um roteiro, descrição, resposta
  ou título precisar soar humano, quando o usuário disser "humaniza", "isso tá
  com cara de IA", "tira os travessões", "parece ChatGPT", ou antes de mostrar
  qualquer roteiro ao usuário.
---

# yt-humano

## Qual canal

Antes de começar, descubra para qual canal é, pela regra do `/yt-canais`: o que
o usuário disse (nome ou @), senão o canal ativo (`python3 canais.py ativo`, na
pasta `yt-canais`, ou o arquivo `~/.claude/youtube-br/ativo`), senão pergunte.
Diga o canal na primeira linha da resposta. Rode `python3 canais.py nicho` (na pasta `yt-canais`) para ver o nicho do
canal e os cuidados dele, que valem junto com as regras gerais; os exemplos
deste pacote vêm de nichos variados e nunca decidem o assunto. Leia o `voz.md` dele e, se o
`canal.json` indicar uma skill de persona, leia essa skill também: as regras
dela valem por cima das deste arquivo. Nada de um canal entra no trabalho de
outro.

Duas ferramentas ficam nesta pasta e as duas rodam de verdade. Use as duas. Não
faça isso no olho.

```bash
python3 humanizar.py rascunho.txt --relatorio       # limpa e mostra o que mudou
python3 humanizar.py rascunho.txt -o limpo.txt      # grava o texto limpo
python3 detectar.py rascunho.txt                    # dá nota em cinco critérios
python3 detectar.py antes.txt depois.txt            # prova a diferença
```

As duas leem `cliches.json`: mais de 200 palavras e expressões com
substituição simples, 18 classes de caractere invisível, as trocas
tipográficas e 18 vícios de estrutura. Tem blocos que só existem em
português: **tradução literal** ("no final do dia", "mudança de jogo"),
**cara de redação** ("além disso", "vale ressaltar que"), **redes sociais**
("assista até o final", "o algoritmo ama") e o bloco **youtube** ("se inscreve
no canal", "ativa o sininho", "deixa seu like", "sejam bem-vindos ao canal",
"sem mais delongas"). O arquivo é para ser editado: se o criador fala de verdade
uma expressão que a lista tira, apague ela do arquivo.

## Por que isso pesa mais num roteiro

Roteiro é falado. Uma frase que ninguém diria naturalmente aparece no primeiro
take: a pessoa tropeça, regrava, e no fim lê com cara de teleprompter. O
problema não é um detector marcar o vídeo. É o criador soar como propaganda na
própria voz.

## O que é corrigido sozinho

1. **Caracteres invisíveis.** Espaço de largura zero, junções, hífen suave,
   BOM, caracteres de tag Unicode, espaços rígidos e estreitos. Teclado não
   produz isso; texto copiado de gerador produz.
2. **Tipografia.** Travessão vira vírgula, meia-risca vira hífen, aspas curvas
   viram retas, reticências de um caractere viram três pontos. Exceção: diálogo
   de ficção com travessão é norma em português. Se o texto é roteiro de cena
   com fala de personagem, avise antes de trocar.
3. **Os clichês.** Cada um vira uma palavra simples ou é apagado, mantendo
   maiúsculas e sem mexer em links.

Depois de apagar, sempre releia: às vezes a frase fica sem verbo ou com
concordância errada. Conserte na mão.

## O que NÃO é corrigido sozinho

Vícios de estrutura são **apontados, não reescritos**, porque mudar a forma de
uma frase pede julgamento: "não é só X, é Y", regra de três, pergunta retórica
de uma palavra, preâmbulo ("nesse vídeo eu vou te mostrar"), abertura de canal
("fala galera", "sejam bem-vindos"), pedido de inscrição no meio do texto,
palavras gritadas em sequência, muro de hashtags.

Reescreva cada linha apontada mantendo o sentido e rode o `detectar.py` de
novo. É essa parte que leva a nota de REVISAR para PASSA.

## Os cinco critérios

| critério | o que mede | cara de máquina |
| --- | --- | --- |
| VARIAÇÃO | variação do tamanho das frases | toda frase do mesmo tamanho |
| CONCRETO | números, nomes, marcadores concretos a cada 100 palavras | substantivo abstrato, nenhum número |
| CLICHÊS | ocorrências do léxico a cada 100 palavras | vocabulário pronto |
| TIPOGRAFIA | invisíveis, travessões, aspas curvas a cada mil caracteres | tipografia perfeita demais |
| VOZ | marcas de fala ("tá", "pra", "a gente"), pessoa, vícios de estrutura | português de redação |

O veredito pesa a média em 60% e o critério mais fraco em 40%. PASSA exige nota
geral 70 ou mais, sem nenhum critério abaixo de 55. Em canal do tipo `tematico`
ou `marca` com texto informativo, VOZ baixa é esperada; não force "tá" num
roteiro de história só para subir a nota.

## Diga isso com honestidade

São cinco heurísticas locais. Rodam na máquina do usuário e nada é enviado.
**Não** são GPTZero, Originality, Copyleaks, Winston ou Turnitin, não chamam
esses serviços e não garantem o veredito deles. Nunca diga que um texto é
indetectável.

Se o canal é de uma persona feita com IA, humanizar o texto não substitui
avisar que é IA, nem a declaração de conteúdo alterado ou sintético que o
YouTube pede no envio.

O bloco **youtube** do léxico corta "se inscreve" e "ativa o sininho" por
estilo e por retenção, não por regra: pedir like e inscrição é permitido pelo
YouTube. O que a política proíbe é oferecer recompensa em troca.

## Ordem das operações

1. `humanizar.py rascunho.txt -o limpo.txt --relatorio`
2. Leia os vícios apontados e reescreva essas linhas. Releia o que ficou depois
   das deleções.
3. `detectar.py rascunho.txt limpo.txt` para mostrar o antes e o depois.
4. Se o veredito não for PASSA, corrija o critério mais fraco e rode de novo.
   Duas rodadas é normal. Cinco quer dizer que o rascunho foi escrito por
   fórmula, e a solução é outro rascunho.
5. Mostre ao usuário o texto limpo e a nota. Nunca só a nota.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
