---
name: yt-canais
description: >-
  Gerencia vários canais do YouTube no mesmo pacote: cria uma pasta por canal
  (voz, swipe file, histórico e plano separados), troca o canal em uso, lista
  os canais e liga cada um à sua skill de persona. Use quando o usuário disser
  "cria um canal novo", "agora é pro outro canal", "troca pro canal X", "quais
  canais eu tenho", "esse vídeo é do @canal", ou cuidar de mais de um canal
  (pessoal, marca, temático ou personagem feito com IA).
---

# yt-canais

Quem cuida de mais de um canal não pode ter um voz.md só. O tom do canal
pessoal vaza para o da marca, o swipe file de culinária manda título para o
canal de tecnologia, e o histórico de comentários mistura quem comentou onde.
Esta skill separa tudo por canal.

Uma ferramenta fica nesta pasta e ela roda:

```bash
python3 canais.py listar
python3 canais.py criar lia --arroba @liaexplica --tipo persona --persona lia-persona
python3 canais.py usar lia
python3 canais.py ativo
python3 canais.py pasta cozinha-da-bia
python3 canais.py importar lia        # traz o voice.md do pacote original em inglês, se existir
```

## Onde fica cada coisa

```
~/.claude/youtube-br/
    ativo                 nome do canal em uso
    canais/
        <canal>/
            canal.json    @, tipo, skill de persona, fuso do público, palavras por minuto
            voz.md        como este canal fala na câmera
            swipe.md      o que funciona no nicho deste canal (/yt-viral)
            historico.md  o que foi publicado e respondido (/yt-roteiro, /yt-titulo, /yt-resposta...)
            resultados.md o que funciona neste canal, lido da exportação do Studio (/yt-auditoria)
            plano.md      a semana deste canal (/yt-plano)
```

Ao lado de `canais.py` ficam `regras.md` e `regras.json`, que valem para todos
os canais (ver abaixo).

Nas outras skills, `{pasta do canal}` quer dizer
`~/.claude/youtube-br/canais/<canal>/`. Para descobrir, rode `canais.py pasta`
(canal ativo) ou `canais.py pasta <nome>`.

## Criar um canal

Pergunte numa mensagem só:

1. **O @** e um nome curto para a pasta (`lia`, `cozinha-da-bia`).
2. **O tipo**: `pessoal` (a pessoa falando por ela mesma), `marca` (empresa ou
   loja), `nicho` (canal temático ou de fã: um time, uma série, receitas,
   notícias de um assunto) ou `persona` (personagem feito com IA).
3. **Se existe uma skill de persona** para esse canal. Se existe, registre com
   `--persona`. Ela passa a valer por cima do voz.md.
4. **Quantas palavras por minuto** a pessoa fala, se souber (`--ppm`). O padrão
   é 150.

Depois rode `canais.py criar` e preencha o voz.md do canal, de preferência a
partir de três vídeos reais.

O primeiro canal criado vira o ativo sozinho. Com mais de um, use `--usar` ou
`canais.py usar`.

## A regra que todas as skills seguem

Antes de ler ou gravar qualquer arquivo de canal:

1. **Se o usuário disse o canal** (nome, @ ou "pro canal da Bia"), use esse,
   mesmo que outro esteja ativo. Não troque o ativo sem ele pedir.
2. **Senão, use o ativo** (`canais.py ativo`). Diga qual é na primeira linha da
   resposta ("Canal: lia"), para um engano aparecer na hora.
3. **Se há vários e nenhum ativo**, pergunte qual. Não chute.
4. **Se não existe nenhum**, ofereça criar. Dá para seguir sem canal, mas sem
   voz e sem histórico.
5. **Nunca misture.** O swipe file, o histórico e o plano de um canal não
   entram no trabalho de outro, a menos que o usuário peça uma visão de todos.

## Canais do tipo persona

Quando `canal.json` tem `tipo: persona`:

