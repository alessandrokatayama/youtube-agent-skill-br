---
name: yt-shorts
description: >-
  Acha os Shorts escondidos dentro de um vídeo longo e escreve cada um, usando
  a transcrição para escolher trechos que se sustentam sozinhos. Use para
  "corta isso em shorts", "tira uns cortes desse vídeo", "reaproveita esse
  vídeo", "o que vale recortar".
---

# yt-shorts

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

Short tirado de um vídeo longo não é o trecho do melhor momento. É um momento
que **sobrevive sem o vídeo em volta**, e esse conjunto é bem menor.

Uma ferramenta fica nesta pasta e ela roda:

```bash
python3 trechos.py video.srt                       # .srt, .vtt ou .json do Whisper
python3 trechos.py video.srt --top 8 --max 70
```

## Escolhendo

Rode o `trechos.py` primeiro: ele propõe trechos de 20 a 55 segundos que não se
sobrepõem, não atravessam troca de assunto e não começam com frase que depende
da anterior, e dá nota à primeira frase de cada um. Depois leia os candidatos e
confira você mesmo as três coisas:

1. Abre num pensamento completo. Se a primeira frase precisa do minuto
   anterior, não é Short.
2. Tem uma virada: uma afirmação, e depois algo que complica ou prova.
3. Termina numa frase, não numa frase que se arrasta.

O limite de duração do Short está em `../yt-canais/regras.md`, mas o que segura gente que
não conhece o canal continua sendo curto. Passe de 60 segundos só se o trecho
realmente precisa.

Mostre os cinco melhores com a minutagem, a primeira e a última frase, para o
usuário descartar um sem ler a transcrição inteira. O script lê o texto, não a
imagem: um trecho ótimo de fala em cima de uma tela de computador ilegível em
9:16 não serve, e isso só você e o usuário conseguem ver.

## Escrevendo cada um

- **Uma primeira frase NOVA.** A frase do vídeo longo supõe um contexto que este
  espectador não tem. Escreva a substituta e rode no
  `../yt-roteiro/gancho.py`. Ela vai ser gravada à parte ou narrada por cima.
- **Texto de tela nos dois primeiros segundos**, com palavras diferentes da
  frase falada. Seis palavras ou menos.
- **Um ponto de loop**: o que a última frase arma para a primeira responder.
- **Nota de enquadramento vertical**: o que sai de um quadro 16:9 cortado em
  9:16 e se isso importa (tela de computador, segunda pessoa no plano, texto na
  lateral).
- **Legenda queimada.** A maioria assiste o primeiro segundo sem som.

## Brasil e regras

- Se o vídeo longo era publi, o Short que mostra o produto também é publi, e
  precisa da identificação nele mesmo: quem vê o Short não viu o aviso do vídeo
  original, e o guia do CONAR pede identificação visível em cada conteúdo
  (ver `../yt-canais/regras.md`).
- Short com trecho de música, filme ou jogo que o canal não tem licença leva
  reivindicação de Content ID do mesmo jeito que o vídeo longo.
- Link no Short: o lugar é o "vídeo relacionado" apontando para o longo, não
  "link na descrição", que quase ninguém abre num Short.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
