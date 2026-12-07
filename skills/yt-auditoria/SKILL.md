---
name: yt-auditoria
description: >-
  Faz a auditoria de um canal do YouTube de ponta a ponta (embalagem,
  constância, os primeiros 15 segundos e o que corrigir primeiro) e termina em
  UMA correção, não em vinte. Use para "audita meu canal", "por que meu canal
  não cresce", "analisa meus vídeos", ou quando o usuário colar o link de um
  canal.
---

# yt-auditoria

## Qual canal

A regra completa, igual para todas as skills, está em `../yt-canais/qual-canal.md`.
Leia esse arquivo antes de começar: ele diz como descobrir o canal (o que o
usuário disse, senão o ativo, senão pergunte), que o canal vai na primeira
linha da resposta, e que vale rodar `canais.py nicho` e ler o `voz.md` dele.

Auditoria que lista vinte problemas é um jeito de fugir do único que importa.
Esta termina em UMA correção.

Uma ferramenta fica nesta pasta e ela roda:

```bash
python3 resultado.py "Dados da tabela.csv" --canal lia      # ou o .zip inteiro da exportação
python3 resultado.py --coletar "@canal"                       # canal público, sem acesso ao Studio
python3 conferir.py "Dados da tabela.csv" --canal lia       # a nota de antes contra o resultado de depois
```

**Com API (opcional):** se o usuário autorizou o YouTube (`docs/api-youtube.md`),
o `youtube_api.py` lê o canal sem exportar o Studio à mão — `videos`, `video`,
`comentarios` e `analytics` (retenção média de verdade, não estimada). Sem
credencial, ele explica como criar e o fluxo sem API continua valendo. Cada canal
tem a própria autorização: passe `--canal NOME` (sem ele, vale o canal ativo) e
nunca use os números de um canal para outro. `youtube_api.py conectados` diz
quais canais têm a API ligada.

## Conferir depois de publicar

Quando o usuário pedir "a nota acertou?", ou uma auditoria de canal que já usa
este pacote, rode o `conferir.py` com a exportação (ou o JSON público) e o
`--canal`. Ele cruza a `nota_gancho` e a `nota_titulo` de cada linha do
`historico.md` com o resultado aos 7 e aos 28 dias e diz:

- **ACERTOU ou ERROU**, vídeo a vídeo (vídeo com menos de 7 dias: AGUARDE);
- **a correlação** da nota com o resultado neste canal (acima de 0,3 a nota ajuda
  a escolher; perto de 0 não ajuda; com menos de 8 vídeos é só indício);
- **o que falta no histórico** (nota, id).

Com 12 vídeos conferidos e a nota separando bem os bons dos fracos,
`--gravar-faixas` grava faixas de gancho próprias do canal, que passam a valer
no `gancho.py --canal`. Se a nota NÃO ajuda no canal, diga isso com todas as
letras: aí manda o `resultado.py`, não a nota.

## Antes de olhar

1. Leia `{pasta do canal}/voz.md` e `{pasta do canal}/historico.md`, se
   existirem.
2. **Peça a exportação de conteúdo do Studio**: Análises, Modo avançado,
   Conteúdo, período de "Todo o período" ou "Último ano", ícone de download,
   "Valores separados por vírgula (.csv)". Rode o `resultado.py` com ela e o
   `--canal`. Ele mostra, com Shorts e longos separados, quais fórmulas de título
   (e de gancho, se o histórico tiver) ficam acima e abaixo da mediana do próprio
   canal, com CTR e porcentagem assistida, e grava `resultados.md` na pasta do
   canal, que o `/yt-titulo` passa a ler. Uma fórmula com menos de 3 vídeos não
   tem veredito: não tire conclusão dela.
3. **Canal que não é do usuário, ou sem acesso ao Studio**: rode
   `resultado.py --coletar "@canal"` na máquina dele (usa o `yt-dlp`, o mesmo do
   `calibrar.py`; instale com `python3 -m pip install yt-dlp`). No PowerShell, o
   `@` do canal precisa de aspas, senão o próprio PowerShell apaga o nome. Ele baixa a lista
   pública de vídeos e Shorts, com data, curtidas e comentários, grava
   tudo num JSON (para analisar de novo sem baixar) e analisa. Sem Studio não há CTR nem retenção: diga isso
   na auditoria e não tire conclusão que dependa deles. Para os ganchos, o
   `../yt-roteiro/calibrar.py coletar` baixa as legendas automáticas dos vídeos
   mais e menos vistos; rode o `gancho.py` nos primeiros 15 segundos.
