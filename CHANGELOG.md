# O que mudou

As versões seguem o formato MAIOR.MENOR.CORREÇÃO: MENOR traz ferramenta ou skill
nova sem quebrar o que já funcionava; CORREÇÃO só conserta.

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
