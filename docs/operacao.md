# Operação — a cadência do canal com este pacote

O pacote não é um projeto para abrir uma vez: é uma rotina. Esta é a cadência
mínima que mantém as ferramentas honestas.

## Toda semana (30 a 60 minutos)

1. **Exporte o Studio** (ou rode `painel.py --atualizar`, que baixa os dados
   públicos): conteúdo do canal e retenção dos vídeos novos. Sem a exportação,
   o `resultado.py` e o `retencao.py` leem o mês passado.
2. **Rode o painel**: `python3 skills/yt-canais/painel.py`. Comece pelo canal
   com a ação mais urgente ("Atrasado", "Caindo").
3. **Planeje a semana** com o `/yt-plano` e valide com
   `python3 skills/yt-plano/plano.py plano.json` antes de prometer as horas.
4. **Responda os comentários** com o `/yt-resposta` (ou
   `responder.py comentarios.txt --canal lia`, que separa as cinco pilhas e diz
   qual fixar). Respostas das primeiras horas é que viram conversa.
5. **Confira a nota** dos vídeos que fizeram 7 dias: `conferir.py` cruza a nota
   do gancho e do título com o resultado. Com 12 vídeos conferidos,
   `--gravar-faixas` grava as faixas próprias do canal.

## Todo mês

1. **Auditoria**: `/yt-auditoria` no canal próprio (e, se quiser, num canal
   público do nicho). É onde aparece se a embalagem ou o assunto que mudou.
2. **Swipe do nicho**: `/yt-viral`, com Shorts e longos separados. Um nicho que
   você não olha há um mês já mudou de formato.
3. **Recalibre se o nicho mudou**: se os vídeos do mês não se parecem com os
   do acervo, rode `calibrar.py nicho <nicho>` de novo. As faixas ficam na sua
   pasta (`~/.claude/youtube-br/calibragem/`), não no pacote.
4. **Confira as regras**: `canais.py nicho` avisa quando `regras.json` ou
   `nichos.json` passam de seis meses sem revisão. Confira as fontes em
   `SOURCES.md` e atualize `revisado_em` nos dois arquivos.

## Quando reexportar o Studio

- Depois de publicar (o vídeo novo só entra na próxima exportação).
- Aos 7 e aos 28 dias de cada vídeo, para o `conferir.py` (é o que diz se a
  nota ajuda neste canal).
- Quando o painel disser "sem dados" ou os números parecerem velhos.

## Quando recalibrar

- O nicho nunca foi medido (as faixas que valem são as gerais, 40/30).
- O canal mudou de assunto, de formato ou de público.
- O `conferir.py` disser "NÃO AJUDA" duas vezes seguidas: a nota pode estar
  calibrada para um canal que não é mais o seu.
- Para medir um nicho novo, veja `skills/yt-roteiro/calibragem-todos.json`:
  ele guarda a medição geral e os próximos nichos a medir (culinária,
  finanças, educação).

## Benchmark mensal (automático)

Toda primeira segunda do mês, o workflow `calibragem-mensal.yml` roda
`calibrar.py medir` no acervo-semente do pacote e confere a AUC
dentro-do-canal. Com menos de 60 vídeos, ele só diz "SEMENTE — sem veredito":
o acervo do pacote é teste do pipeline, não medição. Para um veredito de
verdade, meça o seu nicho (`calibrar.py nicho <nicho>`) e mande o
`calibragem-todos.json` para quem mantém o pacote.

## Lançar uma versão

1. Atualize o `CHANGELOG.md` (a entrada da versão nova fica no topo, com data).
2. Alinhe a versão em `.claude-plugin/plugin.json` (um teste falha se divergir).
3. Rode os testes e o lint: `python3 -m pytest -q` e `ruff check skills/ tests/ app/ verificar.py yt.py empacotar.py`.
4. Abra o PR, revise, faça o merge e crie a tag `vX.Y.Z` na main.
5. Gere os ZIPs (`python3 empacotar.py`) e publique a versão no GitHub com o
   `instalar.bat` e os 13 ZIPs anexados:
   `gh release create vX.Y.Z instalar.bat dist/*.zip --title "vX.Y.Z" --notes "..."`.
   Os links "releases/latest/download/instalar.bat" do README e do guia sempre
   apontam para a versão mais nova.