4. **Leia as três leituras do canal** que o `resultado.py` imprime antes de
   escolher a correção:
   - **ALCANCE OU CONTEÚDO**: se os vídeos fracos têm MAIS curtidas por mil
     views que os fortes, quem chega gosta e faltou gente chegar. A correção
     está na embalagem (título, thumbnail, assunto), não no vídeo. Se têm MENOS,
     o vídeo não segura: a correção está no gancho, no ritmo ou na entrega.
   - **TENDÊNCIA**: os primeiros vídeos contra os mais recentes (os de menos de
     14 dias ficam fora). Canal que começou forte e caiu pede uma pergunta: o
     que mudou no meio?
   - **CONSTÂNCIA**: o intervalo típico, os buracos e se o canal está atrasado.
   - **TRAÇOS DO TÍTULO**: número, tempo curto, superlativo, revelação,
     pergunta e "você", com contra sem. Em canal de série ("NOME: promessa"),
     a fórmula é lida na promessa.
   Diga sempre que são leituras de dados públicos, não medição do Studio.
5. **Nunca invente número.** Use o que o usuário mostrou (Studio, prints,
   exportações) e diga de onde veio cada número que você citar.

## O que olhar, nesta ordem

1. **Os últimos dez títulos, como conjunto.** Leia como lista, do jeito que a
   página do canal mostra. Prometem coisas diferentes? Rode todos no
   `../yt-titulo/titulo.py`. Canal em que todo título tem o mesmo formato tem
   problema de formato, não de título. E se os vídeos também parecem feitos no
   mesmo molde, mudando só o assunto, o problema é maior: é o tipo de canal que a
   regra de conteúdo inautêntico deixa sem monetização (ver
   `../yt-canais/regras.md`). Se for o caso, essa é a correção.
2. **As thumbnails no tamanho do feed.** Diminua. O que sobrevive? Se três
   estão ilegíveis nesse tamanho, essa é a correção e nada mais importa ainda.
   Olhe também como conjunto: se várias repetem a mesma imagem (a mesma onda, o
   mesmo rosto assustado, o mesmo vulcão), no feed parecem o mesmo vídeo, e quem
   já viu um acha que já viu o outro. O `../yt-titulo/thumb.py --json
   canal-publico.json --baixar` baixa todas, grava a folha no tamanho do feed e
   lista os pares mais parecidos com as views de cada um. Leia a folha antes de
   concluir.
3. **Os primeiros 15 segundos dos três vídeos mais recentes.** Transcreva e
   rode no `../yt-roteiro/gancho.py`. É aqui que a maioria dos canais perde.
4. **O ritmo de envio.** Não a frequência: a CONSTÂNCIA. Seis vídeos numa
   semana e depois um mês de nada é pior que um a cada quinze dias para sempre.
5. **O formato da retenção**, se o usuário consegue exportar. `/yt-retencao`.
6. **Dublagem.** Se os vídeos aparecem como "dublado automaticamente", parte
   das visualizações vem de outros idiomas. Não compare um vídeo dublado com um
   sem dublagem como se fossem iguais, e veja as Análises por país e idioma.
   Título e descrição traduzidos por quem fez o canal ajudam o público de fora
   (ver `../yt-canais/regras.md`).
7. **Shorts contra longos.** Se o canal faz os dois, compare cada formato com
   ele mesmo, nunca um com o outro: a view de Short é contada de outro jeito
   (ver `../yt-canais/regras.md`).

## Coisas que só aparecem no Brasil

- **Publi sem identificação** em vídeo antigo é risco de representação no
  CONAR, inclusive link de afiliado, e o YouTube também detecta conteúdo de
  marca não declarado e pode tirar o vídeo do ar (ver `../yt-canais/regras.md`). Se achar, diga, mas não
  é "a correção" a menos que seja o padrão do canal.
- **Golpe nos comentários** com o nome ou a foto do criador é sinal de canal
  que cresceu sem cuidar da seção de comentários. Ver `/yt-resposta`.
- **Monetização**: se o usuário pergunta "quando eu monetizo", leia a régua do
  Programa de Parcerias em `../yt-canais/regras.md` e diga a data da revisão. Peça para ele
  conferir no Studio, em Ganhar dinheiro, porque o YouTube muda esses números.

## O que entregar

- A maior correção, com nome, e o que fazer esta semana.
- Três coisas que já funcionam, para ninguém quebrar. Específicas; "sua energia
  é boa" não é observação.
- O que NÃO fazer ainda, e por quê.

Nunca abra uma auditoria com elogio que você não sente, e nunca termine com uma
lista de vinte coisas.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
