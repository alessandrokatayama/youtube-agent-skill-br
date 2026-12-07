---
name: yt-canais
description: >-
  Gerencia vários canais do YouTube no mesmo pacote: cria uma pasta por canal
  (voz, swipe file, histórico e plano separados), troca o canal em uso, lista
  os canais, guarda o nicho de cada um (com os cuidados daquele assunto) e liga
  cada canal à sua skill de persona. Use quando o usuário disser
  "cria um canal novo", "agora é pro outro canal", "troca pro canal X", "quais
  canais eu tenho", "esse vídeo é do @canal", "meu canal é de culinária", ou cuidar de mais de um canal
  (pessoal, marca, temático ou personagem feito com IA).
---

# yt-canais

Quem cuida de mais de um canal não pode ter um voz.md só. O tom do canal
pessoal vaza para o da marca, o swipe file de culinária manda título para o
canal de tecnologia, e o histórico de comentários mistura quem comentou onde.
Esta skill separa tudo por canal. A regra de descobrir para qual canal é o
trabalho (a mesma nas outras 12 skills) fica em `qual-canal.md`, nesta pasta:
é a única cópia dela.

Uma ferramenta fica nesta pasta e ela roda:

```bash
python3 canais.py listar
python3 canais.py criar lia --arroba @liaexplica --tipo persona --persona lia-persona --nicho educacao
python3 canais.py criar cozinha-da-bia --nicho "receitas de bolo"   # o nicho sai das palavras do usuário
python3 canais.py definir lia --nicho tecnologia   # muda nicho, tipo, persona, fuso, ppm ou @
python3 canais.py nichos              # os nichos conhecidos
python3 canais.py nicho               # cuidados, provas, formatos e faixas do nicho do canal ativo
python3 painel.py --atualizar --abrir # todos os canais numa página, com "o que fazer agora"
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
            canal.json    @, tipo, nicho, skill de persona, fuso do público, palavras por minuto
            voz.md        como este canal fala na câmera
            swipe.md      o que funciona no nicho deste canal (/yt-viral)
            historico.md  o que foi publicado e respondido (/yt-roteiro, /yt-titulo, /yt-resposta...)
            resultados.md o que funciona neste canal, lido da exportação do Studio (/yt-auditoria)
            plano.md      a semana deste canal (/yt-plano)
```

Ao lado de `canais.py` ficam `regras.md` e `regras.json`, que valem para todos
os canais (ver abaixo), e `nichos.json`, com os cuidados de cada assunto. Fora
do pacote, `~/.claude/youtube-br/calibragem/<nicho>.json` guarda as faixas do
gancho que o usuário mediu no nicho dele (`calibrar.py --gravar --nicho`).

Nas outras skills, `{pasta do canal}` quer dizer
`~/.claude/youtube-br/canais/<canal>/`. Para descobrir, rode `canais.py pasta`
(canal ativo) ou `canais.py pasta <nome>`.

## Criar um canal

Pergunte numa mensagem só:

1. **O @** e um nome curto para a pasta (`lia`, `cozinha-da-bia`).
2. **O assunto do canal**, com as palavras do usuário ("receitas de bolo",
   "finanças para quem está endividado", "Minecraft"). Passe em `--nicho`: o
   script acha o nicho conhecido (`canais.py nichos`) e guarda as palavras como
   assunto. Assunto que não bate com nenhum fica como `outro`, com os cuidados
   gerais, e funciona do mesmo jeito.
3. **O tipo**: `pessoal` (a pessoa falando por ela mesma), `marca` (empresa ou
   loja), `tematico` (canal temático ou de fã: um time, uma série, receitas,
   notícias de um assunto) ou `persona` (personagem feito com IA).
4. **Se existe uma skill de persona** para esse canal. Se existe, registre com
   `--persona`. Ela passa a valer por cima do voz.md.
5. **Quantas palavras por minuto** a pessoa fala, se souber (`--ppm`). O padrão
   é 150.

Depois rode `canais.py criar` e preencha o voz.md do canal, de preferência a
partir de três vídeos reais.

Ofereça em seguida o **estudo do nicho** (`../yt-viral/nicho.py estudo --canal
NOME`): concorrência alta, média ou baixa do nicho e de pelo menos cinco
sub-nichos, com as métricas, para o criador decidir se fica no nicho, foca num
sub-nicho ou muda. E o `nicho.py horarios --canal NOME` para o dia e a hora de
publicar.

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

## O comando yt e a rotina

Todas as ferramentas também respondem pelo comando único `yt`, na raiz do
pacote (`yt ajuda`). Quando o usuário quiser "que rode sozinho toda semana",
indique `yt rotina instalar` (ele escolhe o dia e a hora com `--dia` e
`--hora`): agenda no computador dele a coleta dos canais, os comentários, a
conferência, as pautas e o painel. Agendar mexe no computador dele: diga o dia
e a hora antes, e como tirar (`yt rotina remover`).

## O painel

Quando o usuário perguntar "como estão os meus canais", "qual canal está indo
mal" ou "o que eu faço essa semana", rode `python3 painel.py --atualizar` (nesta
pasta). Ele baixa os dados públicos de cada canal com `@` e grava uma página com
todos, e imprime uma linha "o que fazer agora" por canal: comece a resposta por
essas linhas. Canal sem `@`, sem nicho ou com o `voz.md` ainda no modelo aparece
com o passo que falta.

## Só português do Brasil

O pacote é para canais em português do Brasil. Se o usuário cadastrar ou
auditar um canal em outro idioma, diga que os números valem, mas a leitura de
gancho, título, comentários e golpes não.

## O nicho do canal

O pacote serve para qualquer assunto. O que muda de um nicho para outro fica
no `nichos.json` e aparece com `canais.py nicho`:

- **Cuidados**: o que a política do YouTube e a lei brasileira mudam naquele
  assunto (finanças e a CVM, saúde e a desinformação médica, infantil e o
  "feito para crianças", futebol e os direitos de transmissão...). Somam-se às
  regras gerais do `regras.md`. Toda skill que escreve, sugere ou audita lê.
- **O que conta como prova** naquele assunto.
- **Formatos e fórmulas de gancho que costumam combinar**: ponto de partida,
  não medição. O `resultados.md` do canal manda mais.
- **As faixas do gancho**: as do pacote, até o usuário calibrar o nicho dele
  (ver `/yt-roteiro`).

Canal sem nicho gravado: pergunte o assunto e rode `canais.py definir <canal>
--nicho "..."`. Os exemplos de cada fórmula vêm de nichos diferentes de
propósito: escreva sempre no assunto do canal, nunca copie o assunto do
exemplo.

## Canais do tipo temático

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
