---
name: yt-retencao
description: >-
  Lê a exportação de retenção de público do YouTube Studio, acha onde as
  pessoas realmente saíram e diz o que mudar. Use para "por que as pessoas
  param de assistir", "minha retenção está ruim", um gráfico ou CSV de
  retenção colado, ou "arruma o ritmo desse vídeo".
---

# yt-retencao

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

O gráfico de retenção é o único retorno honesto que o YouTube te dá. Quase
ninguém exporta.

```bash
python3 retencao.py retencao.csv --duracao 10:35
python3 retencao.py retencao.csv --duracao 10:35 --transcricao video.srt
```

Como baixar: Studio, o vídeo, Análises, Engajamento, o gráfico de retenção de
público, o ícone de download. O script aceita o arquivo como o Studio exporta
em português (ponto e vírgula, vírgula decimal) ou em inglês, e posição em %
ou em segundos. Quando o eixo é em %, passe `--duracao`: sem ela, a "abertura"
vira os primeiros 10% do vídeo e as quedas não podem ser cruzadas com a fala.

Se o usuário só tem um print do gráfico, leia o print, mas diga que os números
são aproximados e peça o arquivo para a próxima.

## Três problemas diferentes

- **VAZAMENTO DO GANCHO**: o que se perdeu nos primeiros 30 segundos. Abaixo de
  25% é saudável. É sempre a primeira coisa a corrigir, e a correção é sempre
  os primeiros 15 segundos do roteiro, nunca a edição. Ver `/yt-roteiro`.
- **PENHASCOS**: quedas íngremes num ponto só. Penhasco é um momento: troca de
  assunto sem aviso, leitura de patrocínio, preparação longa demais. Com
  `--transcricao`, o script imprime o que estava sendo falado na janela da
  queda, e é isso que transforma o relatório em algo que dá para usar.
- **DESLIZE**: a perda constante no meio. Deslize reto é ritmo. A correção é
  cortar, não reescrever. Ver `/yt-edicao`.

## O que entregar

Diga o MAIOR vazamento e uma mudança para ele. Não uma lista de cinco. O resto,
só se pedirem. E se o vazamento do gancho está saudável e o deslize é reto, diga
que o vídeo está bom e o problema é embalagem: mande para o `/yt-titulo`.

Leitura de patrocínio virou penhasco? Não esconda a publi para segurar
retenção: a identificação continua obrigatória. Mude onde e como ela entra (mais
curta, depois da primeira entrega, ligada ao assunto).

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
