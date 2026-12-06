# Política de fork — youtube-agent-skill-br e instagram-agent-skill-br

Os dois pacotes nasceram do mesmo trabalho e compartilham um núcleo. Eles
são repositórios separados e divergem de propósito no que é específico de
cada plataforma — mas o núcleo compartilhado não pode divergir em silêncio.

## O que é núcleo compartilhado

- **Humanizador e detector** (`yt-humano` / `ig-humano`): os cinco critérios,
  a fórmula da nota (60% média + 40% mais fraco), as faixas PASSA/REVISAR e
  o léxico de clichês em `cliches.json` — com as exceções de cada plataforma
  documentadas no próprio arquivo.
- **Gancho** (`yt-roteiro/gancho.py` / `ig-reel/gancho.py`): o esqueleto de
  avaliação (concreto, direção, em jogo, curiosidade, tamanho) e o
  `calibrar.py` como forma de medir a nota num acervo real.
- **Batidas** (`yt-roteiro/batidas.py` / `ig-reel/batidas.py`): o mapa
  cronometrado do roteiro.

## O que é específico de cada plataforma — e diverge livremente

- YouTube: título/thumbnail, SEO, capítulos, retenção, Shorts, auditoria do
  Studio, CONAR no vídeo, monetização do Programa de Parcerias.
- Instagram: legenda, carrossel, stories, DM, perfil, plano semanal,
  multi-conta, regras do Instagram.

## Regras

1. **Mudança no núcleo muda nos dois.** Corrigiu um critério, uma constante
   ou uma faixa no núcleo? Abra o mesmo ajuste no outro repositório, na
   mesma semana, ou registre o porquê da divergência em
   `CHANGELOG.md` nos dois.
2. **Léxico separado por plataforma.** Nada de regra do Instagram no
   `cliches.json` do YouTube e vice-versa. Cada entrada carrega o contexto
   da plataforma no texto do `fix` (ex.: o YouTube mostra 3 hashtags acima
   do título e ignora todas acima de 60; o Instagram é outra regra).
3. **Divergência documentada, nunca silenciosa.** Se um pacote medir a nota
   num acervo e o outro ainda não mediu, o que não mediu diz isso no README
   e no docstring do script — como este pacote já faz com a medição
   brasileira do gancho.
4. **Fontes com data de validade.** Afirmação de plataforma ou de lei vive
   em `SOURCES.md`, com link e data de verificação. Sem fonte, a afirmação
   é marcada como a verificar — não entra como fato.
5. **Sincronização:** antes de lançar uma versão menor (X.Y.0) num dos
   pacotes, conferir o `CHANGELOG.md` do outro e puxar os ajustes de núcleo
   pendentes.
