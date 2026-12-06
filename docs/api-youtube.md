# API do YouTube — como autorizar (opcional)

O pacote inteiro funciona sem API. A API só tira o trabalho manual: em vez de
exportar o Studio à mão, o `youtube_api.py` lê o canal com OAuth. Ela é
**só leitura** no início; upload em rascunho é opt-in e nunca publica.

## O que ela lê, e o que custa

| comando | o que lê | custo da cota |
| --- | --- | --- |
| `videos` | vídeos do canal, com views, likes e duração | 1 unidade por chamada de lista |
| `video ID` | um vídeo, com estatísticas | 1 unidade |
| `comentarios ID` | comentários de um vídeo | 1 unidade |
| `analytics ID` | views, duração média e % média assistida | 1 unidade |

A cota padrão do Google Cloud é 10.000 unidades por dia. Nenhum comando aqui
faz busca (que custaria 100 unidades). O `upload-rascunho` usa a cota de
upload, separada, e só com `--confirmo`.

## Passo a passo (10 minutos, uma vez só)

1. Abra o [Google Cloud Console](https://console.cloud.google.com/) e crie um
   projeto (qualquer nome, ex.: `youtube-agent-br`).
2. No menu **APIs e serviços → Biblioteca**, ative:
   - **YouTube Data API v3**
   - **YouTube Analytics API** (só se quiser o `analytics`; sem ela, o resto funciona)
3. Em **APIs e serviços → Tela de consentimento OAuth**:
   - Tipo de usuário: **Externo**. Nome do app: o nome do seu canal, ou
     `youtube-agent-br`. Não precisa publicar o app nem passar por verificação
     do Google para uso próprio: em modo de teste, só a sua conta autoriza.
   - Em **Escopos**, adicione:
     - `https://www.googleapis.com/auth/youtube.readonly`
     - `https://www.googleapis.com/auth/yt-analytics.readonly`
     - `https://www.googleapis.com/auth/youtube.upload` (só se for usar o
       upload em rascunho; sem ele, o `auth` não pede esse escopo)
   - Em **Usuários de teste**, adicione a sua conta do Google.
4. Em **APIs e serviços → Credenciais → Criar credenciais → ID do cliente
   OAuth**: tipo de aplicativo **Aplicativo para computador**. Baixe o JSON.
5. Salve o JSON como `~/.claude/youtube-br/client_secrets.json` (ou aponte
   `YT_BR_CLIENT_SECRETS` para ele). **Nunca** coloque esse arquivo no
   repositório: ele tem o segredo do seu aplicativo.
6. Rode, na pasta `skills/yt-auditoria`:
   ```bash
   python3 youtube_api.py auth
   ```
   Abra a URL, autorize com a conta do canal e copie o código da barra de
   endereço (ele vem depois de `code=`). Depois:
   ```bash
   python3 youtube_api.py auth --code 4/0A...
   ```
   O token vai para `~/.claude/youtube-br/token.json` (ou `YT_BR_TOKEN`). Para
   pedir também o escopo de upload, use `auth --upload` nos dois comandos.
7. Teste: `python3 youtube_api.py videos --json`.

## Upload em rascunho

```bash
python3 youtube_api.py upload-rascunho video.mp4 --titulo "Título" --feito-para-criancas nao --confirmo
```

Sobe como **privado** (ou `--privacidade unlisted`). `--privacidade public`
é recusado pelo comando. Depois de subir, revise no Studio e mude a
privacidade quando quiser. A pergunta continua sendo: publica assim, ou muda?

## Revogar e problemas comuns

- Para revogar o acesso: [Permissões da conta Google](https://myaccount.google.com/permissions)
  → remova o aplicativo. O token local também pode ser apagado.
- `Sem credencial do YouTube`: falta o `client_secrets.json` ou o token. Refaça
  os passos 5 e 6.
- `403 quotaExceeded`: a cota diária acabou; espere o dia virar ou peça aumento
  no Google Cloud. O pacote volta sozinho a funcionar no modo sem API.
- `403 accessNotConfigured`: a API não foi ativada no projeto (passo 2).
- `access_denied` na autorização: a conta não está em **Usuários de teste**
  (passo 3), ou o app está em modo de teste e a conta é outra.
- O token expira e o script renova sozinho com o `refresh_token`; se a
  renovação falhar, rode o `auth` de novo.
