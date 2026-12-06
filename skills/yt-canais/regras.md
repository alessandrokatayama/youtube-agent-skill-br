# regras.md

revisado_em: 2026-12-05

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

## Título, thumbnail e spam

- **Clickbait enganoso é contra as regras**, não só ruim para o canal: a
  política de spam do YouTube proíbe título, thumbnail ou descrição usados para
  enganar, quando o vídeo não entrega o que prometem. Pode tirar o vídeo do ar e
  render aviso.
- **Pedir like, comentário ou inscrição é permitido.** O que é proibido é dar
  recompensa em troca (sorteio para quem se inscrever, brinde por like), usar
  robô, "inscreva-se no meu que eu me inscrevo no seu" e comentário repetido em
  massa. O pacote corta o pedido de inscrição do começo do vídeo por retenção,
  não por regra.
- Conteúdo feito só para levar o público para fora do YouTube também é spam.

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

**Até 31 de janeiro de 2027:** **1.000 inscritos** mais **4.000 horas** de
exibição pública válidas nos últimos 12 meses, ou **1.000 inscritos** mais
**10 milhões** de views válidas de Shorts nos últimos 90 dias.

**A partir de 1º de fevereiro de 2027, para quem ainda vai entrar:** continuam
**1.000 inscritos**, mas a receita de anúncios passa a exigir **8.000 horas** em
365 dias ou **20 milhões** de views válidas de Shorts em 90 dias. Os recursos de
apoio dos fãs e de compras continuam com a régua de entrada de hoje.

**Para quem já está no programa:** não sai, mas a partir de 1º de fevereiro de
2027 só recebe receita de Shorts com **10 milhões** de views válidas de Shorts
nos últimos 90 dias (a receita dos vídeos longos continua). É preciso aceitar os
termos novos no Studio até **31 de janeiro de 2027**.

Também pede verificação em duas etapas, nenhum aviso ativo das diretrizes e
AdSense vinculado. Confira sempre no Studio, em Ganhar dinheiro.

## Conteúdo que não monetiza (conteúdo inautêntico)

A política de monetização não paga canal que tem "demais" de três tipos de
conteúdo (esclarecida em julho de 2026, vale para todo canal do programa, feito
ou não com IA):

- **Genérico ou repetitivo:** vídeos com cara de modelo pronto, que variam pouco
  entre si, com pouco comentário ou valor educativo: slideshow de imagens,
  história com o mesmo roteiro e o mesmo final, vídeos de IA feitos em série sem
  o olhar de quem cria.
- **Feito para chocar:** fórmula emocional manipuladora, tema perturbador
  repetido sem narrativa, clipes de IA costurados sem história, imagem falsa
  realista de tragédia ou de morte de famoso.
- **Persona de IA como especialista em tema sensível:** personagem de IA que se
  apresenta como médico, advogado, consultor financeiro ou comentarista político
  e dá conselho. Personagem de IA em geral é permitido.

O que protege um canal: um ponto de vista próprio e uma transformação real em
cada vídeo, não só a troca do assunto num molde.

## Conteúdo de marca (publi no YouTube)

- Conteúdo influenciado por uma marca em troca de algo de valor precisa ser
  declarado no Studio: **"Contém promoção paga"** (computador: Mostrar mais;
  celular: Mostrar mais, Produtos, promoção paga e marcas). O YouTube põe o aviso
  no começo do vídeo, mas a responsabilidade de deixar claro continua sendo de
  quem cria.
- **O YouTube detecta conteúdo de marca não declarado** e pode rotular, tirar o
  vídeo do ar e afetar a monetização do canal. A política vale para o vídeo
  inteiro, para Shorts, descrição, comentários e lives.
- **Proibido** como publi: drogas recreativas, armas e munição, software de
  invasão, produto falsificado, venda de trabalho acadêmico, entre outros.
  **Restrito** (exige parceiro certificado pelo Google e respeito a idade e país):
  bebida alcoólica, serviço financeiro, saúde e medicamento, aposta e política.
- Vídeo com conteúdo de marca sai do YouTube Kids.


## Conteúdo feito com IA

**Precisa declarar** (Studio, no envio: Atributos, "Uso de IA", Sim) quando o
resultado parece real: uma pessoa real dizendo ou fazendo o que não fez, imagem
alterada de um fato ou lugar real, cena realista que nunca aconteceu, e música
feita com IA quando a música é o foco do vídeo.

