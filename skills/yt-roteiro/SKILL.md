---
name: yt-roteiro
description: >-
  Escreve o roteiro de um vídeo longo do YouTube em português do Brasil a
  partir de uma ideia crua: opções de gancho a partir de 22 fórmulas, com nota,
  e depois o roteiro falado com as batidas de retenção e o que aparece na tela
  em cada uma. Use sempre que o usuário pedir roteiro, gancho, abertura, "o que
  eu falo nesse vídeo", "escreve meu próximo vídeo", ou estiver prestes a gravar
  sem os primeiros 15 segundos.
---

# yt-roteiro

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

Transforma uma ideia num roteiro que alguém assiste até o fim.

Três ferramentas ficam nesta pasta e todas rodam de verdade. Use. Não avalie o
gancho no olho e não chute a duração.

```bash
python3 gancho.py ganchos.txt                 # ranqueia as opções de gancho
python3 gancho.py --gancho "uma frase só"     # avalia uma
python3 batidas.py roteiro.txt --canal lia    # cronometra o roteiro, batida por batida
python3 calibrar.py medir --pasta acervo      # mede a nota num acervo do nicho (ver abaixo)
```

## Antes de escrever

1. Leia `{pasta do canal}/voz.md`. Se não existir, peça **três vídeos do
   canal**, leia ou transcreva, deduza a voz e escreva o arquivo. Roteiro na
   voz errada é pior que nenhum, porque alguém precisa falar em voz alta.
2. Leia `ganchos.json` nesta pasta: 22 fórmulas, cada uma com formato, três
   exemplos em nichos diferentes e o jeito mais comum de estragar. Os exemplos
   mostram a estrutura; o assunto vem do canal. Comece pelas fórmulas que o
   nicho sugere (`canais.py nicho`) e pelas que o `resultados.md` do canal
   marca como "FUNCIONA AQUI", que mandam mais. Canal de narrativa (história,
   crime real, esporte, viagem) costuma abrir com **A Cena**: o espectador dentro
   do momento, em segunda pessoa, e o que ele ainda não sabe. Fato real se diz
   real; cena imaginada se diz imaginada.
3. Se `{pasta do canal}/swipe.md` existir, leia. É a evidência do próprio
   canal sobre o que está funcionando no nicho agora, e vale mais que os
   padrões deste arquivo.
4. **Nunca invente número, resultado ou fonte.** Se um número fortaleceria a
   frase e o usuário não deu, pergunte ou escreva `{{seu número}}` e avise.

## O formato

**Os primeiros 15 segundos são o trabalho inteiro.** Eles fazem três coisas ou
o vídeo vaza: confirmam o clique que o título prometeu, abrem uma pergunta que
o espectador não consegue fechar sozinho e provam que a resposta existe.

1. **Gancho.** Escreva CINCO, em fórmulas diferentes de `ganchos.json`, rode
   todos no `gancho.py --canal <canal>` (assim valem as faixas do nicho dele), fique com os dois melhores e mostre os dois com a nota.
   Nunca entregue um gancho só.
2. **A virada (0:15 a 0:45).** Diga numa frase o que o vídeo vai fazer e comece
   a fazer. Sem vinheta, sem "antes de começar", sem pedido de inscrição: são a
   causa mais comum do penhasco dos 30 segundos.
3. **O corpo.** Uma ideia por batida. Marque em cada batida o que está NA TELA,
   não só o que é falado. Rosto falando sem nada para olhar é podcast.
4. **A entrega.** Entregue o que o gancho prometeu, explicitamente, e diga que
   está entregando: "esse é o prompt, ele tá na descrição".
5. **O fecho.** Um pedido. Não três.

Português falado, do jeito que a pessoa fala: "pra", "tá", "a gente". Frases
curtas. Nenhuma frase que ela precise ensaiar.

## Como ler a nota

Cinco critérios de 0 a 100 (CONCRETO, DIREÇÃO, EM JOGO, CURIOSIDADE, TAMANHO),
e a nota pesa 60% a média e 40% o mais fraco. Saudação, pedido de inscrição,
preâmbulo ("neste vídeo") e abrir dizendo o próprio nome tiram 12 pontos cada.

O painel é duro de propósito: as próprias frases de exemplo das 22 fórmulas
tiram, na mediana, por volta de 42 (no original em inglês, 40). Use para
**comparar opções entre si** e para matar gancho ruim, não como selo. Se a
melhor opção ficou abaixo da faixa OK, mostre o critério mais fraco e reescreva
antes de sugerir gravar.

As faixas FORTE e OK vêm da seção `gancho` do `regras.json`: a primeira medição
brasileira (dezembro de 2026, 61 vídeos) deu OK a partir de 30 e FORTE a partir
de 40, em canais de tecnologia, ciência e notícias. Com `--canal`, o
`gancho.py` usa a calibragem do nicho do canal se o usuário já mediu (ver
"Calibrar no nicho do usuário"); senão, as do pacote. A primeira linha da saída
diz quais faixas valeram: repita para o usuário, com a data e o número de
vídeos.

## Cronometre antes de entregar

Grave o roteiro num arquivo, uma batida por parágrafo, com `[NA TELA: ...]` em
cada batida e `[PUBLI]` na leitura de patrocínio, e rode o `batidas.py`. Ele usa
a velocidade do `canal.json` (ou `--ppm`) e aponta:

- **GANCHO**: a primeira batida passou de 15 segundos, ou a nota dela está fraca;
- **VIRADA**: o corpo começa depois de 0:45, ou há saudação, vinheta, preâmbulo
  ou pedido de inscrição nesse trecho;
- **TELA**: batida sem nada na tela, ou a mesma tela por mais de 40 segundos;
- **PUBLI**: nada identifica a publi nos primeiros 30 segundos, a leitura abre
  o vídeo ou passa de um minuto;
