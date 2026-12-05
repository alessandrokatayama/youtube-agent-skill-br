---
name: yt-edicao
description: >-
  Transforma a transcrição de uma gravação bruta numa lista de cortes (EDL):
  silêncio, enchimento ("é...", "tipo", "né") e frase recomeçada, com minutagem.
  Use para "edita isso", "corta os silêncios", "deixa o vídeo mais enxuto",
  "eu enrolei muito", ou qualquer pedido de encurtar uma gravação a partir da
  transcrição.
---

# yt-edicao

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

Uma lista de cortes a partir de uma transcrição com tempo. Ela imprime os
cortes. Você aplica.

```bash
python3 cortes.py transcricao.srt               # .srt, .vtt ou .json do Whisper
python3 cortes.py transcricao.srt --piso 0.35 --json
```

Ainda não tem transcrição? Peça uma, ou gere antes: `whisper` com
`--language pt`, `faster-whisper`, ou a legenda automática que o YouTube cria
num envio não listado. Não chute tempo.

## O que ele acha

- **SILÊNCIO**: pausa maior que o piso, cortada pelo MEIO para os dois lados
  guardarem um respiro. Corte colado na fala é o que deixa um take enxugado com
  som de quem está sem ar.
- **ENCHIMENTO**: trecho que é só "é...", "hã", "tipo", "então", "né", "tá",
  "enfim", "basicamente", "na verdade", "deixa eu ver".
- **REPETIÇÃO**: frase recomeçada. Comparada com a última fala de verdade, não
  com o trecho imediatamente anterior, porque quase todo retake tem um "é..."
  entre as duas tentativas. A comparação ignora acento, então "atenção" e
  "atencao" são a mesma palavra.

Cortes que se sobrepõem são somados uma vez só no total.

## O que ele não faz

Não encosta em vídeo nem em áudio. Não tem opinião sobre seu B-roll. Os
"40% mais curto" do relatório são 40% da FALA: se o vídeo tem uma demonstração
longa em silêncio, esse número está errado. Confira a lista contra as imagens
antes de acreditar na duração final.

O piso padrão é 0,45 s. Quem fala rápido e corta seco pode baixar para 0,35;
canal de conversa e entrevista costuma querer 0,6 para não ficar picotado.

## O que entregar

A lista, a duração final e uma linha sobre o padrão que mais apareceu ("12 dos
19 cortes são recomeço de frase: vale gravar com roteiro mais curto por
batida"). Se a pessoa edita no CapCut, Premiere, DaVinci ou outro editor,
ofereça o `--json` para ela importar ou seguir.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
