# Usar dentro do seu app (YouTube Agent SDK)

As treze skills rodam dentro do app que você está construindo, pelo
[Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview). O SDK
roda o mesmo agente do Claude Code no SEU servidor, com internet. Então tudo
funciona lá como funciona no seu computador: coleta pelo yt-dlp, pautas,
auditoria, painel, roteiro, títulos.

O arquivo que faz isso é `app/youtube_agent.py`. Ele já resolve a parte chata:
cada usuário do seu app tem a própria pasta e as próprias credenciais, e um não
enxerga o outro.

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
python app/youtube_agent.py --usuario joao --sessao <id que apareceu> "Agora me dê 5 pautas"
```

## Usar no código do app

```python
import sys
sys.path.insert(0, "caminho/do/youtube-agent-skill-br/app")
from youtube_agent import conversar

resposta = await conversar("joao", "Audite o canal @canalexemplo", limite_usd=1.0)
print(resposta["texto"])      # a resposta final
print(resposta["sessao"])     # guarde para continuar a conversa
print(resposta["custo_usd"])  # quanto essa mensagem custou

# próxima mensagem, mesma conversa:
await conversar("joao", "Faça o roteiro do primeiro vídeo", sessao=resposta["sessao"])

# mostrar o texto na tela enquanto o agente trabalha:
await conversar("joao", "...", ao_receber=lambda trecho: enviar_para_tela(trecho))
```

Tem também um servidor pronto de exemplo, `app/servidor_exemplo.py` (FastAPI),
com a rota `POST /conversar`. Antes de usar, ligue nele o login do seu app: o
id do usuário vem do login, nunca do que o usuário digita.

## Onde ficam os dados de cada usuário

```
<base>/joao/youtube-br/   canais, voz, histórico, resultados, painel.html
<base>/joao/trabalho/     arquivos que ele enviou e o que o agente gerou
<base>/joao/sessoes.txt   as conversas que são dele
```

A base padrão é `~/youtube-agent-usuarios`; troque com a variável
`YT_AGENT_BASE` ou com `base=...`.

## O que a guarda protege

Cada ferramenta que o agente quer usar passa por uma checagem antes:

- só lê e grava na pasta daquele usuário (e lê as skills do pacote);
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

## Conectar o canal do usuário (API do YouTube)

O `client_secrets.json` é do seu app: um só, criado no Google Cloud com o nome
do seu app, e fica fora da pasta dos usuários (aponte com
`YT_BR_CLIENT_SECRETS`). O `token.json` é de cada usuário e fica na pasta dele.
O jeito de conectar pela tela do seu app (botão "Conectar meu canal") é o fluxo
OAuth web do Google; o `youtube_api.py login` abre o navegador do computador
onde roda, então serve para teste, não para o servidor. Detalhes em
[api-youtube.md](api-youtube.md).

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