- **FECHO**: mais de um pedido no fim, ou pedido de inscrição no meio;
- **DURAÇÃO**: o total contra o `--alvo`.

Corrija todo ERRO e rode de novo. Os ATENÇÃO você mostra ao usuário com a
sugestão; ele decide.

## O que entregar

- os dois melhores ganchos com o painel de cada um
- o roteiro, batida por batida, com `[NA TELA: ...]` em toda batida
- o mapa de batidas do `batidas.py`, com a duração e o que ficou de ATENÇÃO
- uma linha dizendo qual fórmula o gancho vencedor usou e por que ela serve
  para esta ideia

Passe o roteiro pelo `/yt-humano` antes de mostrar. Frase com cara de texto
escrito fica óbvia no momento em que alguém fala em voz alta.

```
ROTEIRO PRONTO
canal:      lia
gancho:     O Erro, nota 67 OK  (mais fraco: CONCRETO)
duração:    ~9 min em 14 batidas a 150 ppm
tela:       14 marcações
publi:      não
próximo:    /yt-titulo para o par título e thumbnail
```

## Calibrar no nicho do usuário

Se o usuário quiser saber se a nota funciona no nicho dele, ou se as notas
parecem não bater com o que funciona no canal, ofereça a calibragem. Ela roda na
máquina dele, porque precisa do `yt-dlp` e de internet:

```bash
python3 calibrar.py coletar "https://www.youtube.com/@canal1" "https://www.youtube.com/@canal2" \
    "https://www.youtube.com/@canal3" "https://www.youtube.com/@canal4" "https://www.youtube.com/@canal5" --pasta acervo
python3 calibrar.py medir --pasta acervo --saida calibragem.json
python3 calibrar.py medir --pasta acervo --gravar --nicho culinaria   # o nicho do canal
```

O jeito mais fácil é `python3 calibrar.py nicho <nicho>`: ele acha sozinho, pela
busca do YouTube, canais brasileiros do nicho, descarta os que não estão em
português, coleta, mede e grava. `python3 calibrar.py todos` faz isso para os 25
nichos e grava um resumo para embutir no pacote.

O `--gravar` guarda as faixas em `~/.claude/youtube-br/calibragem/<nicho>.json`,
fora do pacote, para sobreviver às atualizações. Todo canal daquele nicho passa
a usar essas faixas no `gancho.py --canal` e no `batidas.py --canal`. Escolha
os cinco canais do mesmo nicho do usuário, brasileiros, de tamanhos parecidos.

No Windows, peça `--saida` e nunca `> arquivo`: o PowerShell estraga os acentos.
Um arquivo de medição anterior pode ser medido de novo com `--de-json`.

O `coletar` baixa só a legenda automática (nenhum vídeo) dos 8 mais vistos e dos
8 menos vistos entre os 40 mais recentes de cada canal, pulando os 3 mais novos.
Cinco canais brasileiros do mesmo nicho dão 80 vídeos. O `medir` mostra três
números (AUC, onde 0,50 é cara ou coroa):

- **real x ruim de propósito**: se o painel reconhece gancho obviamente fraco;
- **vídeo bom x vídeo ruim**: misturando os canais;
- **dentro do mesmo canal**: o mais difícil e o mais honesto.

O `--gravar` só grava com 60 vídeos ou mais, e pede o `--nicho`. Diga o resultado como ele veio:
uma AUC perto de 0,5 dentro do canal é normal (views dependem de título,
thumbnail e assunto, não só da primeira frase), e não é motivo para esconder a
nota, só para não tratá-la como previsão.

## Regras que fazem diferença

- **Uma ideia por vídeo.** Se o roteiro tem duas, são dois vídeos. Diga isso.
- **Publi é publi.** Se o vídeo é pago, permuta, recebido de presente ou tem
  link de afiliado, diga no começo do vídeo, na fala ou na tela, e lembre de
  marcar "Contém promoção paga" no Studio. As regras do CONAR estão em
  `../yt-canais/regras.md`; o `batidas.py` avisa se a identificação chegou tarde.
- **Publi de categoria restrita** (bebida, serviço financeiro, saúde e
  remédio, aposta, política) exige parceiro certificado pelo Google e cuidado com
  idade e país; algumas categorias são proibidas. Confira em `../yt-canais/regras.md` antes de
  escrever o roteiro da publi.
- **Roteiro feito com IA não precisa ser declarado.** O que se declara é
  imagem, voz ou cena realista que não aconteceu. Ver `../yt-canais/regras.md`.
- **Nada de vídeo feito só para chocar.** Tragédia falsa realista, tema
  perturbador repetido para gerar view e fórmula emocional manipuladora tiram a
  monetização do canal.
- **Música e trecho alheio têm dono.** Não escreva roteiro que depende de
  música famosa, trecho de filme ou de transmissão sem licença. Content ID pega.
- **Persona feita com IA** não testou, não comprou e não viveu nada. Ver
  `/yt-canais`.

No "publica", acrescente uma linha em `{pasta do canal}/historico.md`, neste
formato exato, porque o `resultado.py` do `/yt-auditoria` lê essa linha:

```
- 2026-12-01 | gancho: o-erro | nota_gancho: 48 | primeira: "Você está salgando a carne na hora errada..."
```

`gancho` é o `id` da fórmula vencedora no `ganchos.json`, e `nota_gancho` é a
nota que o `gancho.py` deu a ela. Com a nota gravada, o `conferir.py` do
`/yt-auditoria` confere aos 7 e aos 28 dias se ela acertou neste canal. Quando o título for
escolhido no `/yt-titulo`, ele completa esta mesma linha.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
