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
