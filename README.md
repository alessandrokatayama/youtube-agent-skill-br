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
Funciona em qualquer nicho, com um ou vários canais ao mesmo tempo, **para
canais em português do Brasil**: as regras que leem gancho, título, pedido e
golpe foram escritas para o jeito brasileiro de falar, e as ferramentas avisam
quando um canal não está em português em vez de analisar errado.

Grátis, licença MIT, sem cadastro, sem chave de API, nada para conectar. E
nada é publicado sem você.

**Nunca usou o Claude?** Siga o [passo a passo do zero](docs/comecar-no-claude.md):
do download ao primeiro roteiro, sem precisar saber programar.

**Para quem é:** criador de conteúdo de qualquer assunto (culinária, finanças,
games, beleza, fitness, educação, futebol, crimes reais, cortes de podcast,
agro, religião, pets...), editor, agência,
empresa com canal, canal temático ou de fã, e quem cria personagem ou
apresentador virtual com IA.

## Funciona em qualquer nicho

Nada no pacote parte de um assunto. Você diz do que é o seu canal, com as suas
palavras, e o pacote se ajusta:

```bash
python3 canais.py criar cozinha-da-bia --nicho "receitas de bolo"
#  Nicho: culinaria (Culinária e receitas), a partir de "receitas de bolo"
python3 canais.py nicho
```

- **Os cuidados do seu assunto** entram em toda skill que escreve ou audita:
  finanças e a CVM, saúde e a política de desinformação médica, canal infantil
  e o "feito para crianças", futebol e os direitos de transmissão, beleza e a
  Anvisa, react e o conteúdo reutilizado, crimes reais e o ECA, cortes de
  podcast e a autorização do dono, agro e o receituário agronômico. São 25 nichos em
  [`nichos.json`](skills/yt-canais/nichos.json); assunto que não está lá fica
  como `outro`, com as regras gerais, e funciona do mesmo jeito.
- **As 22 fórmulas de gancho trazem exemplos em nichos diferentes** (um bolo,
  um extrato do banco, uma fase de jogo, um cachorro que late para a visita).
  Eles mostram a estrutura; o assunto é sempre o do seu canal.
- **A nota do gancho pode ser calibrada no seu nicho**, e a calibragem fica
  guardada para todo canal daquele assunto (veja abaixo).
- **O que manda é o seu canal**: o `resultado.py` lê a exportação do seu Studio
  e diz quais fórmulas funcionam com o seu público. Isso vale mais que qualquer
  sugestão do nicho.

## Do zero ao primeiro vídeo

Para quem vai criar um canal novo, nesta ordem:

