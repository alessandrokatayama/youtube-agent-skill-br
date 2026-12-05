# voz.md

Cada canal tem o seu. O `/yt-canais criar` copia este modelo para
`~/.claude/youtube-br/canais/<canal>/voz.md`, e todas as skills do pacote leem
o do canal em uso. Dez minutos aqui valem mais do que qualquer prompt, porque no
YouTube alguém precisa falar as palavras em voz alta, e roteiro na voz errada é
ilegível na câmera.

Se preferir não preencher na mão, mande ao Claude três vídeos do canal (link,
transcrição ou o .srt) e diga "escreve o voz.md desse canal a partir disso".
Funciona melhor do que chutar as respostas.

---

## O canal

- **Tipo:** (pessoal / marca / temático, como canal de fã / persona feita com IA)
- **Assunto (nicho):** (com as suas palavras: "receitas de bolo", "finanças para
  quem está endividado", "Minecraft". O `/yt-canais` grava no `canal.json` e
  mostra os cuidados desse assunto com `canais.py nicho`.)
- **Quem fala:** (eu mesmo / a marca, em nome de uma equipe / um personagem)
- **Skill de persona que manda mais que este arquivo:** (se existir, as regras
  dela valem por cima de tudo aqui)
- **Canais irmãos:** (outros canais que você cuida e que não podem parecer cópia deste)

## Com quem eu falo

Uma pessoa. Descreva direito: não "quem gosta de cozinhar", mas "quem cozinha
para a família no fim de semana, já perdeu dois bolos este mês e não sabe se o
problema é o forno ou a receita".

-

## Como eu falo de verdade

- **Transcrição do meu melhor vídeo, ou de três:** (cole aqui. Não como você
  gostaria de soar; como você soa.)
- **Na câmera eu sou:** (rápido e animado / seco / calmo / engraçado / sério)
- **Você ou tu? "A gente" ou "nós"?**
- **Gírias e bordões que são meus:** (mantenha, são marca)
- **Palavras que eu nunca falaria:** (seja específico: "alavancar",
  "sem mais delongas", "fala galera")
- **Falo palavrão:** (sim / leve / não)
- **Velocidade:** (palavras por minuto, se você já cronometrou lendo um roteiro.
  O padrão do pacote é 150.)

## O que eu não afirmo

Números que não posso mostrar, resultados que não são meus, ferramentas que não
usei. Escreva aqui para as skills recusarem por você, em vez de você pegar na
edição.

-

## Provas que posso usar

Números, resultados e histórias reais em que eu coloco meu nome. As skills nunca
inventam nenhum: se esta seção estiver vazia, todo rascunho volta com
`{{seu número}}` no lugar.

-

## Meu formato

- **Duração típica do vídeo longo:**
- **Como o vídeo abre:** (tem vinheta? Quantos segundos? Ela pode sair?)
- **Rosto na câmera:** (sempre / às vezes / sem rosto, só tela ou narração)
- **Onde eu gravo e o que aparece atrás de mim:**
- **Faço Shorts?** (sim, cortados do longo / sim, gravados à parte / não)
- **Dia e horário que mais funcionam:** (o que o Studio mostra em "Quando seu
  público está no YouTube", no horário de Brasília. Não chute.)
- **Horas por semana que eu realmente tenho para o canal:**

## Publicidade

- **Faço vídeo patrocinado, permuta ou uso link de afiliado?** (se sim, ele é
  identificado no começo do vídeo, na fala ou na tela, na primeira linha da
  descrição e com "Contém promoção paga" marcado)
- **Público infantil?** (se o canal é feito para crianças, isso muda o que
  pode ser feito; marque no Studio e diga aqui)

## O pedido

- **O único pedido do fim do vídeo:** (inscrever, baixar o material, ver o
  próximo vídeo, entrar no grupo. Um.)
- **Para onde vai o link principal:**
