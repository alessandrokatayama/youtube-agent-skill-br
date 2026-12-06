# Qual canal — a regra compartilhada

Este arquivo é a única cópia da regra de qual canal usar. As 12 skills que
precisam dela apontam para cá em vez de repetir o texto: mudou a regra,
muda aqui, e um teste (`test_qual_canal_extraido`, em `tests/test_estrutura.py`)
falha se o texto voltar a ser copiado numa skill.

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
