---
name: yt-capitulos
description: >-
  Escreve os capítulos de um vídeo do YouTube a partir da transcrição e confere
  as regras do próprio YouTube para eles aparecerem de verdade. Use para
  "coloca capítulos", "minutagem", "timestamps", "divide esse vídeo em partes",
  ou para conferir um bloco de capítulos que não está aparecendo.
---

# yt-capitulos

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

```bash
python3 capitulos.py transcricao.srt --alvo 8
python3 capitulos.py --validar descricao.txt --duracao 12:40   # confere um bloco já escrito
```

## As regras, que não são opcionais

Uma lista de capítulos que quebra qualquer uma destas não vira capítulo
nenhum, e o YouTube não avisa: o bloco fica parado na descrição sem fazer nada.

- O primeiro tem que ser **0:00**.
- Tem que haver **pelo menos três**.
- Cada um tem **no mínimo 10 segundos**.
- Os tempos **sobem em ordem**.

O script confere as quatro e diz quando a lista não vale, em vez de deixar
colar. O `--validar` lê uma descrição pronta, que é o jeito mais rápido de
descobrir por que os capítulos de um vídeo publicado não aparecem.

## Reescreva toda linha

O `capitulos.py` acha bem as DIVISÕES: ele pontua as pausas que você fez de
verdade por quanto o vocabulário muda de um lado para o outro. Os títulos que
ele sugere são as palavras do assunto e são rascunho. Um capítulo chamado
"Thumbnail Título Clique" é provisório. Reescreva cada um como a promessa
daquele trecho, na voz do canal, em três a cinco palavras.

Capítulo também é diagnóstico de retenção: se um trecho não cabe num nome de
cinco palavras, ele é dois trechos ou é enchimento.

Depois de reescrever, rode o bloco final no `/yt-seo` junto com a descrição.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
