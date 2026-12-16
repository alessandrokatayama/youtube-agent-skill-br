# O que mudou

As versões seguem o formato MAIOR.MENOR.CORREÇÃO: MENOR traz ferramenta ou skill
nova sem quebrar o que já funcionava; CORREÇÃO só conserta.

## 1.12.4 · 16 de dezembro de 2026

### Corrigido

- O yt-dlp deixou de trazer os inscritos dos canais, e o estudo do nicho
  passou a medir o tamanho de todos pela mediana de views. Isso subestima a
  concorrência: a "Marmita", com canais de 3 milhões de inscritos no topo,
  apareceu como concorrência baixa. Agora, quando o yt-dlp não traz o número,
  ele é lido do rótulo do cabeçalho da página pública do canal ("632 mil
  inscritos", "47,4 milhões de inscritos"), sem login. Conferido em sete
  canais reais, de 2 a 47 milhões de inscritos.

## 1.12.3 · 16 de dezembro de 2026

### Corrigido

- Um teste do `verificar.py` ainda esperava "aviso(s) acima" num computador
  sem canal; desde a 1.11.1 isso é INFO, não aviso. No Linux ele passava por
  acaso (outro aviso aparecia); no Windows falhava. Agora confere o INFO e o
  próximo passo. Os testes voltam a passar nos três sistemas.

## 1.12.2 · 8 de dezembro de 2026

### Corrigido

- A 1.12.1 pedia a página do YouTube em português para tudo, e nessa página o
  yt-dlp lê errado os números ("1,2 mi de visualizações" vira 1): o tamanho dos
  canais caiu para "~60 views/vídeo", todo canal virou pequeno e todo
  sub-nicho virou "concorrência baixa". Agora views e inscritos vêm sempre da
  leitura normal; a versão em português só é usada para conferir o idioma de
  um canal que parece estrangeiro (título traduzido para o inglês).

## 1.12.1 · 8 de dezembro de 2026

### Corrigido (primeiro teste real, culinária)

- O estudo pede ao YouTube os títulos em português: canal brasileiro com
  título traduzido para o inglês (comum em "air fryer") era lido como
  estrangeiro e o sub-nicho ficava sem medida.
- Quando não dá para medir, a leitura diz o motivo (canais em outro idioma ou
  dados que o YouTube não devolveu); a coluna mostra "-" em vez de "~-".
- A coluna de tamanho diz a unidade ("878 mil inscritos" ou "~39 mil
  views/vídeo"), porque o YouTube nem sempre mostra os inscritos.
- Horários: dia com menos de 4 vídeos aparece como "poucos vídeos, não conta"
  (o domingo com 1 vídeo e 23 vezes o normal); a hora sugerida também exige 4
  vídeos; a sugestão diz quanto rendeu e em quantos vídeos.

## 1.12.0 · 7 de dezembro de 2026

### Novo

- **Estudo do nicho** (`nicho.py estudo`, `yt nicho estudo`): demanda e
  concorrência (alta, média ou baixa) do nicho e de pelo menos cinco
  sub-nichos, com as métricas de cada um: views medianas no topo da busca,
  inscritos medianos dos canais do topo, parcela de canais pequenos, quanto
  três canais ocupam o topo, canais estrangeiros e um exemplo de canal pequeno
  que cresceu ali. Ordena pela melhor entrada para canal novo. `--sub` mede
  ideias do criador junto; assunto fora da lista ganha sub-nichos tirados dos
  títulos mais vistos. A régua fica em `regras.json` ("estudo_nicho").
- **Seis sub-nichos por nicho** no `nichos.json`, com termos de busca em
  português, nos 25 nichos.
- **Melhor dia e hora de publicar** (`nicho.py horarios`): lê a hora exata dos
  últimos vídeos longos dos concorrentes, em horário de Brasília, mostra dia e
  hora de cada um, em quais os vídeos renderam acima do normal do canal, e
  sugere dia, hora e um dia com menos disputa. Deixa de fora lives e vídeos da
  última semana.
- O painel mostra concorrência, melhores sub-nichos e o horário sugerido de
  cada canal; o `painel.py --json` (e o app) traz `concorrencia`, `demanda`,
  `subnichos` e `publicar`.
- `/yt-plano` usa o horário sugerido para canal novo, sem dado do Studio.

## 1.11.1 · 7 de dezembro de 2026

### Corrigido

- Primeira instalação sem canal não aparece mais como AVISO: o `verificar.py`
  mostra INFO e o próximo passo certo ("no Claude, peça: Cria o meu canal...").
  Dentro do `instalar.bat`, ele não mostra as dicas de PowerShell nem um
  próximo passo diferente do que o instalador mostra.

## 1.11.0 · 7 de dezembro de 2026

### Novo

- **Instalador único do Windows**: o `instalar.bat` sozinho faz tudo. Instala
  o Python se faltar (pelo winget, sem pedir senha de administrador), baixa ou
  atualiza o pacote (git, ou o ZIP do GitHub quando não há git), instala o
  yt-dlp e o Pillow, coloca as 13 skills na pasta de skills do Claude, cria o
  comando `yt` e roda a verificação. Baixe só ele, pela página de versões, e
  rode de novo para atualizar.
- **ZIPs prontos para o Claude no navegador** na página de versões, feitos pelo
  `empacotar.py`: ninguém precisa compactar pasta.
- `docs/comecar-no-claude.md` reescrito em cima do instalador único.

## 1.10.0 · 7 de dezembro de 2026

### Novo

- **API do YouTube multicanal**: um token por canal, na pasta do canal
  (`youtube_api.py auth --canal lia`). Todo comando aceita `--canal`; sem ele,
  vale o canal ativo. Depois de autorizar, o `canal.json` guarda o id e o nome
  do canal do YouTube, e o comando avisa quando o @ não bate ou quando aquela
  autorização já era de outro canal seu. `youtube_api.py conectados` mostra
  quais canais têm a API ligada. O token antigo (um só) continua valendo
  enquanto há um canal só.
- **Canal fixo por conversa (`YT_BR_CANAL`)**: vale mais que o canal ativo e
  impede que uma conversa troque o canal de outra.
- **App multicanal**: `conversar(..., canal=...)`, e funções para as telas do
  app sem gastar Claude: `canais_do_usuario`, `criar_canal`,
  `painel_do_usuario`. Botão "Conectar meu canal" com `conectar_canal_url` e
  `finalizar_conexao` (state assinado, vence em 15 minutos). O agente não
  conecta canal pela conversa.
- `painel.py --json` traz o cartão completo de cada canal (o que fazer, números,
  atraso, melhores vídeos, temas pedidos, pautas, API ligada); o painel.html
  mostra "API ligada" no canal conectado.
- `verificar.py` confere o token de cada canal.
- `servidor_exemplo.py` com rotas de canais, painel, conversa por canal e
  conexão com o YouTube.

## 1.9.0 · 7 de dezembro de 2026

### Novo

- **`app/youtube_agent.py` (YouTube Agent SDK)**: as treze skills dentro do app
  de outra pessoa, pelo Claude Agent SDK. Cada usuário do app tem a própria
  pasta de dados, o próprio token do YouTube e as próprias conversas. Uma guarda
  confere cada ferramenta antes do uso: não alcança a pasta de outro usuário,
  não lê credenciais, não mostra as variáveis de ambiente do servidor (onde fica
  a chave da API), não retoma conversa alheia e só envia rascunho ao YouTube
  quando o app libera. Testado com uma conversa real: as treze skills carregam.
- `app/servidor_exemplo.py`: servidor FastAPI de exemplo com `POST /conversar`.
- `docs/usar-no-seu-app.md`: passo a passo, segurança e o que funciona em cada
  lugar (Claude Code, claude.ai, API).

## 1.8.1 · 7 de dezembro de 2026

### Corrigido

- `verificar.py` sugere os comandos novos (`yt canal criar`, `yt painel`) em vez
  dos caminhos longos, confere se o comando `yt` está no PATH, e a dica do
  PowerShell diz para escrever o canal sem `@` no `yt`.

## 1.8.0 · 6 de dezembro de 2026

### Novo

- **`pautas.py` (`/yt-viral`, `yt pautas`)**: os vídeos que explodiram no nicho
  nos últimos 30 dias, pelo múltiplo sobre o normal do próprio canal, com a
  fórmula do título e o que se repete entre eles. Longos e Shorts separados;
  só canais em português. O resultado aparece no painel e entra no
  `/yt-plano`.
- **Comando único `yt`** (`yt.py`, `yt.bat`, `yt`): todas as ferramentas com
  verbos em português (`yt painel`, `yt pautas culinaria`, `yt gancho ...`), e
  `yt auditar CANAL`, que faz a auditoria pública completa (números,
  thumbnails e comentários) numa pasta só. O `@` é opcional.
- **Instalação com dois cliques**: `instalar.bat` (Windows) e `instalar.sh`
  (Mac e Linux) instalam o yt-dlp e o Pillow, criam o comando `yt` e rodam a
  verificação.
- **Rotina semanal** (`yt rotina instalar | rodar | remover | status`): agenda no
  Agendador de Tarefas do Windows ou no cron a coleta dos canais, os
  comentários, a conferência, as pautas do nicho e o painel. Grava
  `rotina.log`.

## 1.7.2 · 6 de dezembro de 2026

### Segurança, para todo mundo que usa o pacote

- `youtube_api.py` se recusa a gravar o token dentro de um repositório git e
  avisa se o `client_secrets.json` estiver dentro de um.
- `.gitignore` bloqueia credenciais (`token.json`, `client_secrets.json`) e os
  dados baixados de canais (`canal-publico.json`, `comentarios.json`,
  `acervo/`, `thumbs/`, `painel.html`), para ninguém subir isso num fork.
- `verificar.py` confere as credenciais da API: dentro de repositório é ERRO;
  legível por outros usuários do computador é AVISO, com o `chmod 600`.
- `docs/api-youtube.md` ganhou a seção "Segurança": cada pessoa autoriza o
  próprio canal, e credencial não se manda para ninguém.

## 1.7.1 · 6 de dezembro de 2026

### Corrigido (checagem geral)

- `youtube_api.py`: o token do Google é gravado só para o dono do arquivo
  (permissão 600). O `upload-rascunho` exige `--feito-para-criancas sim|nao`:
  antes marcava "não é para crianças" sozinho, o que é errado em canal
  infantil e tem punição. O `analytics` sem `--inicio` conta desde a publicação
  do vídeo, em vez de uma data fixa.
- `titulo.py`: palavra comum em caixa alta ("QUE", "OS", "NÃO") não conta mais
  como nome próprio; sigla curta (CLT, IA) continua contando.
- `thumb_imagem.py`: `YT_BR_SEM_OCR=1` desliga o OCR; o teste do caminho sem
  OCR falhava em máquina com o tesseract instalado.
- `painel.py --abrir` monta o endereço do arquivo certo também no Windows.
- `pyproject.toml`: o Pillow virou dependência opcional (`thumb`, `ocr`), como
  o README sempre disse.
- README: a "Letra miúda" e as perguntas frequentes falam do rascunho privado
  da API, que antes não existia.

## 1.7.0 · 6 de dezembro de 2026

### Novo

- **API do YouTube, opcional** (`youtube_api.py`, em `/yt-auditoria`): com
  OAuth do usuário, lê vídeos, estatísticas, comentários e retenção média
  (Analytics API). Só usa a biblioteca padrão, só leitura no início, e o
  upload em rascunho é opt-in (`--confirmo`), sempre privado ou não listado —
  `public` é recusado. Sem credencial, explica como criar em
  `docs/api-youtube.md` e o modo sem API continua valendo.
- **`responder.py` (`/yt-resposta`)**: separa os comentários nas cinco pilhas
  da skill (perguntas, correções, elogios, isca/ataque, golpe/spam), com as
  mesmas regras do `comentarios.py`, e diz qual comentário fixar.
- **`plano.py` (`/yt-plano`)**: valida o plano da semana em JSON — horas
  somadas contra as horas que o criador tem, UM âncora, âncora e barato em
  formatos diferentes, no máximo 3 longos, e avisa quando faltam os 3 Shorts
  do âncora. Exemplo válido em `exemplo_plano.json`.
- **`thumb_imagem.py` (`/yt-titulo`)**: legibilidade do texto da thumbnail no
  tamanho do feed — com OCR (tesseract + pytesseract, opcionais) mede a altura
  da letra; sem OCR, diz isso e dá só a heurística de contraste. Rosto e
  emoção são checklist manual, e sugere 3 variações de texto.
- **Segundo canal fictício em `exemplos/financas/`**: finanças, em queda
  (52 mil → 7,1 mil views), com publi identificada (`#publi` na primeira
  linha) e o `painel.html` esperado dos dois canais de exemplo.
- **`docs/operacao.md`**: a cadência semanal e mensal, quando reexportar o
  Studio, quando recalibrar e como lançar uma versão.
- **Benchmark mensal** (`.github/workflows/calibragem-mensal.yml`): todo dia 1,
  roda `calibrar.py medir` no acervo-semente e falha se a AUC dentro-do-canal
  ficar abaixo de 0,55 com 60 vídeos ou mais. Com a semente (12 ganchos), o
  veredito é "SEMENTE — sem veredito", de propósito.

### Corrigido

- **A regra de qual canal existe numa cópia só**: `skills/yt-canais/qual-canal.md`.
  As 12 skills apontam para ele (o bloco era byte a byte igual nas 12), e um
  teste falha se o texto voltar a ser copiado.
- **Endurecimento**: `thumb.py` só baixa id de vídeo válido
  (`^[A-Za-z0-9_-]{6,20}$`); `canais.py` recusa `YT_BR_DIR` relativo e volta o
  padrão com aviso; `painel.py` já escapava todo dado de canal no HTML, e
  agora há um teste de regressão provando isso.
- **`calibragem-todos.json`** (`skills/yt-roteiro/`): a medição geral
  documentada (61 vídeos, 5 canais, AUC 0,60) e três nichos a medir
  (culinária, finanças, educação), sem número inventado.
- **`pyproject.toml` + ruff no CI**: lint com `ruff check` (regras E4/E7/E9/F,
  menos E741, que o pacote usa de propósito para "linha"), e `pytest` e
  `pillow` pinados nos workflows.

## 1.6.0 · 6 de dezembro de 2026

### Novo

- **Calibragem automática por nicho** (`calibrar.py nicho` e `calibrar.py
  todos`): acha pela busca do YouTube os canais brasileiros de cada nicho (pelos
  termos de busca do `nichos.json`), descarta Shorts e canais que não estão em
  português, coleta, mede e grava as faixas. O `todos` passa pelos 25 nichos,
  pode parar e continuar, e grava `calibragem-todos.json`; o `embutir` põe no
  pacote as faixas de cada nicho com 60 vídeos e AUC de 0,75. As faixas do
  nicho que vêm no pacote valem antes da medição geral.
- **`painel.py` (`/yt-canais`)**: uma página no seu computador com todos os
  seus canais: nicho, vídeos, medianas, último vídeo, tendência, alcance ou
  conteúdo, se a nota acerta, melhores e piores vídeos, temas pedidos, cuidados
  do nicho e "o que fazer agora". `--atualizar` baixa os dados públicos de cada
  canal antes.
- **Seis nichos novos**: crimes reais, cortes de podcast, agro, desenvolvimento
  pessoal, relacionamentos e esoterismo (Astrologia, tarô e esoterismo), cada um com os cuidados de
  plataforma e de lei. São 25 nichos.
- **Só português do Brasil**: o pacote declara isso; o `calibrar.py` descarta
  canal que não é em português, e o `resultado.py` e o `comentarios.py` avisam
  quando os títulos ou os comentários não parecem português.
- **README com "Do zero ao primeiro vídeo" e "Toda semana"**.

## 1.5.1 · 5 de dezembro de 2026

### Corrigido (primeiro teste com comentários reais: 636 comentários de 13 vídeos)

- `comentarios.py`, temas pedidos: acha o assunto mesmo em minúscula ("faça a
  história de cracatoa"), não confunde quem pede com o tema ("Eu André Luis
  queria saber..."), marca o tema que o canal já fez (inclusive com erro de
  digitação, "Galviston") e não lê "faz parte", "conta a história de um jeito
  bonito" ou "usar IA pra fazer vídeos" como pedido.
- Correções: só fato corrigido ("na verdade foi em 1755", "você errou o ano"),
  não opinião com a palavra "erro".
- Novo bloco **CITADOS SEM PEDIR**: o caso que o público conta ("aqui na Cidade
  de Caragua houve uma tragédia", "a catástrofe de halifax"), pauta em
  potencial.
- Golpes: oferta de "parceria" em inglês ("Do you have a business contact?")
  conta como spam.

## 1.5.0 · 5 de dezembro de 2026

### Novo

- **`comentarios.py` (`/yt-plano`)**: baixa pelo yt-dlp os comentários dos vídeos
  recentes (ou lê um .json, .txt ou .csv) e separa os temas pedidos ("faz sobre
  Chernobyl", contados por assunto), as perguntas que se repetem, as correções
  ("na verdade foi em 1755") e os golpes, inclusive perfil com o nome do canal.
  Com `--canal`, grava `comentarios.md` na pasta do canal.
- **`conferir.py` (`/yt-auditoria`)**: a nota do gancho e do título, gravadas no
  `historico.md`, contra o resultado aos 7 e aos 28 dias. Diz vídeo a vídeo se a
  faixa acertou, a correlação da nota com o resultado no canal e o que falta no
  histórico. Com 12 vídeos e a nota separando bem, `--gravar-faixas` grava
  faixas de gancho próprias do canal, que passam na frente das do nicho.
- **Dublagem automática e outros idiomas** no `regras.md`: como ligar,
  revisar e desligar, o que não é dublado, título e descrição traduzidos,
  quando vale e quando atrapalha. Entrou no `/yt-seo` (título e descrição em
  inglês e espanhol) e no `/yt-auditoria` (views de vários idiomas).

### Mudou

- O `historico.md` ganhou `nota_gancho` e `nota_titulo`, gravadas pelo
  `/yt-roteiro` e pelo `/yt-titulo` no "publica".

## 1.4.1 · 5 de dezembro de 2026

### Corrigido

- `thumb.py`: as legendas da folha saíam com os acentos quebrados ("TRAG�DIA"),
  porque a fonte embutida do Pillow não tem letra acentuada. Agora usa a fonte do
  sistema (Arial, DejaVu ou Helvetica) e, sem nenhuma, tira os acentos. Título de
  série mostra a promessa, não o nome da série, na folha e na lista de pares.
- `verificar.py`: com aviso na lista, diz "Tudo pronto. 1 aviso(s) acima", em vez
  de só "Tudo pronto".

## 1.4.0 · 5 de dezembro de 2026

### Novo

- **`thumb.py` (`/yt-titulo`)**: reduz as thumbnails ao tamanho do feed, grava
  uma folha com todas lado a lado, aponta as escuras, as sem contraste e as mais
  carregadas que o resto do canal, e lista os pares mais parecidos (composição,
  estrutura e cor, com corte relativo ao próprio canal). Com `--json
  canal-publico.json --baixar`, baixa as thumbnails do canal e mostra as views
  de cada uma. Precisa do Pillow; é a única ferramenta com dependência.
- **`verificar.py`**, na raiz: confere o Python, o yt-dlp, o Pillow, a pasta dos
  canais, o canal ativo e o nicho, a data de revisão das regras e se a pasta está
  ligada ao GitHub. No Windows, lembra das aspas no @ do PowerShell.
- **Traços do título** no `resultado.py`: número, tempo curto, superlativo,
  revelação, pergunta, "você" e prefixo de série, com contra sem, quando há 3
  vídeos ou mais de cada lado.
- **Aviso de regras vencidas**: quando `regras.json` ou `nichos.json` passam da
  data de revisão, o `gancho.py`, o `titulo.py`, o `descricao.py`, o
  `resultado.py` e o `canais.py nicho` avisam (no stderr, sem sujar a saída em
  JSON).

### Mudou

- Títulos de série ("A TRAGÉDIA DE POMPEIA: a cidade que...") são classificados
  pela promessa, depois dos dois-pontos.

## 1.3.0 · 5 de dezembro de 2026

Correções do primeiro teste real: a auditoria de um canal público de
narrativas históricas.

### Novo

- **Auditoria de canal público** (`resultado.py --coletar "@canal"`): baixa pelo
  yt-dlp a lista pública de vídeos e Shorts, com data, curtidas e comentários,
  grava `canal-publico.json` e analisa. O `resultado.py` também lê o JSON do
  yt-dlp direto.
- **Três leituras do canal** no `resultado.py`, com dados públicos ou do Studio:
  ALCANCE OU CONTEÚDO (curtidas por mil visualizações nos vídeos fortes contra
  os fracos), TENDÊNCIA (os primeiros vídeos contra os mais recentes, sem os de
  menos de 14 dias) e CONSTÂNCIA (intervalo típico, buracos e atraso).
- **Fórmula 22, A Cena**: o espectador dentro do momento, em segunda pessoa, e o
  que ele ainda não sabe. 11 de 15 aberturas do canal testado ficavam "sem
  fórmula". Entrou nas sugestões dos nichos de ciência e história, notícias,
  entretenimento, esporte e viagem.

### Corrigido

- `titulo.py`: o prefixo de série em maiúsculas ("A TRAGÉDIA DE POMPEIA: ...")
  conta como marca, não como grito. O aviso do celular deixou de aparecer em
  todo título longo: agora só avisa quando o assunto (ou, num título de série, a
  promessa depois dos dois-pontos) fica cortado.
- `resultado.py`: "sem fórmula reconhecida" não ganha mais veredito, e uma
  fórmula que cobre quase o canal inteiro aparece como "é quase o canal
  inteiro", em vez de "FUNCIONA AQUI".
- `/yt-auditoria` olha as thumbnails também como conjunto (imagens repetidas
  parecem o mesmo vídeo no feed).

## 1.2.0 · 5 de dezembro de 2026

### Novo: funciona em qualquer nicho

- **O nicho virou configuração do canal.** `canais.py criar --nicho "receitas
  de bolo"` acha o nicho pelas palavras do usuário e guarda o assunto;
  `canais.py definir` muda depois, `canais.py nichos` lista os conhecidos e
  `canais.py nicho` mostra o que vale para o canal.
- **`nichos.json`**: 19 nichos (culinária, finanças, saúde e fitness, beleza,
  games, educação, tecnologia, viagem, esporte, entretenimento, notícias,
  infantil, negócios, religião, pets, casa, carros, música e ciência), cada um
  com os cuidados de plataforma e de lei daquele assunto, o que conta como
  prova, formatos e fórmulas de gancho que costumam combinar. Assunto fora da
  lista vira `outro`, com as regras gerais. Toda skill lê o nicho do canal.
- **Faixas do gancho por nicho.** `calibrar.py medir --gravar --nicho X` guarda
  as faixas em `~/.claude/youtube-br/calibragem/X.json`, fora do pacote, e o
  `gancho.py --canal` e o `batidas.py --canal` passam a usar as do nicho do
  canal. Sem calibragem, valem as do pacote, e a saída diz qual valeu.
- **63 exemplos de gancho em nichos variados**, três por fórmula, e regex sem
  palavras que só existem em canal sobre YouTube. O exemplo principal de cada
  fórmula não fala mais de crescer no YouTube.
- **Exemplos de culinária** na pasta `exemplos/` e no README, no lugar do canal
  sobre crescimento no YouTube.

### Mudou

- O tipo de canal `nicho` passou a se chamar `tematico`, para não confundir com
  o assunto. Canais criados antes continuam funcionando.
- `calibrar.py --gravar` agora pede o `--nicho`.

## 1.1.2 · 5 de dezembro de 2026

### Atualizado: políticas do YouTube

Revisão das políticas do YouTube em vigor em dezembro de 2026, com as fontes no
fim do `regras.md`.

- **Monetização:** as regras novas do Programa de Parcerias a partir de 1º de
  fevereiro de 2027, para quem vai entrar e para quem já está dentro (receita de
  Shorts), e o prazo de 31 de janeiro de 2027 para aceitar os termos novos.
- **Conteúdo inautêntico** (esclarecimento de julho de 2026): vídeos em molde
  repetido, vídeos feitos para chocar e persona de IA como especialista em saúde,
  direito, finanças ou política deixam o canal sem monetização. Entrou no
  `/yt-canais` (persona e nicho), `/yt-plano`, `/yt-viral`, `/yt-roteiro` e
  `/yt-auditoria`.
- **Conteúdo de marca:** a política nova do YouTube, que detecta publi não
  declarada, e as categorias proibidas e restritas. Entrou no `/yt-roteiro` e no
  `/yt-auditoria`.
- **Conteúdo feito com IA:** o que precisa e o que não precisa declarar
  (roteiro, título e thumbnail feitos com IA não precisam) e a detecção
  automática desde maio de 2026.
- **Spam:** clickbait enganoso pode tirar o vídeo do ar (`/yt-titulo`); pedir
  inscrição é permitido, dar recompensa em troca não é (`/yt-resposta`,
  `/yt-humano`).

## 1.1.1 · 5 de dezembro de 2026

### Corrigido

- Os testes automáticos rodam só nos envios para o ramo principal, e um envio
  novo cancela a bateria antiga. A criação de uma versão disparava uma bateria
  repetida.
- O macOS virou um teste separado e opcional (`testes-macos.yml`), que roda a
  cada envio e toda segunda-feira. Quando o GitHub fica sem máquina macOS
  gratuita, o projeto não é mais marcado como quebrado. Linux e Windows
  continuam obrigatórios.

## 1.1.0 · 2 de dezembro de 2026

### Novo

- **`resultado.py` (`/yt-auditoria`)**: lê a exportação de conteúdo do YouTube
  Studio (em português ou em inglês, `.csv` ou o `.zip` inteiro) e mostra quais
  fórmulas de título e de gancho funcionam no próprio canal, com Shorts e longos
  separados, CTR e porcentagem assistida. Grava `resultados.md` na pasta do
  canal, e o `/yt-titulo` passa a ler.
- **Pasta `exemplos/`**: um canal fictício completo (roteiro, gravação,
  retenção, descrição, exportação do Studio e histórico) para testar todas as
  ferramentas sem arquivo próprio. Todo exemplo roda nos testes automáticos.
- **"Comece aqui em 5 minutos"** no README.
- **Formato padrão do `historico.md`**, que o `/yt-roteiro` e o `/yt-titulo`
  gravam e o `resultado.py` lê.
- `CHANGELOG.md`, `CONTRIBUTING.md` e modelos de issue em português.

### Corrigido

- `retencao.py`: uma queda que ocupa várias amostras seguidas (uma leitura de
  patrocínio, por exemplo) agora aparece como um penhasco só, com a perda somada,
  em vez de três. A abertura deixou de aparecer como penhasco, porque já é o
  vazamento do gancho.
- `trechos.py`: leitura de patrocínio não é mais proposta como Short, e nenhum
  trecho começa com troca de assunto ("agora vamos para...").

## 1.0.0 · 1º de dezembro de 2026

Primeira versão: adaptação para o Brasil do
[youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill) de
Jake Schincariol.

- 13 skills em português, com vários canais (`/yt-canais`) e humanizador
  (`/yt-humano`).
- 21 fórmulas de gancho reescritas em português.
- Ferramentas: `gancho.py`, `batidas.py`, `calibrar.py`, `titulo.py`,
  `cortes.py`, `capitulos.py` (com `--validar`), `retencao.py`, `trechos.py`,
  `swipe.py`, `descricao.py`, `canais.py`, `humanizar.py` e `detectar.py`.
- Regras de plataforma e de publicidade (guia do CONAR) num lugar só, com data
  de revisão.
- Primeira calibragem brasileira da nota do gancho: 61 vídeos de 5 canais.
- Correção de dez erros do original com texto e arquivos em português.
