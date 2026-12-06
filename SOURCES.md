# Fontes

Cada afirmação de plataforma ou de lei que este pacote usa, com o link e a
data em que foi conferida. Regra de plataforma envelhece: quando algo mudar,
corrija aqui, em `skills/yt-canais/regras.md` e em `skills/yt-canais/regras.json`,
troque o `revisado_em` nos dois e rode os testes.

Legenda: **verificado** = aberto e conferido em 6 de dezembro de 2026;
**não reconferido** = link herdado do repo, não aberto nesta revisão;
**a verificar** = afirmação sem fonte confiável localizada.

## YouTube — Programa de Parcerias

- **Requisitos atuais (1.000 inscritos + 4.000 horas ou 10 milhões de views
  de Shorts):** https://support.google.com/youtube/answer/72851 —
  não reconferido em 2026-12-06.
- **Mudanças a partir de 1º de fevereiro de 2027 (novos entrantes: 8.000 horas
  ou 20 milhões de views de Shorts; quem já está no programa só recebe receita
  de Shorts com 10 milhões de views em 90 dias; aceitar os termos até
  31 de janeiro de 2027):** verificado em 2026-12-06 —
  https://support.google.com/youtube/answer/12843009 e anúncio oficial do
  YouTube de 11 de agosto de 2026,
  https://blog.google/intl/en-mena/product-updates/connect-communicate/new-opportunities-to-earn-and-changes-to-the-youtube-partner-program/

## YouTube — formato e políticas

- **Shorts de até 3 minutos** (vídeos quadrados ou verticais, enviados a partir
  de 15 de outubro de 2024): verificado em 2026-12-06 —
  https://support.google.com/youtube/answer/15424877
- **Contagem de views de Shorts a partir de 31 de março de 2025** (conta a cada
  vez que começa a tocar ou repete; monetização usa "visualizações
  engajadas"): a verificar — sem fonte citada no repo.
- **Conteúdo de marca:** https://support.google.com/youtube/answer/17596007 —
  não reconferido em 2026-12-06.
- **Declaração de conteúdo alterado ou sintético:**
  https://support.google.com/youtube/answer/14328491 — não reconferido em
  2026-12-06.
- **Spam, práticas enganosas e golpes:**
  https://support.google.com/youtube/answer/2801973 — não reconferido em
  2026-12-06.
- **Conteúdo inautêntico (julho de 2026):**
  https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/
  — fonte secundária, não reconferido em 2026-12-06.
- **Rótulos de IA (maio de 2026):** a verificar — o link antigo
  (`blog.youtube` sem `.com`) estava quebrado e foi removido de `regras.md`.
  O anúncio do YouTube de 27 de maio de 2026 existe (confirmado por busca em
  2026-12-06), mas a URL canônica do blog oficial não foi confirmada; não usar
  o link antigo.
- **Dublagem automática:** https://support.google.com/youtube/answer/15569972 —
  não reconferido em 2026-12-06.
- **Dublagem automática para todos, em 27 idiomas (2026):**
  https://www.indiatvnews.com/technology/news/youtube-auto-dubbing-feature-expands-to-all-users-now-supports-27-languages-2026-02-05-1029070
  — fonte secundária, não reconferido em 2026-12-06.

## Publicidade — CONAR

- **Guia de Marketing e Publicidade por Influenciadores Digitais, com efeitos
  a partir de 1º de junho de 2026** (aprovado em 11 de maio de 2026,
  publicado em 12 de maio de 2026): fonte secundária —
  https://www.contabeis.com.br/artigos/77061/conar-novas-regras-para-influenciadores-e-ia-a-partir-de-1o-de-junho/
  — não reconferido em 2026-12-06. O PDF oficial do CONAR não foi localizado
  nesta revisão; confirmar o texto no site do CONAR antes de citar o guia
  numa defesa ou num contrato. Isto não é assessoria jurídica.

## Medição própria do pacote

- **Nota do gancho — faixas OK 30 / FORTE 40:** medição brasileira do próprio
  pacote, 1º de dezembro de 2026, 61 vídeos de 5 canais de tecnologia, ciência
  e notícias; AUC 0,92 (real contra ruim de propósito) e 0,60 (dentro do
  canal). Fonte: `skills/yt-canais/regras.json` (seção `gancho`) e
  `skills/yt-roteiro/calibrar.py`. Recalibre no seu nicho com
  `calibrar.py medir`.