1. **Instale com dois cliques.** No Windows, baixe o
   [`instalar.bat`](https://github.com/alessandrokatayama/youtube-agent-skill-br/releases/latest/download/instalar.bat) e dê dois cliques: ele instala o Python se faltar,
   baixa o pacote, instala o yt-dlp e o Pillow, coloca as 13 skills no Claude,
   cria o comando `yt` e confere tudo. Rode de novo para atualizar. No Mac ou
   no Linux, baixe o pacote e rode `./instalar.sh`.
2. **Cadastre o canal com o assunto, com as suas palavras.**
   ```bash
   yt canal criar bolo-da-bia --nicho "receitas de bolo" --arroba bolodabia
   yt canal nicho bolo-da-bia
   ```
   O segundo comando mostra os cuidados do nicho, o que conta como prova, os
   formatos e as fórmulas de gancho que costumam combinar.
3. **Escreva a voz do canal.** Peça ao Claude: "preenche o voz.md do
   bolo-da-bia" (`/yt-canais`), ou mande três vídeos parecidos com o que você
   quer.
4. **Estude o nicho.**
   ```bash
   yt pautas culinaria                 # o que explodiu no nicho nos últimos 30 dias
   yt auditar canaldereferencia        # números, thumbnails e comentários de um canal
   ```
   E peça ao Claude o `/yt-viral` para montar o swipe dos destaques.
5. **Primeiro vídeo.** `/yt-plano` para a semana, `/yt-roteiro` (gancho e
   roteiro), `/yt-titulo` (título e thumbnail), `/yt-seo` (descrição) e
   `/yt-capitulos`. No "publica", a skill grava a linha no `historico.md` com as
   notas; depois do upload, acrescente o id do vídeo.

O `@` do canal é opcional no `yt`: `yt auditar bolodabia` funciona igual, e
assim o PowerShell não atrapalha. `yt ajuda` lista tudo.

## Toda semana, sozinho

```bash
yt rotina instalar                     # toda segunda às 8h (ou --dia sex --hora 19:00)
```

Agenda no Agendador de Tarefas do Windows (ou no cron, no Mac e no Linux) a
rotina que, para cada canal com `@`: baixa os dados públicos, lê os
comentários, confere a nota dos vídeos com histórico, procura as pautas do
nicho e refaz o painel. O computador precisa estar ligado no horário. Você só
abre o `painel.html`. `yt rotina rodar` faz na hora, `yt rotina status` mostra
a última execução e `yt rotina remover` tira o agendamento.

Com 10 vídeos ou mais, exporte o Studio e rode `yt resultado` e a
`/yt-retencao`: os números do Studio (CTR, retenção) valem mais que os públicos.

## O que explodiu no nicho

```bash
yt pautas culinaria
yt pautas games --formato short --dias 15
```

Busca os vídeos recentes do nicho, acha o normal de cada canal e mostra os que
fizeram 3 vezes ou mais esse normal: um vídeo de 300 mil num canal que costuma
fazer 5 mil. Mostra a fórmula do título de cada um e o que se repete entre eles.
Só canais em português entram, e o resultado aparece também no painel.

## Concorrência, sub-nichos e melhor horário

```bash
yt nicho estudo culinaria                       # o nicho e 6 sub-nichos, com concorrência
yt nicho estudo --canal bia --sub "bolo no pote" # mede também uma ideia sua
yt nicho horarios --canal bia                   # dia e hora de publicar
```

O estudo mostra, para o nicho e para pelo menos cinco sub-nichos, a demanda
(views medianas no topo da busca), a concorrência (alta, média ou baixa, pelos
inscritos dos canais do topo, quantos canais pequenos aparecem e quanto três
canais ocupam o topo) e uma leitura ("boa entrada", "difícil para canal novo",
"pouca procura"). Com isso o criador decide se fica no nicho, foca num
sub-nicho ou muda. Os horários mostram em que dias e horas (de Brasília) os
concorrentes publicam e em quais os vídeos deles renderam mais, e sugerem um
dia, uma hora e um dia com menos disputa. Os dois aparecem no painel.

## O painel dos seus canais

```bash
yt painel --atualizar --abrir
```

Grava `painel.html` na pasta dos canais e abre no navegador. Para cada canal:
nicho, vídeos, mediana de visualizações (longos e Shorts separados), há quantos
dias saiu o último vídeo, tendência, alcance ou conteúdo, se a nota do gancho
acerta no canal, os melhores e os piores vídeos, os temas pedidos nos
comentários, os cuidados do nicho e **o que fazer agora**. O `--atualizar` baixa
os dados públicos de cada canal com `@` (yt-dlp); sem ele, usa o que já foi
baixado. É um arquivo no seu computador: nada é enviado.

## Comece aqui em 5 minutos

Não precisa de canal, de arquivo nem de cadastro. A pasta [`exemplos/`](exemplos/)
tem um canal fictício de culinária completo: o roteiro, a gravação, a retenção, a descrição e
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

Gostou? Instale (abaixo) e troque os exemplos pelos seus arquivos. Para saber
se falta alguma coisa no seu computador, rode `python3 verificar.py` na pasta do
pacote: ele confere o Python, o yt-dlp, o Pillow, o seu canal e o nicho dele, e
diz o que fazer.

## O que ele faz

Uma das skills escreve o roteiro a partir de 22 fórmulas de gancho e dá nota ao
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

Da mesma família também:
[tiktok-agent-skill-br](https://github.com/alessandrokatayama/tiktok-agent-skill-br).
Os comandos têm nomes diferentes (`/yt-`, `/ig-`, `/tt-`), então os três convivem.

## Instalar

**Windows, o jeito mais fácil:** baixe o [`instalar.bat`](https://github.com/alessandrokatayama/youtube-agent-skill-br/releases/latest/download/instalar.bat) e dê dois
cliques. Ele faz tudo, inclusive instalar o Python. Passo a passo em [docs/comecar-no-claude.md](docs/comecar-no-claude.md).

**Claude no navegador:** os 13 ZIPs prontos para enviar em Personalizar →
Skills estão na [página da versão mais nova](https://github.com/alessandrokatayama/youtube-agent-skill-br/releases/latest).

Ou cole isto no Claude:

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
| `/yt-roteiro` | Uma ideia vira roteiro. Cinco ganchos a partir de [22 fórmulas](skills/yt-roteiro/ganchos.json), com nota, o roteiro falado com o que está na tela em cada batida, e o mapa de batidas cronometrado antes de gravar. |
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
python3 canais.py criar lia --arroba @liaexplica --tipo persona --persona lia-persona --nicho educacao
python3 canais.py criar cozinha-da-bia --arroba @cozinhadabia --tipo marca --nicho "receitas de bolo"
python3 canais.py usar cozinha-da-bia
python3 canais.py definir lia --nicho "inglês para viagem"   # muda o nicho depois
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

Python 3 sem dependências, sem internet, nada enviado. Rodam na sua máquina, no
seu texto. As exceções: o `calibrar.py coletar` e o `resultado.py --coletar` leem
páginas públicas do YouTube pelo yt-dlp, o `thumb.py --baixar` baixa as
thumbnails públicas, e o `thumb.py` precisa do Pillow. O `verificar.py` diz o
que está instalado.

```bash
python3 skills/yt-roteiro/gancho.py ganchos.txt                     # painel de cinco critérios do gancho
python3 skills/yt-roteiro/batidas.py roteiro.txt --alvo 10:00       # cronometra o roteiro antes de gravar
python3 skills/yt-roteiro/calibrar.py medir --pasta acervo          # mede a nota do gancho no seu nicho
python3 skills/yt-shorts/trechos.py video.srt                       # os trechos que funcionam como Short
python3 skills/yt-auditoria/resultado.py "Dados da tabela.csv"      # o que funciona no seu próprio canal
python3 skills/yt-titulo/titulo.py --titulo "..." --thumb "..."     # título e thumbnail como um par
python3 skills/yt-titulo/thumb.py pasta-de-thumbnails/              # no tamanho do feed, e as repetidas
python3 verificar.py                                                # o que falta instalar ou configurar
python3 skills/yt-canais/painel.py --atualizar --abrir              # todos os seus canais numa página
python3 skills/yt-roteiro/calibrar.py todos                         # calibra a nota do gancho nos 25 nichos
python3 skills/yt-plano/comentarios.py --coletar "@canal"           # temas pedidos, perguntas, correções, golpes
python3 skills/yt-auditoria/conferir.py dados.csv --canal lia       # a nota de antes contra o resultado de depois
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
  Você está batendo o bolo do jeito errado, e é o motivo de ele solar no meio. Não é o fermento.
  ------------------------------------------------------------------------
    CONCRETO      34  ######
    DIREÇÃO       76  ###############
    EM JOGO       48  #########
    CURIOSIDADE   41  ########
    TAMANHO      100  ####################
    NOTA          49  FORTE
    fórmula      O Erro  (2 padrão(ões) encontrado(s))
    mais fraco   CONCRETO - troque um adjetivo por um número, um nome ou uma data

  Fala galera, beleza? Hoje eu vou fazer bolo, então se inscreve no canal.
    ...
    NOTA           1  FRACO
    alerta       Saudação ou abertura de canal. O espectador clicou no título, não no cumprimento.
    alerta       Pedido de inscrição no gancho. Ainda não foi merecido, e é a causa mais comum do penhasco dos 30s.
```

Com `--canal`, valem as faixas do nicho do canal, se você já calibrou.

### O roteiro, cronometrado

Uma batida por parágrafo, `[NA TELA: ...]` em cada uma e `[PUBLI]` na leitura
de patrocínio. O `batidas.py` usa a velocidade de fala do canal:

```
  MAPA DE BATIDAS  ·  8 batidas  ·  150 ppm  ·  ~1:43

    0:00 - 0:06   #1     15 pal  tela x1  Fala galera, sejam bem-vindos ao canal! Antes de com
    0:06 - 0:15   #2     22 pal  tela x1  Você está batendo o bolo do jeito errado, e é o moti
    ...
    1:05 - 1:21   #6     40 pal  tela x1 [PUBLI]  Antes de seguir, uma palavra do patrocinador deste v
    ...
  ERRO     VIRADA    nos primeiros 45s: Saudação ou abertura de canal.
  ERRO     VIRADA    nos primeiros 45s: Pedido de inscrição no gancho.
  ATENÇÃO  TELA      batida(s) sem [NA TELA: ...]: 5, 8 - rosto falando sem nada para olhar é podcast
  ERRO     PUBLI     o vídeo tem publi e nada a identifica nos primeiros 30s.
  ATENÇÃO  FECHO     3 pedidos no fim (inscrição, like, comentário) - escolha um
```

### Os Shorts dentro do vídeo

O `trechos.py` lê a transcrição (pontuada pelo Whisper ou sem pontuação, da
legenda automática), propõe trechos de 20 a 55 segundos que abrem num
pensamento completo, têm uma virada e fecham numa frase, e não atravessam troca
de assunto. A primeira frase de cada um leva a nota do `gancho.py`:

```
  #2  1:39 - 2:02  (23s)  nota 53  · primeira frase com nota 46, tem virada, termina numa frase
      abre:  "Por que o seu bolo de cenoura fica com o fundo molhado?"
      fecha: "O ingrediente era o óleo, na medida que o caderno da minha avó pedia."
```

### A descrição

```
  O QUE APARECE ANTES DO "...MAIS"  (aproximado)
  +------------------------------------------------------------+
  | Assei três bolos com a mesma receita e mostro, passo por   |
  | passo, onde cada um desandou e o que eu mudei.             |
  | Receita completa grátis: https://exemplo.com/r             |
  +--------------------------------------------------- ...mais +

  ATENÇÃO  BUSCA        0/3 presentes no título ou nas duas primeiras linhas. Faltando: bolo solado,
                        bolo fofinho, bolo de cenoura
  ERRO     PUBLICIDADE  há sinal de patrocínio, permuta ou link de afiliado e nenhuma identificação. Ponha
                        "#publi" ou "Contém links de afiliado" na primeira linha
  OK       HASHTAGS     3: #receitas #bolo #confeitaria
  OK       CAPÍTULOS    5 capítulos válidos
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

O mesmo script lê também os dados públicos de qualquer canal, pelo yt-dlp, para
auditar um canal que não é seu ou quando não há acesso ao Studio:

```bash
python3 -m pip install yt-dlp
python3 skills/yt-auditoria/resultado.py --coletar "@canal"
```

Sem Studio não há CTR nem retenção, então ele soma três leituras do canal:

```
  ALCANCE OU CONTEÚDO  (curtidas por mil visualizações)
    [longo] fortes 20,8  ·  fracos 35,6  ->  ALCANCE
            os vídeos fracos têm MAIS curtidas por visualização: quem chega gosta. Faltou gente chegar -
            olhe título, thumbnail e assunto antes de mexer no vídeo.

  TENDÊNCIA  (múltiplo mediano, por ordem de publicação)
    [longo] primeiros 5: 13,10x  ·  últimos 5: 0,07x  ->  CAINDO

  CONSTÂNCIA
    um vídeo a cada 7 dia(s), em geral; último há 21 dia(s)  ->  ATRASADO
```

E as thumbnails, no tamanho do feed (precisa do Pillow:
`python3 -m pip install pillow`):

```bash
python3 skills/yt-titulo/thumb.py --json canal-publico.json --baixar
```

```
  OS PARES MAIS PARECIDOS  (mesma composição e mesmas cores: no feed parecem o mesmo vídeo)
     81  1 Tragédia no rio                     ~  12 O navio que afundou
     72  4 A cidade vizinha                    ~  10 A cidade engolida pelo vulcão
```

Ele grava `folha-thumbs.png` com todas lado a lado, do tamanho que o espectador
vê. Abra a folha antes de concluir: a ferramenta compara composição e cor, não
entende o assunto.

### O que o público pede

```bash
python3 skills/yt-plano/comentarios.py --coletar "@canal"
```

```
  TEMAS PEDIDOS  (assunto com nome próprio dentro de um pedido)
      2x  Chernobyl                         200 curtidas   "Faz um vídeo sobre Chernobyl por favor!"
      2x  Césio                             105 curtidas   "Queria ver um vídeo sobre o Césio 137 em Goiânia"

  PERGUNTAS QUE SE REPETEM
      3x     72 curtidas  [imagens]
          "Qual programa você usa para fazer as imagens?"

  CORREÇÕES  (confira na fonte antes de responder; a mais curtida pode virar vídeo ou fixado)
       90 curtidas  "Na verdade o terremoto foi em 1755, não em 1775"

  GOLPES E SPAM
    2 comentário(s) com link, contato, Pix ou promessa de dinheiro, 1 com o nome do canal.
```

### A nota acertou?

O `/yt-roteiro` e o `/yt-titulo` gravam a nota de cada vídeo no `historico.md`.
Aos 7 e aos 28 dias, o `conferir.py` cruza essa nota com o resultado e diz se ela
ajuda a escolher **neste canal**. Com 12 vídeos conferidos, `--gravar-faixas`
grava faixas de gancho próprias do canal.

```
    A faixa do gancho acertou 10 de 15 vídeo(s) conferidos.
    nota do gancho: correlação 0,78 com o resultado em 15 vídeo(s) -> AJUDA
    nota do título: correlação -0,37 com o resultado em 15 vídeo(s) -> NÃO AJUDA
```

## Calibrar a nota do gancho no seu nicho

A primeira medição brasileira usou canais de tecnologia, ciência e notícias, e
é ela que vale até o seu nicho ser medido. O `calibrar.py` mede de novo, na sua
máquina, do mesmo jeito que o autor original fez em inglês: os primeiros 15
segundos da legenda automática dos vídeos mais vistos e dos menos vistos de
cada canal.

**O jeito fácil: um comando, sem escolher canal.** O `nicho` acha pela busca do
YouTube os canais brasileiros do nicho (pelos termos de busca do
`nichos.json`), descarta Shorts e canais que não estão em português, baixa as
legendas, mede e grava. O `todos` faz isso para os 25 nichos (algumas horas;
pode parar e rodar de novo, que ele continua de onde parou) e grava
`acervo/calibragem-todos.json`. Mande esse arquivo para quem mantém o pacote: as
faixas de cada nicho que passarem no critério (60 vídeos e AUC de 0,75) entram
no pacote para todo mundo.

```bash
python3 -m pip install yt-dlp
python3 skills/yt-roteiro/calibrar.py nicho culinaria
python3 skills/yt-roteiro/calibrar.py todos
```

A ordem das faixas que o `gancho.py --canal` usa: as medidas no próprio canal
(`conferir.py --gravar-faixas`), as do nicho que você calibrou, as do nicho que
vêm no pacote e, por último, a medição geral.

**O jeito manual**, com os canais que você escolher:

```bash
python3 -m pip install yt-dlp
python3 skills/yt-roteiro/calibrar.py coletar "https://www.youtube.com/@canal1" "https://www.youtube.com/@canal2" \
    "https://www.youtube.com/@canal3" "https://www.youtube.com/@canal4" "https://www.youtube.com/@canal5" --pasta acervo
python3 skills/yt-roteiro/calibrar.py medir --pasta acervo --saida calibragem.json
python3 skills/yt-roteiro/calibrar.py medir --pasta acervo --gravar --nicho culinaria
```

O pacote já traz `skills/yt-roteiro/calibragem-todos.json`: a medição geral
documentada (61 vídeos, 5 canais, tecnologia/ciência/notícias, AUC 0,60) e
três nichos a medir — culinária, finanças e educação — com `status: a_medir`
e sem número inventado. Quando um deles for medido, a entrada dele no arquivo
ganha os números do `resumo` do `calibrar.py`; o `embutir` só aceita nicho
com 60 vídeos ou mais e AUC de 0,75.

Escolha cinco canais brasileiros do seu nicho, de tamanhos parecidos.

No Windows, use `--saida` em vez de `> arquivo.json`: o `>` do PowerShell troca a
codificação e estraga os acentos. Um arquivo antigo pode ser medido de novo com
`medir --de-json calibragem.json`, sem coletar outra vez.

O painel não avalia os 15 segundos inteiros: avalia a primeira afirmação (frases
inteiras até somar 9 palavras), depois de tirar `[música]` e `>>` da legenda. Vídeos
com a mesma abertura nos dois grupos (o mesmo conteúdo publicado duas vezes) saem
da conta.

O `coletar` baixa só legendas, nenhum vídeo. O `medir` dá três AUC (real contra
ruim de propósito, vídeo bom contra ruim, e dentro do mesmo canal), a AUC de
cada critério e as faixas sugeridas. Com 60 vídeos ou mais, o `--gravar --nicho` guarda as
faixas em `~/.claude/youtube-br/calibragem/<nicho>.json`, fora do pacote (uma
atualização não apaga), e todo canal daquele nicho passa a usá-las no
`gancho.py --canal` e no `batidas.py --canal`. Dá para medir também
um acervo montado à mão (`--tsv`, com as colunas canal, grupo e gancho).

## API do YouTube e operação

A API é opcional (o pacote funciona sem ela): [`docs/api-youtube.md`](docs/api-youtube.md)
explica como autorizar e ler o canal com OAuth, e [`docs/operacao.md`](docs/operacao.md)
é a cadência semanal e mensal — quando reexportar o Studio, quando recalibrar
e como lançar uma versão.

## Usar dentro do seu app

Quer oferecer isto dentro de um app seu, para os seus usuários? O
`app/youtube_agent.py` roda as treze skills pelo Claude Agent SDK no seu
servidor, com uma pasta separada para cada usuário e vários canais por usuário,
cada um com nicho, voz, histórico e conexão com o YouTube próprios:

```python
from youtube_agent import conversar, criar_canal, painel_do_usuario
criar_canal("joao", "cozinha-da-bia", nicho="culinária", arroba="@cozinhadabia")
resposta = await conversar("joao", "Faça a auditoria", canal="cozinha-da-bia", limite_usd=1.0)
cartoes = painel_do_usuario("joao")      # a tela inicial, sem gastar Claude
```

O passo a passo, o botão "Conectar meu canal", a segurança entre usuários e o
servidor de exemplo estão em
[`docs/usar-no-seu-app.md`](docs/usar-no-seu-app.md).

## Regras que envelhecem, num lugar só

Limites do YouTube, regras do CONAR e a régua de monetização ficam em
[`skills/yt-canais/regras.md`](skills/yt-canais/regras.md), os números que os
scripts usam, em `regras.json`, e os cuidados de cada nicho, em `nichos.json`,
todos ao lado. As skills citam esse arquivo em vez de
repetir número. Um teste falha quando a revisão passa de seis meses, de
propósito: confira as fontes, corrija os dois arquivos e atualize o
`revisado_em`.

## O que mudou em relação ao original

- **Tudo em português do Brasil**: as skills, as mensagens dos scripts, os
  dados. Os comandos foram renomeados (`/yt-roteiro`, `/yt-titulo`,
  `/yt-edicao`, `/yt-resposta`, `/yt-retencao`, `/yt-capitulos`,
  `/yt-auditoria`) para conviver com o original instalado.
- **As 21 fórmulas de gancho foram reescritas**, não traduzidas, e ganharam
  uma 22ª, A Cena, para canais de narrativa. Cada uma tem
  três exemplos em português, cada um de um nicho, e regex que reconhecem o
  jeito brasileiro de falar ("todo mundo diz", "se você tem", "testei",
  "por que o seu"). Os 66 exemplos são classificados na própria fórmula, e isso
  é testado.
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
- **Qualquer nicho**: o nicho é uma configuração do canal, com os cuidados de
  plataforma e de lei daquele assunto e a calibragem da nota por nicho. O
  original não tem isso.
- **Vários canais**: o `/yt-canais` e o `/yt-humano` são novos; o original
  trabalha com um canal só e não tem humanizador.
- **Tudo com argumentos nomeados** (`argparse`), mensagens de erro em
  português e código de saída diferente de zero quando algo dá errado.

## Letra miúda, que é a parte honesta

**Estas skills não publicam.** A API de dados do YouTube permitiria, com a sua
própria autorização. O máximo que o pacote faz, e só se você pedir, é o
`youtube_api.py upload-rascunho`: sobe o vídeo como privado ou não listado,
com `--confirmo` e com "feito para crianças" dito por você, e recusa público.
Toda skill termina num bloco para copiar e numa pergunta, "publica assim, ou
muda?". A API é de cada pessoa: cada um autoriza o próprio canal, a credencial
fica só no computador de quem autorizou, legível só pelo dono, nunca dentro de
um repositório, e o pacote não traz credencial nenhuma (ver
[`docs/api-youtube.md`](docs/api-youtube.md), "Segurança"). Qualquer coisa que diga
cuidar do seu canal sozinha merece ser lida com essa diferença em mente.

**A nota do gancho é heurística, não previsão.** O autor original mediu o
painel em 74 ganchos reais em inglês: ele separa bem gancho ruim de propósito
de gancho real, e quase não separa o acerto do erro de um mesmo criador. A primeira
medição brasileira, em dezembro de 2026, usou 61 vídeos de cinco canais de
tecnologia, ciência e notícias: AUC 0,92 entre gancho real e gancho ruim de
propósito, e 0,60 entre os mais vistos e os menos vistos de um mesmo canal. O
mesmo desenho do original: bom para matar gancho fraco, fraco para prever qual
de dois ganchos bons vai melhor. O painel também é duro:
as próprias frases de exemplo das 22 fórmulas tiram, na mediana, 42 (no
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

São 597 testes automáticos, que rodam no GitHub a cada envio, em Linux
e Windows e em várias versões do Python. O macOS roda num teste separado e
opcional, porque as máquinas macOS gratuitas do GitHub às vezes não ficam
disponíveis, e isso não é motivo para marcar o projeto como quebrado. Eles rodam cada exemplo da pasta
`exemplos/` de ponta a ponta e conferem os vinte e quatro scripts,
os dados (as 22 fórmulas e o léxico) e a coerência do pacote: toda skill segue
a regra de canais e termina na trava, todo script ou comando que uma skill cita
existe, nenhum nome do pacote original ficou para trás e nenhum canal real
aparece nos exemplos.

Alguns exemplos do que é verificado:

- cada um dos 66 exemplos de gancho, de nichos diferentes, é reconhecido pela
  própria fórmula, e nenhum exemplo principal fala de crescer no YouTube;
- "receitas de bolo" vira o nicho culinária, "educação financeira" vira
  finanças, e um assunto desconhecido vira `outro` sem quebrar nada;
- a calibragem de um nicho fica na pasta do usuário e não mexe no pacote;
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
skills/yt-roteiro/ganchos.json       22 fórmulas: formato, exemplos em nichos diferentes, como estraga e as regex
skills/yt-roteiro/gancho.py          o painel de cinco critérios do gancho
skills/yt-roteiro/batidas.py         roteiro para mapa de batidas cronometrado
skills/yt-roteiro/calibrar.py        coleta (yt-dlp) e medição da nota do gancho num acervo
skills/yt-shorts/trechos.py          os trechos do vídeo longo que funcionam como Short
skills/yt-titulo/titulo.py           revisão de título e thumbnail como um par
skills/yt-titulo/thumb.py            as thumbnails no tamanho do feed, e os pares repetidos (Pillow)
verificar.py                         confere a instalação e diz o que falta
skills/yt-edicao/cortes.py           transcrição para lista de cortes
skills/yt-capitulos/capitulos.py     capítulos a partir da transcrição, e o --validar
skills/yt-retencao/retencao.py       leitura da retenção exportada do Studio
skills/yt-viral/swipe.py             ranking por múltiplo, Shorts e longos separados
skills/yt-seo/descricao.py           prévia do "...mais", busca, publi, hashtags e limites
skills/yt-auditoria/resultado.py     o que funciona no canal, pela exportação do Studio ou pelos dados públicos
skills/yt-auditoria/conferir.py      a nota do gancho e do título contra o resultado aos 7 e 28 dias
skills/yt-plano/comentarios.py       temas pedidos, perguntas repetidas, correções e golpes nos comentários
skills/yt-humano/cliches.json        o léxico, com o bloco de vícios de canal
skills/yt-humano/humanizar.py        as três passadas de limpeza
skills/yt-humano/detectar.py         o painel de cinco critérios do texto
skills/yt-canais/canais.py           cria, lista, troca e importa os canais, e guarda o nicho de cada um
skills/yt-canais/nichos.json         os 25 nichos: cuidados, provas, formatos, ganchos, termos de busca e faixas
skills/yt-canais/painel.py           a página com todos os seus canais e o que fazer em cada um
skills/yt-canais/voz.md              modelo do perfil de voz, copiado para cada canal
skills/yt-canais/regras.md           as regras de plataforma e de publicidade, com data de revisão
skills/yt-canais/regras.json         os números que os scripts usam
app/youtube_agent.py                 as skills dentro do seu app, pelo Claude Agent SDK, um usuário isolado do outro
instalar.bat                         instalador único do Windows (Python, pacote, skills no Claude, yt)
empacotar.py                         os 13 ZIPs para o Claude no navegador (vão para a página de versões)
app/servidor_exemplo.py              servidor HTTP de exemplo (FastAPI) para o app conversar com o agente
exemplos/                            um canal fictício de culinária para testar tudo sem arquivo seu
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
Não. Ele escreve, revisa e planeja. Você publica. Com a API do YouTube
configurada (opcional), ele pode subir um rascunho privado quando você pede,
nunca público.

**Serve para canal em inglês ou espanhol?**
Não. O pacote é feito para canais em português do Brasil. Os números
(visualizações, tendência, constância) funcionam em qualquer canal, mas a
leitura de gancho, título, comentários e golpes não, e as ferramentas avisam
quando o canal não parece português.

**Como vejo como os meus canais estão indo?**
`python3 skills/yt-canais/painel.py --atualizar --abrir`. Veja "O painel dos
seus canais".

**Preciso do pacote original instalado?**
Não. Este pacote é independente. Os dois podem conviver.

## Licença

MIT. Use, mude, distribua. O crédito do original e o desta adaptação ficam no
[LICENSE](LICENSE).
