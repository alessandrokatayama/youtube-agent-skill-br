# regras.md

revisado_em: 2026-12-01

As regras de plataforma e de publicidade que este pacote usa, num lugar só.
Regra de plataforma envelhece: as skills citam este arquivo em vez de repetir os
números, e os scripts leem os números de `regras.json`, ao lado. Quando algo
mudar, corrija aqui e no `regras.json`, troque o `revisado_em` nos dois e rode os
testes. Os testes falham quando a revisão passa de seis meses, de propósito.

Se algo aqui contradiz o que o YouTube ou o CONAR estiverem fazendo quando você
ler, eles estão certos. Isto não é assessoria jurídica.

## Publicidade (CONAR)

O guia de publicidade por influenciadores do CONAR em vigor desde 1º de junho de
2026:

- **É publicidade** quando existe um arranjo entre marca e criador e algum
  benefício, mesmo não financeiro: vídeo pago, permuta, presente com acordo de
  divulgação, embaixador, e **link de afiliado ou cupom com comissão**.
- **A identificação é ostensiva**: visível em primeiro plano, sem depender de
  clicar em "...mais" ou de qualquer outra ação. Termos claros como "#publi" ou
  "#publicidade", ou a ferramenta nativa da plataforma.
- **Presente sem acordo** ("mensagem ativada") pode não ser publicidade, mas a
  relação deve ser dita quando puder influenciar a mensagem.
- **Avatar, personagem virtual e conteúdo feito com IA** seguem as mesmas
  regras.
- **Conteúdo para criança e adolescente** pede identificação ainda mais
  inequívoca.

No YouTube isso vira três lugares: no próprio vídeo, falado ou na tela, nos
primeiros 30 segundos; na primeira linha da descrição; e "Contém promoção paga"
marcado nos detalhes do vídeo quando ele mostra ou cita o produto. Cada Short
cortado de um vídeo publi precisa da própria identificação.

## Título e thumbnail

- O título corta perto de **60 caracteres** na busca do computador e perto de
  **40** na página inicial do celular. O campo aceita **100**.
- Título e descrição não aceitam `<` nem `>`.
- **Testar e comparar** (Studio, computador, recursos avançados ativados): até
  três títulos, thumbnails ou pares; o vencedor é decidido pelo tempo de
  exibição. Shorts, estreias e lives agendadas não entram; vídeo marcado como
  feito para crianças, privado ou para maiores também não.

## Descrição, hashtags e tags

- Descrição: até **5.000 caracteres**. O que aparece antes do "...mais" é mais
  ou menos as duas primeiras linhas (varia com a tela).
- Hashtags: o YouTube mostra até **3** acima do título, escolhidas entre as da
  descrição; com **mais de 60**, ignora todas. Hashtag não tem espaço; com e
  sem acento são hashtags diferentes.
- Tags: até **500 caracteres** no total. Sinal fraco; tag sem relação com o
  vídeo é contra as regras.

## Capítulos

O primeiro em **0:00**, pelo menos **3**, cada um com no mínimo **10 segundos**,
em ordem crescente. Se quebrar qualquer uma, o bloco não vira capítulo.

## Shorts

- Duração de até **3 minutos**.
- Desde **31 de março de 2025**, a view de Short conta a cada vez que ele começa
  a tocar ou repete. A monetização e a elegibilidade continuam usando
  "visualizações engajadas". Por isso Short e vídeo longo nunca entram na mesma
  mediana.

## Monetização (Programa de Parcerias)

**1.000 inscritos** mais **4.000 horas** de exibição pública válidas nos últimos
12 meses, ou **1.000 inscritos** mais **10 milhões** de views válidas de Shorts
nos últimos 90 dias. Também pede verificação em duas etapas, nenhum aviso ativo
das diretrizes e AdSense vinculado. O YouTube muda esses números: confira no
Studio, em Ganhar dinheiro.

## Conteúdo feito com IA

O YouTube pede que conteúdo realista feito ou alterado com IA seja declarado no
envio. Personagem feito com IA continua precisando dessa declaração e da
transparência que a skill de persona do canal define.

## Brasil

- Horário de Brasília (UTC-3) é o padrão. O país não tem horário de verão desde
  2019. Outros fusos: Fernando de Noronha (UTC-2), Manaus e Cuiabá (UTC-4), Rio
  Branco (UTC-5).

## Nota do gancho

Faixas medidas em dezembro de 2026 pelo `calibrar.py`, em 61 vídeos de cinco canais
brasileiros de tecnologia, ciência e notícias: **OK a partir de 30**, **FORTE a partir de 40**.
A nota separa gancho real de gancho ruim de propósito (AUC 0,92), mas pouco separa os
vídeos mais vistos dos menos vistos de um mesmo canal (0,60). Recalibre no seu nicho.

## Roteiro

Valores de trabalho do pacote, não regras do YouTube: 150 palavras por minuto
de fala, gancho de 15 segundos, virada até 0:45 e identificação de publi até
0:30.
