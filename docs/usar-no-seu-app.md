# Usar dentro do seu app (YouTube Agent SDK)

As treze skills rodam dentro do app que você está construindo, pelo
[Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview). O SDK
roda o mesmo agente do Claude Code no SEU servidor, com internet. Então tudo
funciona lá como funciona no seu computador: coleta pelo yt-dlp, pautas,
auditoria, painel, roteiro, títulos.

O arquivo que faz isso é `app/youtube_agent.py`. Ele já resolve a parte chata:
cada usuário do seu app tem a própria pasta, e um não enxerga o outro. E é
**multicanal**: cada usuário pode ter quantos canais quiser, cada um com nicho,
voz, histórico e conexão com o YouTube próprios.

## O que instalar no servidor

```bash
python -m pip install claude-agent-sdk yt-dlp pillow
```

E a chave da API do seu app na variável `ANTHROPIC_API_KEY` (pegue em
[console.anthropic.com](https://console.anthropic.com)). Quem paga o uso do
Claude é o seu app, não o usuário.

## Testar no terminal

```bash
python app/youtube_agent.py --usuario joao "Crie o canal cozinha-da-bia no nicho culinária"
python app/youtube_agent.py --usuario joao --canal cozinha-da-bia "Me dê 5 pautas"
python app/youtube_agent.py --usuario joao --canal cozinha-da-bia --sessao <id> "Agora o roteiro da primeira"
```

## As telas do app (sem gastar Claude)

Para desenhar a tela inicial, a lista de canais e o cadastro, o app chama os
scripts direto. É rápido e não custa nada da API do Claude:

```python
from youtube_agent import canais_do_usuario, criar_canal, painel_do_usuario

criar_canal("joao", "cozinha-da-bia", nicho="culinária", arroba="@cozinhadabia")
criar_canal("joao", "joao-games", nicho="games")

canais_do_usuario("joao")
# [{"nome": "cozinha-da-bia", "nicho": "culinaria", "arroba": "@cozinhadabia", "api": False, ...}, ...]

painel_do_usuario("joao")                   # um cartão por canal
painel_do_usuario("joao", atualizar=True)   # baixa os números públicos de novo (demora minutos)
```

Cada cartão do painel traz: `acao` (o que fazer agora naquele canal), `videos`,
`dias_desde_o_ultimo`, `atrasado`, `melhores` (os 3 vídeos acima do normal do
canal), `temas_pedidos` (dos comentários), `pautas` (o que explodiu no nicho),
`api` (se o canal está conectado ao YouTube) e `voz_preenchida`.

## A conversa de cada canal

```python
from youtube_agent import conversar

r = await conversar("joao", "Faça a auditoria", canal="cozinha-da-bia", limite_usd=1.0)
print(r["texto"])        # a resposta final
print(r["sessao"])       # guarde para continuar a conversa
print(r["custo_usd"])    # quanto essa mensagem custou

await conversar("joao", "Faça o roteiro do primeiro vídeo", canal="cozinha-da-bia", sessao=r["sessao"])

# mostrar o texto na tela enquanto o agente trabalha:
await conversar("joao", "...", canal="joao-games", ao_receber=lambda trecho: enviar_para_tela(trecho))
```

Com `canal=...`, a conversa fica presa àquele canal: o agente usa o nicho, a
voz e o histórico dele, e duas conversas do mesmo usuário em canais diferentes
podem rodar ao mesmo tempo sem uma trocar o canal da outra. Sem `canal`, o
agente pergunta qual canal quando o usuário tiver mais de um. Um canal que não
é daquele usuário devolve `erro: "canal_inexistente"`.

Tem também um servidor pronto de exemplo, `app/servidor_exemplo.py` (FastAPI),
com as rotas de canais, painel, conversa por canal e conexão com o YouTube.
Antes de usar, ligue nele o login do seu app: o id do usuário vem do login,
nunca do que o usuário digita.

## Onde ficam os dados de cada usuário

```
<base>/joao/youtube-br/                          painel, pautas do nicho
<base>/joao/youtube-br/canais/cozinha-da-bia/    nicho, voz, histórico, resultados, token.json
<base>/joao/youtube-br/canais/joao-games/        idem, separado
<base>/joao/trabalho/                            arquivos que ele enviou e o que o agente gerou
<base>/joao/sessoes.txt                          as conversas que são dele
```

A base padrão é `~/youtube-agent-usuarios`; troque com a variável
`YT_AGENT_BASE` ou com `base=...`.

## O que a guarda protege

Cada ferramenta que o agente quer usar passa por uma checagem antes:

- só lê e grava na pasta daquele usuário (e lê as skills do pacote);
- numa conversa presa a um canal, não troca o canal ativo das outras conversas;
- não conecta canal ao YouTube pela conversa (só o botão do app);
- nunca lê `token.json`, `client_secrets.json` nem as credenciais do servidor;
- nunca mostra as variáveis de ambiente, onde fica a sua `ANTHROPIC_API_KEY`;
- não alcança a pasta de outro usuário, nem a pasta pessoal do servidor;
- não retoma a conversa de outro usuário, mesmo que alguém troque o id da sessão;
- não abre endereços colados na conversa (WebFetch desligado);
- não envia vídeo ao YouTube, a não ser que o seu app libere para aquele usuário
  (`permitir_envio=True`), e mesmo assim só como rascunho.

**Isso é uma rede de proteção, não uma prisão.** O agente roda comandos no
servidor, e uma checagem de texto nunca pega todos os jeitos de escrever um
comando. Em produção, rode cada usuário num contêiner próprio (Docker, por
exemplo), só com a pasta dele montada e sem a chave da API dentro do contêiner.

## Botão "Conectar meu canal" (API do YouTube)

Conectar é opcional: sem isso o pacote já funciona com os dados públicos. Com a
conexão, o agente lê retenção e números do Studio de cada canal.

Cada canal tem a própria conexão. Uma pessoa com três canais conecta três
vezes, e na tela do Google escolhe qual canal está conectando.

1. No Google Cloud, crie o cliente OAuth do tipo **Aplicativo da Web** (não
   "computador") e cadastre o endereço de retorno do seu app, por exemplo
   `https://seuapp.com.br/youtube/volta`. Salve o JSON fora da pasta dos
   usuários e aponte `YT_BR_CLIENT_SECRETS` para ele. Esse arquivo é do seu
   app, um só para todos.
2. Defina `YT_AGENT_SEGREDO` com um texto aleatório de 32 caracteres ou mais.
3. No botão do canal:
   ```python
   url = conectar_canal_url("joao", "cozinha-da-bia", "https://seuapp.com.br/youtube/volta")
   # redirecione o usuário para url
   ```
4. Na rota de retorno (o Google manda `code` e `state`):
   ```python
   r = finalizar_conexao(state, code, "https://seuapp.com.br/youtube/volta")
   # r = {"usuario": "joao", "canal": "cozinha-da-bia", "conectado": True,
   #      "youtube": {"titulo": "...", "arroba": "@..."}, "avisos": [...]}
   ```
   Confira que `r["usuario"]` é o usuário logado. Mostre `r["avisos"]` na
   tela: eles dizem quando a pessoa escolheu o canal errado no Google, ou
   conectou o mesmo canal do YouTube em dois canais do app.

O `state` é assinado com o seu segredo e vence em 15 minutos: ninguém consegue
trocar o usuário ou o canal no meio do caminho. O token fica na pasta do canal
e o agente nunca lê o conteúdo dele; ele também não consegue rodar o `auth`
pela conversa, só o botão do app conecta.

O Google exige verificação do app para liberar o acesso ao YouTube a qualquer
pessoa; enquanto o app estiver em teste, só os e-mails cadastrados como
"usuários de teste" no Google Cloud conseguem conectar.

## Limites e custos

- `limite_usd`: para a conversa quando ela passar desse valor.
- `max_turnos`: quantos passos o agente pode dar numa mensagem (padrão 40).
- `modelo`: troque o modelo do Claude, se quiser um mais barato para tarefas simples.

## E dentro do próprio Claude?

- **Claude Code e app do Claude no computador:** instale como plugin (veja
  "Instalar" no README). Funciona tudo.
- **claude.ai no navegador:** envie cada pasta de `skills/` como .zip em
  Configurações. Funciona a parte de escrita e de análise de arquivos enviados;
  coleta no YouTube, pautas, painel e rotina não funcionam, porque o código lá
  roda sem internet e sem o computador da pessoa.
- **API do Claude com Skills:** dá para enviar as skills para a API, mas o
  contêiner também não tem internet. O seu servidor precisaria buscar os dados
  e entregar os arquivos. Para um app, o caminho deste documento é mais simples.
