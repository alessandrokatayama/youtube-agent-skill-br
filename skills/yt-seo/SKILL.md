---
name: yt-seo
description: >-
  Escreve e revisa a descrição, as tags e o texto de busca de um vídeo do
  YouTube, mirando o que uma pessoa de verdade digita, e confere a
  identificação de publicidade antes do "...mais". Use para "escreve minha
  descrição", "tags", "SEO", "ajuda esse vídeo a ser encontrado", "ninguém acha
  esse vídeo".
---

# yt-seo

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

Busca é uma alavanca menor que a embalagem, e maior do que as pessoas acham
para vídeo que vive anos (tutorial, "como fazer", resenha). Para vídeo feito
para o feed de inscritos, diga isso e gaste o esforço no `/yt-titulo`.

```bash
python3 descricao.py descricao.txt --titulo "..." --busca "termo um,termo dois,termo três"
python3 descricao.py descricao.txt --publi --tags "bolo de cenoura,receita fácil"
```

## Antes de escrever

1. Leia `{pasta do canal}/voz.md`. Descrição também é voz.
2. **Nunca invente número, resultado ou fonte.**

## A descrição

- **As duas primeiras linhas são as únicas que quase todo mundo lê.** Elas
  aparecem antes do "...mais" e viram o trecho da busca. Diga o que o vídeo
  entrega, com as palavras que a pessoa teria digitado. O script mostra essa
  janela numa caixa, do jeito que um desconhecido lê.
- Depois, o link ou o material, se houver, para ficar acima da dobra.
- Depois, os capítulos (`/yt-capitulos` escreve).
- Depois, a versão longa: o que é coberto, para quem é, o que supõe que a
  pessoa já sabe.

## Publicidade, do jeito brasileiro

O guia do CONAR (resumido, com data de revisão, em `../yt-canais/regras.md`) pede
identificação ostensiva, visível sem precisar clicar em nada, e trata como
publicidade o vídeo pago, a permuta, o presente com acordo de divulgação e o
**link de afiliado com comissão**. No YouTube isso quer dizer três lugares:

1. **No vídeo**, falado ou na tela, logo no começo.
2. **Na primeira linha da descrição** ("#publi" ou "Contém links de
   afiliado"), porque o resto fica atrás do "...mais".
3. **"Contém promoção paga"** marcado nos detalhes do vídeo, quando o vídeo
   mostra ou cita o produto.

O script dá ERRO quando acha patrocínio, permuta ou link de afiliado
conhecido (Amazon, Shopee, Mercado Livre, Hotmart, Kiwify e outros) sem
identificação, ou com a identificação escondida depois do "...mais". Conteúdo
para criança pede identificação ainda mais clara. Isto não é assessoria
jurídica; na dúvida, um advogado.

## Hashtags e tags, com honestidade

- **Hashtag**: o YouTube mostra poucas acima do título e ignora todas quando
  passam do limite (números em `../yt-canais/regras.md`). Hashtag não tem espaço, e com
  acento é diferente de sem acento: escolha a que o público digita.
- **Tags** são um sinal fraco, e o próprio YouTube diz isso. Use para
  desambiguar (grafias, nomes de ferramenta, siglas que as pessoas digitam) e
  pare. Quinze é bastante. Tag que não tem a ver com o vídeo é contra as
  regras.

## O teste da busca

Antes de entregar, escreva as três buscas que este vídeo deveria ganhar e rode
com `--busca`. O script confere, sem ligar para acento, se as palavras delas
estão no título ou nas duas primeiras linhas. Se não estão, o problema é o
título, não a descrição: volte ao `/yt-titulo`.

## Outros idiomas

Se o canal usa a dublagem automática (ver "Dublagem automática e outros
idiomas" em `../yt-canais/regras.md`), ofereça o título e as duas primeiras
linhas da descrição em inglês e em espanhol, para o usuário colar em Conteúdo,
Idiomas. Traduza a promessa, não as palavras: o título em outro idioma segue as
mesmas regras do `/yt-titulo`. Nome de lugar ou de pessoa que o público de fora
conhece por outro nome vai pelo nome de lá (Pompeii, Lisbon).

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