**Não precisa declarar:** roteiro, título, thumbnail, legenda e ideia feitos com
ajuda de IA (é o que este pacote faz), conteúdo claramente irreal ou animado,
retoque leve (filtro, cor, luz, fundo desfocado, limpeza de áudio) e a sua própria
voz clonada para narração ou dublagem.

Desde maio de 2026 o YouTube **detecta sozinho** uso significativo de IA
realista e rotula mesmo sem declaração; o rótulo fica logo abaixo do vídeo (nos
Shorts, por cima). Segundo o YouTube, o rótulo sozinho não muda recomendação nem
monetização. Personagem realista feito com IA: declare. Na dúvida, declare, e
siga a transparência que a skill de persona do canal define.

## Dublagem automática e outros idiomas

- **O que é:** o YouTube gera faixas de áudio dubladas por IA. Em 2026 passou a
  valer para todos os canais, em 27 idiomas. Vídeo em português é dublado para
  inglês (com fala expressiva, que imita o tom de quem fala) e espanhol.
- **Vem ligada por padrão** para quem tem acesso. Para desligar, ou para revisar
  antes de publicar: app do YouTube Studio, foto do perfil, Configurações,
  Conteúdo, Dublagem automática ("Publicar manualmente"). No computador, as
  dublagens ficam em Conteúdo, Idiomas, onde dá para ouvir, publicar,
  despublicar ou apagar.
- **Não dá para editar a dublagem.** Tradução errada se corrige mudando o idioma
  original do vídeo, e a dublagem é refeita.
- **O vídeo dublado aparece como "dublado automaticamente"** na descrição, e o
  espectador escolhe o idioma ou desliga a dublagem nas preferências dele.
- **Não é dublado:** vídeo com mais de 120 minutos, com pouca ou nenhuma fala,
  com fala rápida demais, em idioma não reconhecido, ou com conteúdo protegido
  por direitos autorais.
- **Sincronia labial** ainda é experimental, para alguns canais.
- **Título e descrição** não vêm da dublagem. Escreva a tradução em Conteúdo,
  Idiomas, Adicionar idioma: o título traduzido por você leva a promessa e o tom,
  e a tradução automática, quando aparece, não.
- **Quando vale:** fala com assunto que interessa fora do Brasil (história,
  ciência, tutorial, tecnologia, viagem). **Quando atrapalha:** humor com
  trocadilho, assunto muito local, e persona ou apresentador cuja voz é a marca.
- **Thumbnail com texto em português** aparece igual em todos os idiomas: para
  um público de fora, a imagem tem de falar sozinha.
- **Na auditoria**, as visualizações de um canal dublado somam públicos de
  vários idiomas. Antes de comparar um vídeo com outro, veja se os dois tinham
  dublagem, e use as Análises do Studio por país e por idioma, quando houver.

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

## Fontes

Conferidas em 5 de dezembro de 2026. Os links do Programa de Parcerias 2027
foram reconferidos em 6 de dezembro de 2026; o detalhe por fonte está em
`SOURCES.md`, na raiz do pacote.

- Programa de Parcerias, requisitos: https://support.google.com/youtube/answer/72851
- Mudanças do Programa de Parcerias em 2027: https://support.google.com/youtube/answer/12843009
  (anúncio oficial do YouTube, 11 de agosto de 2026, também em
  https://blog.google/intl/en-mena/product-updates/connect-communicate/new-opportunities-to-earn-and-changes-to-the-youtube-partner-program/)
- Conteúdo inautêntico (julho de 2026): https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/
- Conteúdo de marca: https://support.google.com/youtube/answer/17596007
- Declaração de conteúdo alterado ou sintético: https://support.google.com/youtube/answer/14328491
- Rótulos de IA (maio de 2026): anúncio do YouTube de 27 de maio de 2026. O link
  antigo (`blog.youtube` sem `.com`) estava quebrado e foi removido; a URL
  canônica do blog oficial não foi confirmada nesta revisão — ver `SOURCES.md`.
- Spam, práticas enganosas e golpes: https://support.google.com/youtube/answer/2801973
- Shorts de até 3 minutos: https://support.google.com/youtube/answer/15424877
- Dublagem automática: https://support.google.com/youtube/answer/15569972
- Dublagem automática para todos, em 27 idiomas (2026): https://www.indiatvnews.com/technology/news/youtube-auto-dubbing-feature-expands-to-all-users-now-supports-27-languages-2026-02-05-1029070
- Guia do CONAR para influenciadores (junho de 2026): https://www.contabeis.com.br/artigos/77061/conar-novas-regras-para-influenciadores-e-ia-a-partir-de-1o-de-junho/
