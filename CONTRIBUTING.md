# Como contribuir

Obrigado por querer melhorar o pacote. Tudo aqui é em português do Brasil.

## Achou um erro

Abra uma [issue](../../issues/new/choose) com o modelo **"Um script não funcionou"**
e diga qual comando rodou, o que apareceu e o que esperava. Se o problema é um
arquivo do Studio que o script não leu, anexe um pedaço dele, **sem dados que
você não quer públicos** (troque títulos e números, se precisar: o formato é o
que importa).

## Tem uma ideia

Use o modelo **"Sugestão"**. As ideias que mais ajudam:

- uma fórmula de gancho que funciona no seu nicho e não está nas 22;
- um vício de texto de canal que o `/yt-humano` ainda não pega;
- uma regra de plataforma ou do CONAR que mudou (diga a fonte e a data).

## Mediu a nota do gancho no seu nicho

Se rodou o `calibrar.py medir`, abra uma issue com o modelo **"Calibragem"** e
cole o resultado (os números agregados bastam; não precisa dizer quais canais).
Com medições de vários nichos, o pacote pode ter faixas por nicho.

## Mandando código

1. Faça um fork e uma branch.
2. Rode os testes antes e depois: `python3 -m pip install pytest` e
   `python3 -m pytest tests`.
3. Mudou o comportamento de um script? Acrescente um teste e, se a saída mudou,
   atualize o exemplo em `exemplos/` e o `CHANGELOG.md`.
4. Mudou um número de plataforma? Ele mora em `skills/yt-canais/regras.json` e
   `regras.md`, e mais nenhum lugar. Atualize o `revisado_em` dos dois.

## As regras do pacote

- **Os scripts não têm dependências**: Python 3 puro, sem `pip install`. Uma
  exceção só entra como opcional.
- **Nada publica sozinho**: toda skill termina num bloco para copiar e na
  pergunta "publica assim, ou muda?".
- **Nada inventa número**: se falta um dado, a skill pergunta ou deixa
  `{{seu número}}`.
- **Nenhum canal real nos exemplos**: os testes conferem.
