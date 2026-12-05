---
name: yt-viral
description: >-
  Descobre o que está funcionando de verdade no nicho do usuário no YouTube,
  ranqueia cada vídeo pelo quanto superou o próprio canal (com Shorts e longos
  separados) e dá nome à fórmula do título. Use para "o que está bombando no
  meu nicho", "acha vídeos virais do meu assunto", "por que esse vídeo
  explodiu", pesquisa de concorrente ou swipe file.
---

# yt-viral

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

View bruta mede o tamanho do canal, não a ideia. Este ranking usa o **múltiplo
sobre a mediana do próprio canal**, que é a única versão da pergunta que fala
do vídeo.

```bash
python3 swipe.py coletados.json --min 2
python3 swipe.py canal1.json canal2.json canal3.json
python3 swipe.py coletados.tsv --canal lia       # grava o swipe.md do canal
```

## Coletando a entrada

Precisa de **pelo menos quatro vídeos por canal** (e por formato), senão a
mediana não quer dizer nada; o script pula o grupo e avisa. Junte do jeito que
o usuário preferir:

- `yt-dlp --flat-playlist -J "https://www.youtube.com/@canal/videos" > canal.json`
  é o mais rápido. Um arquivo por canal; o script lê vários de uma vez. Para
  Shorts, a aba `/shorts`.
- A página pública do canal, anotada numa planilha (canal, título, views, url,
  duração). Views podem ir como o YouTube mostra: "412 mil", "1,2 mi".

**Ler, não raspar.** Só listagem pública, nunca sessão logada, nunca a senha ou
a conta do usuário. Dez canais, uma página cada, sem pressa. Baixar o vídeo de
outro canal para reaproveitar não é pesquisa: é direito autoral de outra
pessoa.

## Shorts e longos separados

O script calcula uma mediana para os Shorts e outra para os vídeos longos de
cada canal. O YouTube conta view de Short de outro jeito (ver `../yt-canais/regras.md`),
então numa mediana misturada qualquer Short parece fenômeno e qualquer longo
parece fracasso. Short é reconhecido pelo link `/shorts/` ou pela duração máxima
de Short no `regras.json`.

## Lendo a saída

O múltiplo é o sinal. A linha da fórmula é uma leitura do TÍTULO comparado com
[as 22 fórmulas](../yt-roteiro/ganchos.json): não é uma explicação de por que o
vídeo foi bem, e diga isso quando apresentar.

O que entregar: os cinco maiores com o múltiplo, a fórmula de cada um e a UMA
coisa de estrutura que eles têm em comum. Depois a linha mais difícil: qual
desses o usuário conseguiria fazer esta semana, na voz dele, com o que ele tem.

Estudar não é clonar. O swipe file serve para entender a estrutura que
funciona; copiar o formato de outro canal a ponto de os vídeos ficarem
intercambiáveis é exatamente o que a regra de conteúdo inautêntico do YouTube
não paga (ver `../yt-canais/regras.md`). Toda ideia que sair daqui precisa da transformação
do próprio canal.

Se o canal é de um nicho brasileiro, colete canais brasileiros. O que funciona
em canal americano do mesmo assunto ensina formato, não ensina título.

Com `--canal`, o script grava o resultado em `{pasta do canal}/swipe.md`, e o
`/yt-roteiro` e o `/yt-titulo` passam a ler. Um canal não lê o swipe do outro.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
