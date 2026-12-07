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

A regra completa, igual para todas as skills, está em `../yt-canais/qual-canal.md`.
Leia esse arquivo antes de começar: ele diz como descobrir o canal (o que o
usuário disse, senão o ativo, senão pergunte), que o canal vai na primeira
linha da resposta, e que vale rodar `canais.py nicho` e ler o `voz.md` dele.

## O que está explodindo agora

Para "o que está bombando no meu nicho" sem lista de canais, rode o caçador de
pautas (nesta pasta; usa o yt-dlp):

```bash
python3 pautas.py culinaria                       # últimos 30 dias, vídeos longos
python3 pautas.py culinaria --termos "bolo de pote" --dias 15 --canal bia
python3 pautas.py games --formato short
```

Ele busca os vídeos recentes do nicho, acha o normal de cada canal e mostra os
que fizeram 3 vezes ou mais esse normal, com a fórmula do título e os traços
que se repetem. Só canais em português entram. Use o assunto e a embalagem como
ponto de partida, escritos no ângulo e na voz do canal do usuário: título
copiado e molde repetido são a regra de conteúdo inautêntico.

## O swipe de canais escolhidos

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
