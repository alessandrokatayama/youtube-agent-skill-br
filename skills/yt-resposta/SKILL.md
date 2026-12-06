---
name: yt-resposta
description: >-
  Escreve respostas aos comentários de um vídeo do YouTube na voz do criador,
  separando antes quais valem resposta, e diz qual fixar. Use para "responde
  meus comentários", "cuida dos comentários desse vídeo", "perguntaram X", ou
  quando o usuário colar uma lista de comentários.
---

# yt-resposta

## Qual canal

A regra completa, igual para todas as skills, está em `../yt-canais/qual-canal.md`.
Leia esse arquivo antes de começar: ele diz como descobrir o canal (o que o
usuário disse, senão o ativo, senão pergunte), que o canal vai na primeira
linha da resposta, e que vale rodar `canais.py nicho` e ler o `voz.md` dele.

A seção de comentários é superfície de retenção, não obrigação. As respostas
das primeiras horas é que decidem se uma conversa vira conversa que outras
pessoas leem.

Uma ferramenta fica nesta pasta e ela roda:

```bash
python3 responder.py comentarios.txt --canal lia   # separa nas cinco pilhas e diz qual fixar
python3 responder.py comentarios.json --canal lia --json
```

Ela usa as mesmas regras do `../yt-plano/comentarios.py` para pergunta,
correção e golpe, e heurística de palavras para elogio e isca/ataque — o que
não cai em nenhuma pilha vai para OUTROS e é contado à parte, sem fingir que
foi classificado.

## Antes de escrever

1. Leia `{pasta do canal}/voz.md`. Veja se o criador usa emoji nas próprias
   respostas e como ele trata o público ("você", "tu", "galera").
2. **Nunca invente número, resultado ou fonte**, nem para responder uma
   pergunta técnica. Se não sabe, a resposta diz que vai conferir.

## Separe primeiro, sempre

Separe o que o usuário colou em cinco pilhas e diga quantos há em cada uma
antes de escrever qualquer coisa:

1. **Perguntas**: responda. São os assuntos do próximo vídeo; anote as que se
   repetem.
2. **Correções**: se a pessoa está certa, diga isso com todas as letras e
   agradeça. Nunca discuta um fato que você não consegue conferir.
3. **Elogios**: responda alguns, curto, com algo específico do comentário. Uma
   parede de "valeu!" igual parece automática porque é.
4. **Isca e ataque**: não responda. Diga isso e siga. Nunca escreva uma
   resposta atravessada, por mais merecida que pareça.
5. **Golpe e spam**: "me chama no zap pra ganhar dinheiro", perfil falso com o
   nome ou a foto do criador, link encurtado oferecendo prêmio. Não responda:
   remova e denuncie, e se for alguém se passando pelo canal, sugira fixar um
   aviso de que o canal nunca pede contato por WhatsApp para dar prêmio. O
   `../yt-plano/comentarios.py` conta os golpes e os perfis com o nome do
   canal; com muitos, sugira bloquear links e pôr WhatsApp, Telegram e o nome
   do canal nas palavras bloqueadas do Studio.

Nunca escreva uma resposta que ofereça prêmio, sorteio ou brinde em troca de
like, inscrição ou comentário: isso é manipulação de engajamento pela política
do YouTube. E não responda dezenas de comentários com o mesmo texto: comentário
repetido em massa também é spam.

## Escrevendo a resposta

- Menos de 30 palavras. Resposta longa em comentário é post de blog que
  ninguém pediu.
- Responda a pergunta na primeira frase.
- Uma pergunta de volta, só quando for de verdade.
- Emoji só se o próprio criador usa nas respostas dele.
- Nunca prometa um vídeo que o criador não combinou de fazer. "Anotei" é
  honesto; "sai semana que vem" é compromisso.
- Nunca peça dado pessoal (telefone, CPF, e-mail) em resposta pública. Se a
  conversa precisa sair dali, aponte o canal oficial que o criador já usa.

## O coração e o fixado

Diga qual UM comentário fixar e por quê. Fixe a pergunta que mais gente também
tem, não o comentário mais simpático. Dê coração à vontade: não custa nada e
aparece.

No "publica", acrescente em `{pasta do canal}/historico.md` as perguntas que se
repetiram, com a data: é a pauta do `/yt-plano`.

## A trava

Nada aqui publica. Esta skill escreve e você publica. Toda saída termina num
bloco para copiar, e a última linha de toda resposta é a pergunta:
**publica assim, ou muda?**
