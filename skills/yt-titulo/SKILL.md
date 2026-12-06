---
name: yt-titulo
description: >-
  Escreve e revisa o título e o texto da thumbnail de um vídeo do YouTube como
  um par só, conferindo corte no computador e no celular, repetição entre os
  dois, palavra vaga e isca antes de publicar. Use para "ideia de título",
  "como eu chamo esse vídeo", "texto da thumbnail", "meu CTR está baixo",
  "embalagem do vídeo", ou qualquer pedido de renomear um vídeo publicado.
---

# yt-titulo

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

O título e a thumbnail são UMA unidade. Escrever os dois separados é o motivo
de quase toda embalagem falhar: a thumbnail repete o título, e metade da
superfície de clique diz a mesma coisa duas vezes.

```bash
python3 titulo.py --titulo "..." --thumb "SEM ACADEMIA"
python3 titulo.py titulos.txt                  # um por linha, ranqueados
python3 titulo.py titulos.txt --thumb "..."    # todos contra a mesma thumbnail
python3 thumb.py pasta-de-thumbnails/          # as imagens no tamanho do feed, e as repetidas
python3 thumb.py --json canal-publico.json --baixar   # as do canal (do resultado.py --coletar)
```

## Antes de escrever

1. Leia `{pasta do canal}/voz.md`. Título também é voz: um canal que fala
   "a gente" não tem título em linguagem de manchete de portal.
2. Se `{pasta do canal}/swipe.md` existir, leia: ele diz quais fórmulas de
   título estão ganhando no nicho deste canal.
3. **Nunca invente número.** "Em 30 dias" só se foram 30 dias. Se falta o
   número, pergunte.

## O que o script confere, e por quê

- **O corte do computador e o do celular** aparecem separados porque falham
  diferente: o do computador perde o fim, o do celular pode perder o assunto.
  Os números (e o limite do campo) vêm de `../yt-canais/regras.md` e do `regras.json`.
- **A thumbnail não pode repetir o título.** Palavras diferentes, mesma
  promessa. A comparação ignora acento e maiúscula: "VOCÊ" e "você" são a
  mesma palavra.
- **Poucas palavras na thumbnail** (três, no `regras.json`). No tamanho do
  feed, a quarta vira borrão.
- **Número, nome ou data** ganham de qualquer adjetivo. "Incrível", "absurdo",
  "segredo", "definitivo" e companhia são apontados.
- **Duas palavras em maiúsculas** é o teto antes de parecer spam.
- **Isca** ("assista até o final", "você não vai acreditar") é apontada. O
  título promete o vídeo; quem pede para assistir já perdeu o clique.
- **Promessa que o vídeo não cumpre é spam para o YouTube**, não só um título
  ruim: título ou thumbnail usados para enganar podem tirar o vídeo do ar (ver
  `../yt-canais/regras.md`). Antes de entregar, confira que o vídeo entrega
  exatamente o que o par título e thumbnail promete.
- **< e >** não são aceitos pelo YouTube no título.
- **Série com prefixo** ("A TRAGÉDIA DE POMPEIA: a cidade que..."): as
  maiúsculas antes dos dois-pontos contam como marca, não como grito. O aviso do
  celular olha se a promessa, depois dos dois-pontos, aparece no corte. Quando o
  nome no prefixo é desconhecido do público (um lugar, um caso), o prefixo
  sozinho não vende o clique: traga a promessa para a frente e deixe a série no
  fim ou na thumbnail.

## A imagem da thumbnail

O `thumb.py` (precisa do Pillow: `python3 -m pip install pillow`) reduz cada
thumbnail ao tamanho do feed e grava uma folha com todas lado a lado
(`folha-thumbs.png`). **Abra a folha e olhe** (se você é o Claude, leia a
imagem): é assim que o espectador vê. Ele aponta:

- **escura** ou **clara demais**, e **pouco contraste**: some no feed;
- **cena mais carregada que o resto do canal**: pequena vira ruído;
- **os pares mais parecidos**: mesma composição e mesmas cores. No feed, quem
  já viu uma acha que já viu a outra. O corte é relativo ao próprio canal, e a
  ferramenta não entende o assunto: confirme olhando a folha.

Texto na imagem, rosto e expressão quem julga é você. Para a thumbnail nova,
rode junto com as do canal e veja se ela forma par com alguma antiga.

## Escreva dez, fique com dois

Gere dez títulos, rode todos no `titulo.py`, mostre os três melhores com a nota
e o problema específico de cada um. Para o vencedor, escreva o briefing da
thumbnail: a expressão, o enquadramento, as três palavras e o que o fundo
precisa fazer para manter contraste no tamanho do feed.

Se o canal tem acesso a **Testar e comparar** no Studio, sugira subir os
melhores pares: o YouTube escolhe o vencedor pelo tempo de exibição, não só
pelo clique. Quem pode usar e o que fica de fora estão em `../yt-canais/regras.md`.

## Português do Brasil

- Título em caixa de frase ("Treinei 20 minutos por dia durante um mês"), não Em Caixa
  De Título Como Em Inglês. Nome próprio com maiúscula.
- "R$ 4 mil" e "4 mil reais" são números para o script. "Mil" por extenso
  também.
- Acento importa para quem busca: confira com `/yt-seo` se o termo que o
  público digita tem acento ou não.

Antes de escrever, se existir `{pasta do canal}/resultados.md` (gravado pelo
`/yt-auditoria`), leia: ele diz quais fórmulas de título funcionam **neste
canal**. Uma fórmula marcada "FUNCIONA AQUI" vale mais que qualquer padrão do
nicho; uma marcada "não funciona aqui" só entra se o usuário pedir.

No "publica", grave o título e a thumbnail em `{pasta do canal}/historico.md`.
Se a linha mais recente veio do `/yt-roteiro` e ainda não tem título, complete
essa mesma linha; senão, crie uma nova:

```
- 2026-12-01 | gancho: o-erro | nota_gancho: 48 | primeira: "..." | título: Treinei 20 minutos por dia durante um mês | nota_titulo: 76 | thumb: SEM ACADEMIA
```

`nota_titulo` é a nota que o `titulo.py` deu ao título escolhido. Depois que o
vídeo for publicado, peça o id do vídeo (as 11 letras e números
depois de `watch?v=`) e acrescente `| id: abc123XYZ_0` na linha. Com o id, o
cruzamento com o Studio não depende do título ficar igual.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
