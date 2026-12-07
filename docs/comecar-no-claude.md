# Começar do zero no Claude

Para quem nunca usou o Claude nem o terminal. Siga na ordem: em uns 20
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

### 2. Instale o Python

1. Baixe em [python.org/downloads](https://www.python.org/downloads/).
2. Na primeira tela do instalador, **marque "Add python.exe to PATH"**. Sem
   isso, nada funciona. Depois clique em "Install Now".

### 3. Baixe o pacote

1. Abra [github.com/alessandrokatayama/youtube-agent-skill-br](https://github.com/alessandrokatayama/youtube-agent-skill-br).
2. Clique no botão verde **Code** e depois em **Download ZIP**.
3. Clique com o botão direito no arquivo baixado, **Extrair tudo**, e escolha
   uma pasta fácil, por exemplo `Documentos\youtube-agent-skill-br`.

### 4. Rode o instalador

Na pasta extraída, dê **dois cliques em `instalar.bat`** (no Mac, peça ao
Claude no passo 5 para rodar o `instalar.sh`). Ele instala o que falta e no
fim mostra "Tudo pronto". Se aparecer algum aviso, siga o que ele mesmo diz.

### 5. Ligue as skills no Claude

1. Abra o app do Claude e clique na aba **Code**, no alto da barra lateral.
2. Embaixo da caixa de mensagem, escolha o ambiente **Local** e, no botão de
   pasta, **Open folder…** → a pasta `youtube-agent-skill-br`.
3. Cole esta mensagem e envie:

   ```
   Instale as treze skills desta pasta (skills/yt-*) na minha pasta pessoal
   de skills do Claude, para eu usar em qualquer conversa. Depois rode o
   verificar.py e me diga se está tudo certo.
   ```

4. Se o Claude pedir permissão para copiar arquivos ou rodar comandos, leia e
   aprove. Quando ele terminar, feche e abra o app.

### 6. Crie o seu canal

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

### 7. Use no dia a dia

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
2. Baixe o pacote (passo 3 do caminho A) e extraia.
3. Dentro da pasta `skills`, clique com o botão direito em cada pasta que
   quiser usar (por exemplo `yt-roteiro`, `yt-titulo`, `yt-seo`, `yt-humano`)
   → **Compactar para arquivo ZIP**. Não renomeie as pastas.
4. No claude.ai, vá em **Personalizar → Skills**, clique em **+** →
   **Criar skill** → **Enviar uma skill** e envie cada ZIP. Ligue cada uma na
   lista.
5. Numa conversa, peça: "Faz o roteiro de um vídeo sobre bolo de cenoura".

O que não funciona por este caminho: ler números de canais, pautas do nicho,
painel e rotina, porque o Claude no navegador não acessa o YouTube nem o seu
computador.

---

## Deu problema?

- **"Python não encontrado"**: instale de novo marcando "Add python.exe to PATH".
- **A aba Code pede para assinar**: ela só existe nos planos pagos.
- **O Claude não acha as skills**: feche e abra o app depois do passo 5; digite
  `/yt` na caixa de mensagem para ver se elas aparecem.
- **Atualizar para a versão nova**: na aba Code, com a pasta aberta, peça
  "atualiza o pacote e reinstala as skills".
- **Qualquer outra coisa**: copie a mensagem de erro e cole na conversa. O
  Claude explica e resolve.
