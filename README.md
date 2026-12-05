# YouTube Agent Skill BR: skills de YouTube para o Claude, em português

[![Testes](https://github.com/alessandrokatayama/youtube-agent-skill-br/actions/workflows/testes.yml/badge.svg)](https://github.com/alessandrokatayama/youtube-agent-skill-br/actions/workflows/testes.yml)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green.svg)](LICENSE)
![Idioma: português do Brasil](https://img.shields.io/badge/idioma-pt--BR-009c3b.svg)

**Um agente de IA para YouTube que roda no Claude e no Claude Code, feito para
o Brasil.** São treze skills que escrevem roteiro, revisam título e thumbnail
como um par, transformam a transcrição numa lista de cortes, leem a retenção
exportada do Studio, acham os Shorts dentro do vídeo longo, escrevem capítulos
que aparecem de verdade, conferem a descrição e a identificação de publi,
respondem comentários, planejam a semana e tiram a "cara de ChatGPT" do texto.
Funciona com um ou vários canais ao mesmo tempo.

Grátis, licença MIT, sem cadastro, sem chave de API, nada para conectar. E
nada é publicado sem você.

**Para quem é:** criador de conteúdo, editor, agência, empresa com canal,
canal temático ou de fã, e quem cria personagem ou apresentador virtual com IA.

## Comece aqui em 5 minutos

Não precisa de canal, de arquivo nem de cadastro. A pasta [`exemplos/`](exemplos/)
tem um canal fictício completo: o roteiro, a gravação, a retenção, a descrição e
a exportação do Studio. Baixe o repositório e rode, da pasta dele:

```bash
python3 skills/yt-roteiro/gancho.py exemplos/ganchos.txt
python3 skills/yt-roteiro/batidas.py exemplos/roteiro.txt --alvo 2:30
python3 skills/yt-retencao/retencao.py exemplos/retencao.csv --transcricao exemplos/video.srt
python3 skills/yt-auditoria/resultado.py exemplos/studio-conteudo.csv --historico exemplos/historico.md
```

Em um minuto você vê o gancho vencedor de cinco opções, os erros de um roteiro
antes de gravar, o segundo exato em que o público saiu do vídeo e quais fórmulas
de título funcionam no canal. Os outros exemplos e o que cada um deve mostrar
estão em [`exemplos/README.md`](exemplos/README.md). No Windows, use `python` no
lugar de `python3`.

Gostou? Instale (abaixo) e troque os exemplos pelos seus arquivos.

## O que ele faz

Uma das skills escreve o roteiro a partir de 21 fórmulas de gancho e dá nota ao
gancho antes de você gastar um take. Uma revisa o título e o texto da thumbnail
como uma unidade, porque escrever os dois separados é o motivo de metade da
superfície de clique dizer a mesma coisa duas vezes. Uma lê a exportação de
retenção do Studio e diz o segundo exato em que as pessoas saíram e o que você
estava falando naquela hora. Uma transforma a transcrição numa lista de cortes.
Uma acha os Shorts que já estão escondidos no vídeo longo. Uma vai atrás do que
está funcionando no seu nicho e ranqueia pelo quanto cada vídeo superou o
próprio canal, não pelo tamanho do canal.

**Nada é publicado até você publicar.** Estas skills escrevem. Você sobe o
vídeo.

Esta é uma adaptação para o Brasil do
[youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill),
de Jake Schincariol, no mesmo formato do
[instagram-agent-skill-br](https://github.com/alessandrokatayama/instagram-agent-skill-br).
Veja [o que mudou](#o-que-mudou-em-relação-ao-original).

## Instalar

Cole isto no Claude:

```
https://github.com/alessandrokatayama/youtube-agent-skill-br

Instala essas skills e confirma que o /yt-roteiro funciona.
```

Ou faça você mesmo, no Claude Code:

```bash
git clone https://github.com/alessandrokatayama/youtube-agent-skill-br.git
cp -r youtube-agent-skill-br/skills/yt-* ~/.claude/skills/
```

Ou como plugin:

```
/plugin marketplace add alessandrokatayama/youtube-agent-skill-br
/plugin install youtube-agent-br
```

Para usar só num projeto, copie as mesmas pastas para `.claude/skills/` do seu
repositório. Sem Claude Code? Cole qualquer `SKILL.md` no começo de uma
conversa e ele funciona como um modo. Você perde as ferramentas em Python, que
são boa parte da graça do `/yt-roteiro`, do `/yt-retencao` e do `/yt-edicao`,
mas o resto funciona.

Os comandos têm nomes em português, diferentes dos do original, então os dois
pacotes podem ficar instalados juntos.

Depois crie seu canal com o `/yt-canais` ("cria o canal @meucanal") e gaste dez
minutos no `voz.md` dele, ou mande ao Claude três vídeos do canal e diga
"escreve o voz.md desse canal a partir disso". Toda skill lê esse arquivo. No
YouTube ele importa mais do que em qualquer outro lugar, porque alguém precisa
falar as palavras em voz alta.

## As treze skills

| comando | o que faz |
| --- | --- |
| `/yt-canais` | Vários canais no mesmo pacote: uma pasta por canal com voz, swipe file, histórico e plano separados, o canal em uso e a skill de persona de cada um. |
| `/yt-roteiro` | Uma ideia vira roteiro. Cinco ganchos a partir de [21 fórmulas](skills/yt-roteiro/ganchos.json), com nota, o roteiro falado com o que está na tela em cada batida, e o mapa de batidas cronometrado antes de gravar. |
| `/yt-titulo` | Título e thumbnail como um par, revisados para corte, repetição, palavra vaga e isca. |
| `/yt-edicao` | A transcrição vira lista de cortes: silêncio, enchimento ("é...", "tipo", "né"), frase recomeçada, com minutagem. |
| `/yt-resposta` | Os comentários separados em cinco pilhas (inclusive golpe), as respostas na sua voz e qual fixar. |
| `/yt-plano` | Uma semana que cabe nas horas que você tem, no horário de Brasília. Um âncora, um barato, três Shorts. |
| `/yt-viral` | O que funciona no seu nicho, ranqueado pelo múltiplo sobre a mediana de cada canal, com Shorts e longos separados. |
| `/yt-retencao` | A retenção exportada do Studio lida direito: vazamento do gancho, penhascos, deslize e o que mudar. |
| `/yt-shorts` | Os Shorts que já estão dentro do vídeo longo, achados por script na transcrição, com uma primeira frase nova para cada um. |
| `/yt-seo` | A descrição, as tags que valem a pena, as três buscas que o vídeo deveria ganhar e a identificação de publi antes do "...mais". |
| `/yt-capitulos` | Capítulos a partir da transcrição, conferidos pelas regras do YouTube para aparecerem. Também confere um bloco já escrito. |
| `/yt-auditoria` | O canal inteiro, terminando em UMA correção em vez de vinte. Lê a exportação do Studio e mostra quais fórmulas de título e de gancho funcionam no seu próprio canal. |
| `/yt-humano` | O humanizador. Tira travessão, clichê de IA, tradução literal e "se inscreve e ativa o sininho", e dá nota. |

## Vários canais

Quem cuida de mais de um canal não pode ter um voz.md só: o tom do canal
pessoal vaza para o da marca e o swipe file de culinária manda título para o
canal de tecnologia. Cada canal tem a sua pasta:

```
~/.claude/youtube-br/
    ativo                 o canal em uso
    canais/
        lia/              canal.json  voz.md  swipe.md  historico.md  plano.md
        cozinha-da-bia/   canal.json  voz.md  plano.md
```

```bash
python3 canais.py criar lia --arroba @liaexplica --tipo persona --persona lia-persona
python3 canais.py criar cozinha-da-bia --arroba @cozinhadabia --tipo marca
python3 canais.py usar cozinha-da-bia
python3 canais.py listar
```

Os canais acima são exemplos inventados para mostrar a saída.

Toda skill segue a mesma regra: usa o canal que você disser ("faz um roteiro
pro canal da Bia"), senão o ativo, senão pergunta, e diz na primeira linha da
resposta para qual canal está escrevendo. Nada de um canal entra no trabalho de
outro. Um canal do tipo **persona** aponta para uma skill de persona, cujas
regras valem por cima do pacote, e as skills nunca inventam vivência para o
personagem nem escondem que ele é feito com IA.

Quem já usava o pacote original roda `canais.py importar <canal>`, que copia o
`~/.claude/youtube/voice.md` para a pasta do canal sem mexer no original.

## As ferramentas que rodam de verdade

Python 3 sem dependências, sem internet (só o `calibrar.py coletar` usa a
internet, pelo yt-dlp), nada enviado. Rodam na sua máquina, no seu texto.

```bash
python3 skills/yt-roteiro/gancho.py ganchos.txt                     # painel de cinco critérios do gancho
python3 skills/yt-roteiro/batidas.py roteiro.txt --alvo 10:00       # cronometra o roteiro antes de gravar
python3 skills/yt-roteiro/calibrar.py medir --pasta acervo          # mede a nota do gancho no seu nicho
python3 skills/yt-shorts/trechos.py video.srt                       # os trechos que funcionam como Short
python3 skills/yt-auditoria/resultado.py "Dados da tabela.csv"      # o que funciona no seu próprio canal
python3 skills/yt-titulo/titulo.py --titulo "..." --thumb "..."     # título e thumbnail como um par
python3 skills/yt-edicao/cortes.py transcricao.srt                  # lista de cortes
python3 skills/yt-capitulos/capitulos.py transcricao.srt            # capítulos que valem
python3 skills/yt-retencao/retencao.py retencao.csv --duracao 10:35 # onde saíram, e por quê
python3 skills/yt-viral/swipe.py canal1.json canal2.json --min 2    # destaques pelo múltiplo do próprio canal
python3 skills/yt-seo/descricao.py descricao.txt --busca "..."      # descrição, busca e publi
```

E o humanizador (`humanizar.py` e `detectar.py`), o mesmo do pacote de
Instagram com um bloco novo de vícios de canal.

### O gancho

```
  Seus primeiros 30 segundos são o motivo de ninguém terminar os seus vídeos. Não é o assunto.
  ------------------------------------------------------------------------
    CONCRETO      56  ###########
    DIREÇÃO       96  ###################
    EM JOGO       62  ############
    CURIOSIDADE   58  ###########
    TAMANHO      100  ####################
    NOTA          67  FORTE
    fórmula      O Erro  (3 padrão(ões) encontrado(s))
    mais fraco   CONCRETO - troque um adjetivo por um número, um nome ou uma data

  Fala galera, beleza? Hoje eu vou falar sobre produtividade, então se inscreve no canal.
    ...
    NOTA           0  FRACO
    alerta       Saudação ou abertura de canal. O espectador clicou no título, não no cumprimento.
    alerta       Pedido de inscrição no gancho. Ainda não foi merecido, e é a causa mais comum do penhasco dos 30s.
```

### O roteiro, cronometrado

Uma batida por parágrafo, `[NA TELA: ...]` em cada uma e `[PUBLI]` na leitura
de patrocínio. O `batidas.py` usa a velocidade de fala do canal:

```
  MAPA DE BATIDAS  ·  6 batidas  ·  150 ppm  ·  ~1:04

    0:00 - 0:06   #1     15 pal  tela x1  Fala galera, sejam bem-vindos ao canal! Antes de com
    0:06 - 0:13   #2     17 pal  tela x0  Seus primeiros 30 segundos são o motivo de ninguém t
    0:24 - 0:37   #4     32 pal  tela x0 [PUBLI]  Esse vídeo tem o oferecimento da Marca X, que faz o
    ...
  ATENÇÃO  GANCHO    primeira batida em ~6s, nota 0 FRACO (O Aviso). Rode o gancho.py com outras opções
  ERRO     VIRADA    nos primeiros 45s: Saudação ou abertura de canal.
  ATENÇÃO  TELA      batida(s) sem [NA TELA: ...]: 2, 4, 6 - rosto falando sem nada para olhar é podcast
  OK       PUBLI     identificada nos primeiros 30s
  ATENÇÃO  FECHO     3 pedidos no fim (inscrição, like, comentário) - escolha um
```

### Os Shorts dentro do vídeo

O `trechos.py` lê a transcrição (pontuada pelo Whisper ou sem pontuação, da
legenda automática), propõe trechos de 20 a 55 segundos que abrem num
pensamento completo, têm uma virada e fecham numa frase, e não atravessam troca
de assunto. A primeira frase de cada um leva a nota do `gancho.py`:

```
  #1  0:08 - 0:30  (22s)  nota 65  · primeira frase com nota 67, tem virada, termina numa frase
      abre:  "Seus primeiros 30 segundos são o motivo de ninguém terminar os seus vídeos."
      fecha: "Apaguei a vinheta e a retenção dos 30 segundos subiu de 52% para 71%."
```

### A descrição

```
  O QUE APARECE ANTES DO "...MAIS"  (aproximado)
  +------------------------------------------------------------+
  | Neste vídeo eu mostro como montar a agenda de uploads da   |
  | semana com o Claude e a exportação do YouTube Studio.      |
  | Planilha grátis: https://exemplo.com/pl                    |
  +--------------------------------------------------- ...mais +

  ATENÇÃO  BUSCA        2/3 presentes no título ou nas duas primeiras linhas. Faltando: calendario editorial
  ERRO     PUBLICIDADE  há sinal de patrocínio, permuta ou link de afiliado e nenhuma identificação. Ponha
                        "#publi" ou "Contém links de afiliado" na primeira linha
  OK       CAPÍTULOS    4 capítulos válidos
  ATENÇÃO  HASHTAGS     hashtag com acento é diferente da sem acento: #organização. Escolha a que o
                        público digita
```

O `descricao.py` reconhece link de afiliado da Amazon, Shopee, Mercado Livre,
Hotmart, Kiwify, Eduzz, Monetizze e Magalu, e dá erro quando a identificação
falta ou está escondida depois do "...mais".

## O que funciona no seu próprio canal

O `/yt-viral` responde "o que funciona no meu nicho". O `resultado.py` responde
"o que funciona comigo". Ele lê a exportação de conteúdo do Studio (Análises,
Modo avançado, Conteúdo, ícone de download, .csv), cruza com o `historico.md`
que as skills gravam ao publicar e mostra, com Shorts e longos separados, o
múltiplo de cada fórmula de título e de gancho sobre a mediana do canal, com CTR
e porcentagem assistida:

```
  FÓRMULAS DE TÍTULO  (múltiplo mediano sobre o próprio canal)
    [longo]
      2,87x   5 vídeo(s)  CTR  7,4%  assistido 44,5%   Eu Testei                      FUNCIONA AQUI
      1,61x   3 vídeo(s)  CTR  6,0%  assistido 47,1%   A Pergunta                     FUNCIONA AQUI
      0,64x   4 vídeo(s)  CTR  4,0%  assistido 32,4%   A Lista                        não funciona aqui
      0,96x   2 vídeo(s)  CTR  5,4%  assistido 39,5%   O Erro                         pouco dado
```

(Saída do canal fictício de `exemplos/`.) Com `--canal`, o resultado vai para o
`resultados.md` do canal, e o `/yt-titulo` passa a priorizar o que funciona ali.
Uma fórmula só ganha veredito com 3 vídeos ou mais.

## Calibrar a nota do gancho no seu nicho

A primeira medição brasileira usou canais de tecnologia, ciência e notícias. O
`calibrar.py` mede de novo no seu nicho, na sua máquina, do mesmo jeito que o
autor original fez em inglês: os primeiros 15 segundos da legenda automática dos vídeos mais vistos e
dos menos vistos de cada canal.

```bash
python3 -m pip install yt-dlp
python3 skills/yt-roteiro/calibrar.py coletar "https://www.youtube.com/@canal1" "https://www.youtube.com/@canal2" \
    "https://www.youtube.com/@canal3" "https://www.youtube.com/@canal4" "https://www.youtube.com/@canal5" --pasta acervo
python3 skills/yt-roteiro/calibrar.py medir --pasta acervo --saida calibragem.json
python3 skills/yt-roteiro/calibrar.py medir --pasta acervo --gravar
```

No Windows, use `--saida` em vez de `> arquivo.json`: o `>` do PowerShell troca a
codificação e estraga os acentos. Um arquivo antigo pode ser medido de novo com
`medir --de-json calibragem.json`, sem coletar outra vez.

O painel não avalia os 15 segundos inteiros: avalia a primeira afirmação (frases
inteiras até somar 9 palavras), depois de tirar `[música]` e `>>` da legenda. Vídeos
com a mesma abertura nos dois grupos (o mesmo conteúdo publicado duas vezes) saem
da conta.

O `coletar` baixa só legendas, nenhum vídeo. O `medir` dá três AUC (real contra
ruim de propósito, vídeo bom contra ruim, e dentro do mesmo canal), a AUC de
cada critério e as faixas sugeridas. Com 60 vídeos ou mais, o `--gravar` põe as
faixas no `regras.json`, e o `gancho.py` passa a usá-las. Dá para medir também
um acervo montado à mão (`--tsv`, com as colunas canal, grupo e gancho).

## Regras que envelhecem, num lugar só

Limites do YouTube, regras do CONAR e a régua de monetização ficam em
[`skills/yt-canais/regras.md`](skills/yt-canais/regras.md), e os números que os
scripts usam, em `regras.json`, ao lado. As skills citam esse arquivo em vez de
repetir número. Um teste falha quando a revisão passa de seis meses, de
propósito: confira as fontes, corrija os dois arquivos e atualize o
`revisado_em`.

## O que mudou em relação ao original

- **Tudo em português do Brasil**: as skills, as mensagens dos scripts, os
  dados. Os comandos foram renomeados (`/yt-roteiro`, `/yt-titulo`,
  `/yt-edicao`, `/yt-resposta`, `/yt-retencao`, `/yt-capitulos`,
  `/yt-auditoria`) para conviver com o original instalado.
- **As 21 fórmulas de gancho foram reescritas**, não traduzidas. Cada uma tem
  exemplo em português e regex que reconhecem o jeito brasileiro de falar
  ("todo mundo diz", "se você tem", "deixei uma IA", "por que seus vídeos").
  Os 21 exemplos são classificados na própria fórmula, e isso é testado.
- **Os scripts entendem português**: acentos, `R$ 18.000`, "412 mil", "1,2 mi",
  números por extenso, enchimento brasileiro ("é...", "tipo", "né", "tá",
  "enfim"), saudação de canal ("fala galera", "sejam bem-vindos"), pedido de
  inscrição e sininho.
- **Erros do original corrigidos.** Rodando os scripts originais com texto em
  português, apareceram estes, e cada um tem teste em `tests/test_regressao.py`:
  - a comparação de frase recomeçada apagava letra acentuada ("ação" virava
    "ao"), então quase nenhum retake em português era achado;
  - o título sugerido de capítulo quebrava palavra com acento ("câmera" virava
    "mera");
  - "NÃO" contava como duas palavras na thumbnail;
  - o aviso de thumbnail longa dizia que três palavras era o teto, mas só
    disparava acima de quatro;
  - a exportação de retenção de um Studio em português (ponto e vírgula e
    vírgula decimal) não era lida;
  - `--duration 600 arquivo.csv` imprimia a ajuda em vez de rodar;
  - a fala de cada queda de retenção era buscada só no começo do intervalo;
  - cortes sobrepostos eram somados duas vezes no total;
  - o gancho e o swipe file desempatavam fórmula de jeitos diferentes;
  - Shorts e vídeos longos entravam na mesma mediana do canal.
- **Shorts separados dos longos** no `/yt-viral`. Desde 31 de março de 2025 o
  YouTube conta view de Short a cada início ou repetição, então mediana
  misturada mente.
- **Ferramentas novas**: o `descricao.py` (prévia do "...mais", teste de
  busca, publi, hashtags, capítulos e limites), o `--validar` do
  `capitulos.py`, o `batidas.py` (cronômetro do roteiro), o `trechos.py`
  (Shorts por script, não no olho) e o `calibrar.py` (medição da nota do
  gancho num acervo).
- **Regras centralizadas** em `regras.md` e `regras.json`, com data de revisão
  e teste que avisa quando envelhecem.
- **Regras do Brasil**: identificação de publicidade pelo guia do CONAR em vigor
  desde 1º de junho de 2026 (link de afiliado é publicidade; identificação
  visível sem clicar), "Contém promoção paga" no Studio, horário de Brasília e
  os outros fusos do país, datas comemorativas, golpe nos comentários com o
  nome do criador.
- **Vários canais**: o `/yt-canais` e o `/yt-humano` são novos; o original
  trabalha com um canal só e não tem humanizador.
- **Tudo com argumentos nomeados** (`argparse`), mensagens de erro em
  português e código de saída diferente de zero quando algo dá errado.

## Letra miúda, que é a parte honesta

**Estas skills não publicam.** A API de dados do YouTube permitiria, com a sua
própria autorização, e é isso que diferencia este pacote dos de Instagram e
LinkedIn. Mesmo assim não foi feito aqui: toda skill termina num bloco para
copiar e numa pergunta, "publica assim, ou muda?". Qualquer coisa que diga
cuidar do seu canal sozinha merece ser lida com essa diferença em mente.

**A nota do gancho é heurística, não previsão.** O autor original mediu o
painel em 74 ganchos reais em inglês: ele separa bem gancho ruim de propósito
de gancho real, e quase não separa o acerto do erro de um mesmo criador. A primeira
medição brasileira, em dezembro de 2026, usou 61 vídeos de cinco canais de
tecnologia, ciência e notícias: AUC 0,92 entre gancho real e gancho ruim de
propósito, e 0,60 entre os mais vistos e os menos vistos de um mesmo canal. O
mesmo desenho do original: bom para matar gancho fraco, fraco para prever qual
de dois ganchos bons vai melhor. O painel também é duro:
as próprias frases de exemplo das 21 fórmulas tiram, na mediana, 38 (no
original, 40). Use para comparar opções e para matar gancho ruim. Nota baixa é
motivo para olhar de novo; nota alta não é promessa. Se você medir num acervo
brasileiro, eu quero saber o resultado.

**A fórmula é sobre as palavras, não sobre o resultado.** Quando o `/yt-viral`
diz que um título usou A Estatística, é uma leitura do título que você vê, não
uma explicação de por que o vídeo teve as views que teve.

**O `/yt-viral` lê, não raspa.** Só listagem pública. Nunca entra como você e
nunca encosta na sua senha.

**Tag quase não pesa**, e este pacote diz isso em vez de te vender um gerador
de tags.

**Nada aqui inventa número.** Se uma skill precisa de um número que não tem,
ela pergunta ou deixa `{{seu número}}` e avisa.

**Regra de plataforma e de publicidade envelhece.** Se algo aqui contradiz o
que o YouTube ou o CONAR estiverem fazendo quando você ler, eles estão certos.
Isto também não é assessoria jurídica: para publi, sorteio, conteúdo infantil e
direitos autorais, na dúvida, consulte um advogado.

## Testes

São mais de 350 testes automáticos, que rodam no GitHub a cada envio, em Linux
e Windows e em várias versões do Python. O macOS roda num teste separado e
opcional, porque as máquinas macOS gratuitas do GitHub às vezes não ficam
disponíveis, e isso não é motivo para marcar o projeto como quebrado. Eles rodam cada exemplo da pasta
`exemplos/` de ponta a ponta e conferem os catorze scripts,
os dados (as 21 fórmulas e o léxico) e a coerência do pacote: toda skill segue
a regra de canais e termina na trava, todo script ou comando que uma skill cita
existe, nenhum nome do pacote original ficou para trás e nenhum canal real
aparece nos exemplos.

Alguns exemplos do que é verificado:

- cada uma das 21 frases de exemplo é reconhecida pela própria fórmula;
- "Fala galera, beleza? ... se inscreve no canal" tira FRACO com alerta;
- um retake com "atenção" e "iluminação" é achado como recomeço;
- a retenção exportada em português, em inglês ou como proporção dá os mesmos
  pontos;
- `#publi` escondida depois do "...mais" dá erro, e na primeira linha passa;
- "412 mil", "1,2 mi" e "412K" viram os números certos no swipe file;
- criar, trocar e importar canais nunca apaga nem sobrescreve nada;
- um roteiro com "fala galera" na abertura e três pedidos no fim cai no
  `batidas.py`, e um roteiro limpo passa sem erro;
- nenhum Short proposto começa com frase que depende da anterior;
- a legenda automática repetida ("seus primeiros 30 / seus primeiros 30
  segundos") vira uma frase só na calibragem;
- `regras.json` foi revisado há menos de seis meses, e nenhuma skill repete um
  número que mora nele.

Para rodar na sua máquina:

```bash
python3 -m pip install pytest
python3 -m pytest tests
```

Os testes de canais usam uma pasta temporária e nunca mexem no seu `~/.claude`.

## Arquivos

```
skills/yt-roteiro/ganchos.json       21 fórmulas: formato, exemplo, como estraga e as regex
skills/yt-roteiro/gancho.py          o painel de cinco critérios do gancho
skills/yt-roteiro/batidas.py         roteiro para mapa de batidas cronometrado
skills/yt-roteiro/calibrar.py        coleta (yt-dlp) e medição da nota do gancho num acervo
skills/yt-shorts/trechos.py          os trechos do vídeo longo que funcionam como Short
skills/yt-titulo/titulo.py           revisão de título e thumbnail como um par
skills/yt-edicao/cortes.py           transcrição para lista de cortes
skills/yt-capitulos/capitulos.py     capítulos a partir da transcrição, e o --validar
skills/yt-retencao/retencao.py       leitura da retenção exportada do Studio
skills/yt-viral/swipe.py             ranking por múltiplo, Shorts e longos separados
skills/yt-seo/descricao.py           prévia do "...mais", busca, publi, hashtags e limites
skills/yt-auditoria/resultado.py     o que funciona no próprio canal, pela exportação do Studio
skills/yt-humano/cliches.json        o léxico, com o bloco de vícios de canal
skills/yt-humano/humanizar.py        as três passadas de limpeza
skills/yt-humano/detectar.py         o painel de cinco critérios do texto
skills/yt-canais/canais.py           cria, lista, troca e importa os canais
skills/yt-canais/voz.md              modelo do perfil de voz, copiado para cada canal
skills/yt-canais/regras.md           as regras de plataforma e de publicidade, com data de revisão
skills/yt-canais/regras.json         os números que os scripts usam
exemplos/                            um canal fictício completo para testar tudo sem arquivo seu
tests/                               os testes automáticos
CHANGELOG.md                         o que mudou em cada versão
CONTRIBUTING.md                      como sugerir, reportar e contribuir
.github/workflows/testes.yml         roda os testes no GitHub a cada envio
```

## Perguntas frequentes

**O que é uma skill do Claude?**
Uma pasta com instruções (o `SKILL.md`) e, às vezes, scripts, que ensina o
Claude a fazer uma tarefa específica do jeito certo. Com este pacote instalado,
pedir "faz o roteiro do meu próximo vídeo" ou "por que as pessoas saem no
minuto dois" aciona a skill certa sozinho.

**Funciona no Claude comum ou só no Claude Code?**
Nos dois. No Claude Code e no app do Claude com skills ativadas, tudo funciona,
inclusive os scripts. Colando um `SKILL.md` numa conversa comum, as instruções
funcionam e os scripts ficam de fora.

**Ele publica no meu canal?**
Não. Ele escreve, revisa e planeja. Você publica.

**Preciso do pacote original instalado?**
Não. Este pacote é independente. Os dois podem conviver.

## Licença

MIT. Use, mude, distribua. O crédito do original e o desta adaptação ficam no
[LICENSE](LICENSE).
