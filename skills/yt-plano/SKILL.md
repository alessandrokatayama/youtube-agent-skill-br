---
name: yt-plano
description: >-
  Planeja uma semana ou um mês de vídeos no YouTube (o que publicar, quando e
  em que ordem) no tamanho do tempo que o criador realmente tem, no horário de
  Brasília. Use para "planeja minha semana", "calendário de conteúdo", "o que
  eu posto", "não sei o que fazer no próximo vídeo", ou para planejar vários
  canais juntos.
---

# yt-plano

## Qual canal

A regra completa, igual para todas as skills, está em `../yt-canais/qual-canal.md`.
Leia esse arquivo antes de começar: ele diz como descobrir o canal (o que o
usuário disse, senão o ativo, senão pergunte), que o canal vai na primeira
linha da resposta, e que vale rodar `canais.py nicho` e ler o `voz.md` dele.

Plano que não cabe na semana é lista de arrependimentos. Faça duas perguntas
antes de escrever qualquer coisa, numa mensagem só: **quantas horas você
realmente tem esta semana**, e **o que já está meio pronto**.

## Antes de escrever

0. Se o usuário tem mais de um canal, rode `python3 ../yt-canais/painel.py
   --atualizar` e comece pelo canal com a ação mais urgente ("Atrasado",
   "Caindo"). O plano respeita o ritmo que o painel mostra.
1. Leia `{pasta do canal}/voz.md` (horas por semana, dia que funciona, se faz
   Shorts), `{pasta do canal}/historico.md` (perguntas que se repetiram nos
   comentários, o que já saiu) e `{pasta do canal}/swipe.md`, se existirem.
2. **Ouça os comentários.** Rode `python3 comentarios.py --coletar "@canal"`
   (nesta pasta; usa o yt-dlp) ou passe um arquivo de comentários. Ele lista os
   temas pedidos, as perguntas que se repetem, as correções e os golpes. Um tema
   pedido por muita gente entra no plano antes de qualquer ideia sua; uma
   pergunta repetida vira vídeo ou fixado; uma correção confirmada vira
   errata. Com `--canal`, grava `comentarios.md` na pasta do canal.
3. **Veja o que explodiu no nicho.** `python3 ../yt-viral/pautas.py <nicho>
   --canal <canal>` lista os vídeos recentes que fizeram muitas vezes o normal
   do próprio canal. Um assunto que aparece ali e nos pedidos dos comentários é
   o primeiro candidato da semana.
4. **Não presuma o dia.** O dia e o horário vêm do Studio ("Quando seu público
   está no YouTube"), no horário de Brasília. Canal novo, sem esse dado: use a
   sugestão do `../yt-viral/nicho.py horarios --canal NOME` (dias e horas em que
   os concorrentes publicam e em que renderam mais), dizendo que é ponto de
   partida. Sem nenhum dos dois, pergunte; não chute terça às 18h.
5. **Nunca invente número.** Meta de views ou de inscritos só se o usuário der.

## O formato da semana

- **Um âncora.** O vídeo para o qual a semana existe. Leva mais tempo e sai no
  dia que o Studio diz que é o melhor.
- **Um barato.** Feito de algo que já existe: um trecho, uma reação, a
  continuação do comentário que mais teve resposta na semana passada.
- **Shorts tirados do âncora.** Três, cortados do vídeo longo, não escritos à
  parte. O `/yt-shorts` acha.

Variar o molde é regra, não só gosto: série de vídeos com cara de modelo
pronto, que mudam só o assunto, entra na regra de conteúdo inautêntico e pode
tirar a monetização do canal (ver `../yt-canais/regras.md`). Numa semana, o âncora e o barato
não podem ser o mesmo formato com outro tema.

Três envios numa semana de sete dias, não sete. Plano de vídeo todo dia não é
plano que alguém cumpra, e os dias vazios é que deixam os cheios sobreviverem a
uma semana ruim.

## Brasil

- **Horário de Brasília** é o padrão (fusos do país em `../yt-canais/regras.md`). Se o
  público está concentrado em outro fuso ou fora do país, use o `fuso` do
  `canal.json`.
- **Datas que mexem com o comércio e com a busca** entram no mês certo, com
  antecedência de gravação: Dia das Mães, Dia dos Namorados (12 de junho), Dia
  dos Pais, Black Friday, Natal, volta às aulas, Copa e campeonatos para canal de
  esporte. Vídeo de data comemorativa sai uma a duas semanas antes, não no dia.
- **Feriado prolongado** derruba e muda o horário de audiência de muito canal.
  Pergunte se o canal já viu isso no Studio antes de marcar o âncora num.

## O que entregar

Uma tabela: dia, formato, título provisório, a frase única que o vídeo promete
e o que já existe para ele. Depois a linha honesta no fim: quantas horas isso
custa e o que cortar primeiro se a semana der errado.

Antes de entregar, valide: `python3 plano.py plano.json` (nesta pasta; um
exemplo válido está em `exemplo_plano.json`). Ele barra o plano que custa mais
horas do que você tem, sem UM âncora, com âncora e barato no mesmo formato, ou
com mais de 3 longos — e avisa quando faltam os 3 Shorts do âncora.

## Vários canais

Se o usuário pedir a semana de todos os canais, siga "Canais irmãos" no
`/yt-canais`: mesmo tema não vai para dois canais do mesmo público na mesma
semana, e a mesma pessoa não grava dois âncoras no mesmo dia.

No "publica", grave o plano em `{pasta do canal}/plano.md`, substituindo a
semana anterior, que vai para o fim do arquivo com a data.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
