# Começar do zero no Claude

Para quem nunca usou o Claude nem o terminal. Siga na ordem: em uns 15
minutos você está conversando com o seu assistente de YouTube.

## Qual caminho escolher

| | App do Claude no computador (aba **Code**) | Claude no navegador (claude.ai) |
|---|---|---|
| Plano | pago: Pro ou acima | qualquer plano, até o grátis |
| Roteiro, título, thumbnail, descrição, capítulos, respostas | sim | sim |
| Ler os números de qualquer canal público, pautas do nicho, painel, rotina semanal | sim | não |
| Vários canais, cada um com a sua voz e histórico | sim | não (não guarda os canais de uma conversa para outra) |

**Recomendado: o app no computador.** O navegador serve para experimentar a
parte de escrita.

---

## Caminho A: app do Claude no computador (completo)

### 1. Assine um plano pago e baixe o app

1. Crie a conta em [claude.ai](https://claude.ai) e assine o plano **Pro** (ou
   acima). A aba Code, que roda as ferramentas, só existe nos planos pagos.
2. Baixe o app em [claude.com/download](https://claude.com/download), instale
   e entre com a sua conta.

### 2. Baixe e rode o instalador (um arquivo só)

1. Baixe o **[instalar.bat](https://github.com/alessandrokatayama/youtube-agent-skill-br/releases/latest/download/instalar.bat)**.
2. Dê **dois cliques** nele. Se o Windows mostrar "O Windows protegeu o
   computador", clique em **Mais informações** e depois em **Executar assim
   mesmo** (o aviso aparece para todo arquivo baixado da internet).
3. Espere a janela mostrar **PRONTO**. Na primeira vez leva alguns minutos.

Ele faz tudo sozinho:

- instala o Python, se o computador não tiver;
- baixa o pacote para a pasta `youtube-agent-skill-br` do seu usuário;
- instala o que as ferramentas usam para ler o YouTube e analisar thumbnails;
- coloca as 13 skills no Claude;
- confere tudo no fim.

Para atualizar no futuro, rode o mesmo `instalar.bat` de novo.

No Mac: baixe o pacote (botão verde **Code** → **Download ZIP** no
[GitHub](https://github.com/alessandrokatayama/youtube-agent-skill-br)),
extraia, abra a pasta na aba Code do Claude e peça "roda o instalar.sh e
instala as skills desta pasta".

### 3. Abra o Claude

1. Abra o app do Claude (se já estava aberto, feche e abra de novo) e clique
   na aba **Code**, no alto da barra lateral.
2. Embaixo da caixa de mensagem, escolha o ambiente **Local** e, no botão de
   pasta, **Open folder…** → uma pasta sua (pode ser a `Documentos`).

### 4. Crie o seu canal

Abra uma conversa nova na aba Code e fale normalmente:

```
Cria o meu canal bolo-da-bia, sobre receitas de bolo, @bolodabia
```

Depois, para o canal ter a sua cara:

```
Escreve o voz.md do bolo-da-bia. Estes são 3 vídeos parecidos com o que eu
quero: (cole os links)
```

Tem mais de um canal? Crie cada um do mesmo jeito. Para trocar: "agora vamos
trabalhar no canal X".

### 5. Use no dia a dia

Peça com as suas palavras, ou digite `/` para ver as skills:

| Você quer | Peça assim |
|---|---|
| Saber o que funciona no seu nicho | "O que explodiu em receitas de bolo no último mês?" |
| Estudar um canal de referência | "Audita o canal @canalexemplo" |
| Planejar a semana | "/yt-plano para o bolo-da-bia" |
| Roteiro | "Faz o roteiro de um vídeo sobre bolo de cenoura fofinho" |
| Título e thumbnail | "Me dá 5 títulos e a ideia da thumbnail" |
| Descrição e capítulos | "/yt-seo" e "/yt-capitulos" com a transcrição |
| Ver todos os seus canais | "Abre o painel dos meus canais" |

Nada é publicado sozinho: o Claude prepara, você revisa e publica no YouTube.

---

## Caminho B: Claude no navegador (só a parte de escrita)

1. Em [claude.ai](https://claude.ai), vá em **Configurações → Capacidades** e
   ligue **Execução de código e criação de arquivos**.
2. Na [página da versão mais nova](https://github.com/alessandrokatayama/youtube-agent-skill-br/releases/latest), baixe os ZIPs das skills que quiser
   usar (por exemplo `yt-roteiro.zip`, `yt-titulo.zip`, `yt-seo.zip`,
   `yt-humano.zip`). Não precisa abrir nem mudar nada neles.
3. No claude.ai, vá em **Personalizar → Skills**, clique em **+** →
   **Criar skill** → **Enviar uma skill** e envie cada ZIP. Ligue cada uma na
   lista.
4. Numa conversa, peça: "Faz o roteiro de um vídeo sobre bolo de cenoura".

O que não funciona por este caminho: ler números de canais, pautas do nicho,
painel e rotina, porque o Claude no navegador não acessa o YouTube nem o seu
computador.

---

## Deu problema?

- **O instalador não conseguiu instalar o Python**: ele abre a página do
  Python; instale marcando "Add python.exe to PATH" e rode o `instalar.bat` de novo.
- **A aba Code pede para assinar**: ela só existe nos planos pagos.
- **O Claude não acha as skills**: feche e abra o app; digite `/yt` na caixa
  de mensagem para ver se elas aparecem.
- **Atualizar para a versão nova**: rode o `instalar.bat` de novo.
- **Qualquer outra coisa**: copie a mensagem de erro e cole na conversa. O
  Claude explica e resolve.