- **Leia a skill de persona indicada antes de escrever.** As regras dela valem
  por cima de qualquer padrão deste pacote.
- **Nunca invente vivência.** Personagem feito com IA não "testou" nada, não
  "foi" a lugar nenhum e não tem cliente. Fórmula do tipo Eu Testei ou O Recibo
  só se o fato for real e da operação por trás do canal, dito como tal.
- **Transparência de IA.** Personagem realista feito com IA é declarado no
  envio ("Uso de IA" no Studio), e o YouTube também detecta e rotula sozinho; a
  skill de persona diz como o canal avisa o resto. Humanizar o texto nunca é
  esconder isso. O que precisa e o que não precisa declarar está em `regras.md`.
- **Persona de IA não é especialista em tema sensível.** Personagem de IA que se
  apresenta como médico, advogado, consultor financeiro ou comentarista político
  e dá conselho faz o canal perder a monetização. Ele pode falar do assunto como
  personagem que conta, explica o básico e indica um profissional; nunca como o
  profissional.
- **Publi da persona é publi.** O guia do CONAR vale para avatar e personagem
  virtual do mesmo jeito.

## Canais do tipo nicho

Canal temático ou de fã fala de um assunto, não de uma pessoa. Por isso:

- **Terceira pessoa é normal.** O gancho tira nota menor em DIREÇÃO e o
  detector dá VOZ baixa para texto informativo. Isso é esperado.
- **Fato precisa de fonte.** Data, placar, número e citação vêm de fonte
  confiável, dita no vídeo ou na descrição. Nunca complete uma história com
  detalhe que não está na fonte.
- **Canal de fã não é o oficial.** Escudo, mascote e marca são do dono; o nome
  e o banner precisam deixar claro que é de torcedor ou de fã.
- **Molde repetido não monetiza.** Canal temático, sem rosto ou feito com IA
  em série é o alvo da regra de conteúdo inautêntico: vídeos com cara de modelo
  pronto, que mudam só o assunto, podem tirar a monetização do canal inteiro.
  Cada vídeo precisa de uma transformação real: análise, opinião, contexto,
  pesquisa própria. Ver `regras.md`.
- **Música, transmissão e trecho de jogo têm dono.** Usar sem licença rende
  reivindicação de Content ID ou aviso de direitos autorais, que pode tirar a
  monetização do vídeo ou derrubar o canal. Comentar e analisar é diferente de
  reproduzir.

## Canais irmãos

Com vários canais, o usuário pode pedir uma visão conjunta ("planeja a semana
de todos os canais"). Leia os arquivos de cada um e cuide de três coisas: não
pôr o mesmo tema na mesma semana em canais do mesmo público, não marcar duas
gravações no mesmo horário se é a mesma pessoa gravando, e não fazer um canal
parecer cópia do outro.

## As regras que envelhecem

Limites do YouTube, regras do CONAR e a régua de monetização ficam num lugar
só: `regras.md` (texto) e `regras.json` (os números que os scripts usam), nesta
pasta. As outras skills citam esses arquivos em vez de repetir os números.
Quando o usuário perguntar uma regra de plataforma, leia `regras.md` e diga a
data de `revisado_em`. Se a data tiver mais de seis meses, avise e ofereça
conferir na fonte antes de responder.

## Quem já usava o pacote original

O pacote original, em inglês, guarda um `voice.md` só em `~/.claude/youtube/`.
`canais.py importar <canal>` copia esse arquivo para a pasta do canal como
`voz-original-en.md`, sem mexer no original e sem sobrescrever nada. Depois
peça ao Claude para passar o que serve para o voz.md, em português.

## Saída

```
CANAIS
 * lia                @liaexplica          persona   [voz, swipe, historico]  persona: lia-persona
   cozinha-da-bia     @cozinhadabia        marca     [voz, plano]

Canal ativo: lia
```

Este script nunca apaga um canal. Para remover, o usuário apaga a pasta.
