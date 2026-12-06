# Exemplos

Um canal **fictício** de culinária, completo, para você ver cada ferramenta
funcionar antes de usar os seus arquivos. Nenhum número aqui é de um canal real.
O assunto é só um exemplo: as ferramentas leem a estrutura do texto e servem
para qualquer nicho.

| arquivo | o que é | quem usa |
| --- | --- | --- |
| `ganchos.txt` | cinco opções de gancho, de propósito boas e ruins | `gancho.py` |
| `titulos.txt` | cinco títulos, um deles com isca e caixa alta | `titulo.py` |
| `roteiro.txt` | um roteiro antes de gravar, com abertura de canal, publi e três pedidos no fim | `batidas.py`, `detectar.py` |
| `video.srt` | a gravação bruta desse roteiro: um recomeço de frase, enchimentos e pausas | `cortes.py`, `capitulos.py`, `trechos.py` |
| `retencao.csv` | a retenção exportada do Studio em português, com a queda na leitura do patrocínio | `retencao.py` |
| `descricao.txt` | a descrição, com capítulos e um link de afiliado sem `#publi` | `descricao.py`, `capitulos.py --validar` |
| `studio-conteudo.csv` | a exportação de conteúdo do Studio (modo avançado): 17 vídeos longos e 6 Shorts | `resultado.py` |
| `historico.md` | o histórico do canal, no formato que as skills gravam | `resultado.py` |

## Um segundo canal: finanças, em queda (`financas/`)

O mesmo formato, outro nicho — para ver as ferramentas num canal que não é o
de culinária, e num canal em queda. Nenhum número é de um canal real.

| arquivo | o que é | quem usa |
| --- | --- | --- |
| `financas/ganchos.txt` | cinco opções de gancho, de propósito boas e ruins | `gancho.py` |
| `financas/titulos.txt` | cinco títulos, um deles com isca e caixa alta | `titulo.py` |
| `financas/roteiro.txt` | um roteiro com publi identificada e tela final | `batidas.py`, `detectar.py` |
| `financas/video.srt` | a gravação bruta desse roteiro, com uma repetição de frase | `cortes.py`, `capitulos.py`, `trechos.py` |
| `financas/studio-conteudo.csv` | a exportação do Studio: 12 longos em queda (52 mil → 7,1 mil views) e 3 Shorts | `resultado.py` |
| `financas/historico.md` | o histórico do canal, no formato que as skills gravam | `resultado.py` |
| `financas/descricao.txt` | a descrição, com `#publi` na primeira linha (o certo, ao contrário do exemplo de culinária) | `descricao.py` |
| `financas/painel.html` | o painel dos dois canais de exemplo (culinária e finanças), gerado pelo `painel.py` | `painel.py` |

Para gerar o `painel.html` de novo (a data de geração muda): crie os dois
canais numa pasta temporária, copie as exportações e o histórico de cada um
para a pasta dele como `canal-publico.json` e `historico.md`, preencha o
`voz.md`, e rode `painel.py --saida exemplos/financas/painel.html`.

```bash
python3 skills/yt-roteiro/gancho.py exemplos/financas/ganchos.txt
python3 skills/yt-titulo/titulo.py exemplos/financas/titulos.txt
python3 skills/yt-roteiro/batidas.py exemplos/financas/roteiro.txt --alvo 2:30
python3 skills/yt-seo/descricao.py exemplos/financas/descricao.txt
python3 skills/yt-auditoria/resultado.py exemplos/financas/studio-conteudo.csv --historico exemplos/financas/historico.md
```

## O que você deve ver (finanças)

- **gancho.py**: o gancho "Por que o seu salário some no dia 10 se você ganha
  bem?" vence como FORTE (61), seguido de perto por "Você está perdendo R$ 400
  por mês sem perceber..." (60); o "Fala galera, beleza?..." fica em último.
- **titulo.py**: o título com "O SEGREDO QUE OS BANCOS NÃO QUEREM..." fica em
  último, com isca e caixa alta apontadas.
- **descricao.py**: passa (código 0), porque o `#publi` está na primeira linha.
- **resultado.py**: o canal está CAINDO — os longos caem de 52 mil para 7,1 mil
  views ao longo do ano, e a auditoria termina em UMA correção.

## Rodando tudo

Da raiz do repositório:

```bash
python3 skills/yt-roteiro/gancho.py exemplos/ganchos.txt
python3 skills/yt-titulo/titulo.py exemplos/titulos.txt
python3 skills/yt-roteiro/batidas.py exemplos/roteiro.txt --alvo 2:30
python3 skills/yt-edicao/cortes.py exemplos/video.srt
python3 skills/yt-capitulos/capitulos.py exemplos/video.srt --alvo 5
python3 skills/yt-retencao/retencao.py exemplos/retencao.csv --transcricao exemplos/video.srt
python3 skills/yt-shorts/trechos.py exemplos/video.srt --top 3
python3 skills/yt-seo/descricao.py exemplos/descricao.txt
python3 skills/yt-auditoria/resultado.py exemplos/studio-conteudo.csv --historico exemplos/historico.md
```

No Windows, troque `python3` por `python` e `/` por `\`.

## O que você deve ver

- **gancho.py**: o gancho "Você está batendo o bolo do jeito errado..." vence
  como FORTE; o "Fala galera... se inscreve no canal" fica em último.
- **titulo.py**: o título com "SEGREDO INCRÍVEL" e "assista até o final" fica em
  último, com isca, palavra vaga e caixa alta apontadas.
- **batidas.py**: erros de abertura de canal e de publi sem identificação no
  começo, e três pedidos no fim. Sai com código 1, porque há ERRO.
- **cortes.py**: um recomeço de frase, dois enchimentos e as pausas longas.
- **retencao.py**: um penhasco só, na leitura do patrocínio, com a fala daquele
  momento.
- **trechos.py**: dois Shorts; nenhum deles é a leitura do patrocínio.
- **descricao.py**: ERRO de publicidade, porque o link de afiliado não tem
  identificação antes do "...mais".
- **resultado.py**: no canal de exemplo, títulos "Eu Testei" ficam quase 3 vezes
  acima da mediana e "A Lista" abaixo dela.
