#!/usr/bin/env python3
"""
gancho.py - dá nota para o gancho de um vídeo do YouTube antes de você gastar
um take com ele, e ranqueia um lote de opções entre si.

No YouTube o gancho são os primeiros 15 segundos. Cinco critérios, de 0 a 100,
e uma nota que é 60% a média e 40% o critério mais fraco. O peso no mais fraco
é de propósito: um gancho com quatro critérios fortes e um morto vaza no morto,
e a média esconde isso.

  CONCRETO     número, nome, data. Adjetivo grande não conta.
  DIREÇÃO      fala com alguém ("você") nas primeiras seis palavras.
  EM JOGO      o que custa continuar fazendo do jeito de hoje.
  CURIOSIDADE  uma pergunta aberta que a própria frase não fecha.
  TAMANHO      9 a 24 palavras: o que cabe em uns 10 segundos falados.

O QUE ISTO NÃO É: previsor de views. A versão original, em inglês, foi medida
em 74 ganchos reais (os primeiros 15 segundos de legenda automática, os 8
melhores e os 8 piores por views de cinco canais): separa bem gancho ruim de
propósito de gancho real, e quase não separa os acertos de um criador dos
erros do mesmo criador. Esta adaptação para o português já foi medida num
acervo brasileiro: em 1º de dezembro de 2026, 61 vídeos de cinco canais
brasileiros de tecnologia, ciência e notícias (ver `regras.json`, seção
`gancho`, e `regras.md`, "Nota do gancho"). A nota separa gancho real de
gancho ruim de propósito (AUC 0,92), mas quase não separa os vídeos mais
vistos dos menos vistos de um mesmo canal (AUC dentro do canal 0,60).
Nota baixa é motivo para olhar de novo; nota alta não é
promessa. Confie no gráfico de retenção mais do que neste script.

Uso
  python3 gancho.py ganchos.txt                 # um gancho por linha, ranqueados
  python3 gancho.py --gancho "uma frase só"     # avalia um gancho
  python3 gancho.py ganchos.txt --json
"""

import argparse
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
FORMULAS_PATH = os.path.join(HERE, "ganchos.json")

WORD_RE = re.compile(r"(?:R\$\s?)?[\w%'’-]+")
NUMBER_RE = re.compile(
    r"R\$\s?\d[\d.]*(?:,\d+)?(?:\s?(?:mil|k|mi|milhões|milhão|bi))?"
    r"|\b\d[\d.]*(?:,\d+)?\s?"
    r"(?:%|k\b|mil\b|mi\b|x\b|h\b|horas?\b|min\b|minutos?\b|seg\b|segundos?\b"
    r"|dias?\b|semanas?\b|mês\b|meses\b|anos?\b|reais\b|inscritos\b|views\b)?",
    re.IGNORECASE)
CAP_WORD = re.compile(r"^[A-ZÀ-Ý][a-zà-ÿ]{2,}$")

# Gancho falado diz o número por extenso: "trinta dias" é tão concreto quanto "30 dias".
# "Um/uma" e "primeiro" ficam de fora de propósito: são enchimento mais vezes do que quantidade.
SPOKEN_NUMBERS = {
    "zero", "dois", "duas", "três", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove",
    "dez", "onze", "doze", "quinze", "vinte", "trinta", "quarenta", "cinquenta", "sessenta",
    "setenta", "oitenta", "noventa", "cem", "cento", "duzentos", "trezentos", "quinhentos",
    "mil", "milhão", "milhões", "bilhão", "metade", "dobro", "triplo", "dobrei", "tripliquei",
}
MONEY_WORDS = {"reais", "real", "conto", "contos", "centavos", "faturei", "faturamento",
               "lucro", "salário", "prejuízo", "pix", "adsense"}

VAGUE = {"incrível", "incrivel", "insano", "insana", "absurdo", "absurda", "surreal", "enorme",
         "gigante", "gigantesco", "revolucionário", "revolucionária", "definitivo", "definitiva",
         "sensacional", "inacreditável", "épico", "épica", "perfeito", "perfeita", "poderoso",
         "poderosa", "bizarro", "chocante", "brabo", "braba", "top", "massa", "segredo", "segredos",
         "mágico", "mágica", "fantástico", "impressionante"}
FILLER = {"basicamente", "literalmente", "realmente", "simplesmente", "tipo", "muito", "muita",
          "galera", "pessoal", "gente", "hoje", "vídeo", "video", "canal", "inscreve", "inscreva",
          "inscrevam", "like", "sininho", "então", "entao", "né", "assim", "bom", "olha"}

STAKES = {
    "perder", "perdi", "perde", "perdendo", "perdeu", "perca", "desperdiçar", "desperdiçando",
    "jogando", "desistir", "desisti", "desistem", "desiste", "falhar", "falhei", "fracasso",
    "quebrar", "quebrei", "faliu", "custa", "custou", "custo", "custando", "risco", "perigo",
    "antes", "pare", "parar", "nunca", "jamais", "morrem", "morre", "morreu", "morto", "mata",
    "errado", "errada", "erro", "erros", "errando", "prejuízo", "multa", "golpe", "bloqueado",
    "desmonetizado", "desmonetizou", "strike", "banido", "caiu", "despencou", "flopou", "flop",
    "ninguém", "ninguem", "vazando", "vaza", "abandonam", "abandona", "saem", "sai", "cuidado",
    "atenção", "arrependo", "devia", "deveria", "ainda", "sem",
}
CURIOSITY = {"por", "porquê", "como", "qual", "quais", "quanto", "quando", "até", "antes",
             "mas", "ninguém", "ninguem", "quase", "exceto", "menos", "motivo", "verdade",
             "diferente", "escondido", "ninguém", "segredo"}
CLOSERS = re.compile(r"(?i)\b(?:porque|por isso|o que significa que|ou seja|que é por isso)\b")
WHY_Q = re.compile(r"(?i)\bpor que\b|\bpor quê\b")

IMPERATIVES = {"pare", "para", "não", "nunca", "olha", "olhe", "veja", "repara", "confere",
               "confira", "apaga", "apague", "testa", "teste", "copia", "copie", "rouba", "roube",
               "esquece", "esqueça", "troca", "troque", "corta", "corte", "faça", "faz"}

YOU_RE = re.compile(r"(?i)\b(?:você|voce|vc|cê|seu|sua|seus|suas|te|ti|contigo|tu|teu|tua|vocês)\b")

# Penalidades. Não são proibições: cada uma tira 12 pontos e aparece no relatório.
FLAGS = [
    (re.compile(r"(?i)^\s*(?:oi|olá|ola|e a[ií]|eai|fala,? (?:galera|pessoal|gente|turma)|bom dia|boa tarde|"
                r"boa noite|salve|sejam? (?:muito )?bem[- ]vind[oa]s?|bem[- ]vind[oa]s? de volta)\b"),
     "Saudação ou abertura de canal. O espectador clicou no título, não no cumprimento."),
    (re.compile(r"(?i)\b(?:se inscrev[ea]|inscreva-se|ativ[ae] o sininho|deix[ae] (?:o seu |seu |aquele )?like)\b"),
     "Pedido de inscrição no gancho. Ainda não foi merecido, e é a causa mais comum do penhasco dos 30s."),
    (re.compile(r"(?i)\b(?:n(?:ess|est)e vídeo|no vídeo de hoje|hoje (?:eu )?vou (?:falar|mostrar|ensinar)|"
                r"antes de começar|antes da gente começar|vamos falar sobre)\b"),
     "Preâmbulo. Diga a coisa, não que vai dizer a coisa."),
    (re.compile(r"(?i)^\s*(?:meu nome é|eu sou o|eu sou a|aqui é o|aqui é a)\b"),
     "Abre dizendo quem você é. Isso vem depois, se vier."),
]

FIX = {
    "CONCRETO": "troque um adjetivo por um número, um nome ou uma data",
    "DIREÇÃO": "diga 'você' nas seis primeiras palavras",
    "EM JOGO": "diga o que custa para a pessoa continuar fazendo do jeito de hoje",
    "CURIOSIDADE": "corte a metade da frase que responde a si mesma",
    "TAMANHO": "9 a 24 palavras. Leia em voz alta e pare onde o fôlego acaba",
}
PROPS = ["CONCRETO", "DIREÇÃO", "EM JOGO", "CURIOSIDADE", "TAMANHO"]


def clamp(n):
    return int(max(0, min(100, round(n))))


def normalize(text):
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", text)          # 18.000 -> 18000
    return re.sub(r"R\$\s+(?=\d)", "R$", t)


def words(text):
    return WORD_RE.findall(normalize(text))


def low(text):
    return [w.lower().strip("'’-") for w in words(text)]


TITLE_STOP = {"De", "Do", "Da", "Dos", "Das", "No", "Na", "Nos", "Nas", "Em", "Com", "Pra", "Para",
              "Por", "Que", "Um", "Uma", "Os", "As", "E", "O", "A", "Ou", "Sem", "Seu", "Sua"}


def title_case(toks):
    """'Como Crescer No YouTube' é caixa de título: até a preposição vem maiúscula."""
    mid = [t.strip(".,!?:;\"'()|") for t in toks[1:]]
    if any(t in TITLE_STOP for t in mid):
        return True
    words_ = [t for t in mid if t and t[0].isalpha()]
    return bool(words_) and sum(1 for t in words_ if t[0].isupper()) / len(words_) > 0.8 and len(words_) >= 3


def proper_nouns(text):
    """Palavras com maiúscula que não abrem frase. Num título Com Tudo Maiúsculo, não conta."""
    toks = text.split()
    if title_case(toks):
        return []
    out = []
    for i, t in enumerate(toks):
        if i == 0 or re.search(r"[.!?:]$", toks[i - 1]):
            continue
        clean = t.strip(".,!?:;\"'()")
        if CAP_WORD.match(clean) or (clean.isupper() and len(clean) >= 2 and clean.isalpha()):
            out.append(clean)
    return out


def specificity(text):
    w = low(text)
    if not w:
        return 0
    nums = [n for n in NUMBER_RE.findall(normalize(text)) if n.strip()]
    spoken = [x for x in w if x in SPOKEN_NUMBERS or x in MONEY_WORDS]
    vague = sum(1 for x in w if x in VAGUE)
    filler = sum(1 for x in w if x in FILLER)
    s = 34 + (len(nums) + len(spoken)) * 22 - vague * 16 - filler * 5
    s += min(18, 6 * len(proper_nouns(text)))
    return clamp(s)


def address(text):
    n = len(YOU_RE.findall(text))
    first6 = " ".join(text.split()[:6])
    first = 30 if YOU_RE.search(first6) else 0
    w = low(text)
    imperative = 20 if w and w[0] in IMPERATIVES else 0
    return clamp(26 + n * 20 + first + imperative)


def stakes(text):
    n = sum(1 for x in set(low(text)) if x in STAKES)
    concrete = 14 if NUMBER_RE.search(normalize(text)) and any(c.isdigit() for c in text) else 0
    return clamp(22 + n * 26 + concrete)


def curiosity(text):
    w = low(text)
    n = sum(1 for x in w if x in CURIOSITY) + len(WHY_Q.findall(text))
    q = 18 if text.strip().endswith("?") else 0
    closed = -18 if CLOSERS.search(text) else 0       # gancho que se responde não tem pergunta aberta
    return clamp(24 + n * 17 + q + closed)


def brevity(text):
    n = len(words(text))
    if n == 0:
        return 0
    if 9 <= n <= 24:
        return 100
    if n < 9:
        return max(30, 100 - (9 - n) * 11)
    return max(10, 100 - (n - 24) * 7)


def load_formulas(path=FORMULAS_PATH):
    try:
        with open(path, encoding="utf-8") as fh:
            hooks = json.load(fh)["hooks"]
    except (OSError, ValueError, KeyError):
        return []
    return [(h["id"], h["name"], [re.compile(p, re.IGNORECASE) for p in h["match"]]) for h in hooks]


FORMULAS = load_formulas()


def classify(text, formulas=None):
    """A fórmula com mais padrões encontrados; no empate, a que vem primeiro no ganchos.json."""
    best, hits = None, 0
    for fid, name, pats in (FORMULAS if formulas is None else formulas):
        n = sum(1 for p in pats if p.search(text))
        if n > hits:
            best, hits = (fid, name), n
    return (best[0], best[1], hits) if best else (None, "sem fórmula", 0)


def _faixas():
    """FORTE e OK vêm de yt-canais/regras.json (seção gancho) quando o calibrar.py gravou uma medição.

    Se o arquivo sumir ou estiver ilegível, volta o padrão brasileiro medido em
    1º de dezembro de 2026 (61 vídeos, 5 canais: FORTE 40, OK 30) — nunca os
    72/55 do original em inglês, que não valem para este pacote.
    """
    try:
        with open(os.path.join(HERE, "..", "yt-canais", "regras.json"), encoding="utf-8") as fh:
            g = json.load(fh).get("gancho", {})
        return int(g.get("forte", 40)), int(g.get("ok", 30))
    except (OSError, ValueError, TypeError):
        return 40, 30


FORTE, OK = _faixas()


def faixas_do(canal=None, nicho=None):
    """Faixas do canal ou do nicho (calibragem do usuário, se houver), pelo canais.py."""
    if not canal and not nicho:
        return {"forte": FORTE, "ok": OK, "nicho": None, "origem": "medição geral do pacote"}
    sys.path.insert(0, os.path.join(HERE, "..", "yt-canais"))
    try:
        import canais                                                    # noqa: E402
    finally:
        sys.path.pop(0)
    return canais.faixas_gancho(canal=canal, nicho=nicho)


def band(v, faixas=None):
    forte, ok = (faixas["forte"], faixas["ok"]) if faixas else (FORTE, OK)
    return "FORTE" if v >= forte else "OK" if v >= ok else "FRACO"


def score(text, faixas=None):
    parts = {"CONCRETO": specificity(text), "DIREÇÃO": address(text), "EM JOGO": stakes(text),
             "CURIOSIDADE": curiosity(text), "TAMANHO": brevity(text)}
    flags = [msg for pat, msg in FLAGS if pat.search(text)]
    vals = list(parts.values())
    verdict = clamp(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals) - 12 * len(flags))
    fid, name, hits = classify(text)
    return {"gancho": text.strip(), "criterios": parts, "nota": verdict, "faixa": band(verdict, faixas),
            "formula_id": fid, "formula": name, "padroes": hits, "alertas": flags,
            "mais_fraco": min(PROPS, key=lambda k: parts[k]),
            "palavras": len(words(text))}


def report(r, out=sys.stdout):
    t = r["gancho"]
    print(f"\n  {t}", file=out)
    print(f"  {'-' * min(72, max(20, len(t)))}", file=out)
    for k in PROPS:
        v = r["criterios"][k]
        print(f"    {k:<12} {v:3d}  {'#' * (v // 5)}", file=out)
    print(f"    {'NOTA':<12} {r['nota']:3d}  {r['faixa']}", file=out)
    if r["padroes"]:
        print(f"    fórmula      {r['formula']}  ({r['padroes']} padrão(ões) encontrado(s))", file=out)
    else:
        print("    fórmula      nenhuma encontrada - costuma ser resumo, não gancho", file=out)
    print(f"    mais fraco   {r['mais_fraco']} - {FIX[r['mais_fraco']]}", file=out)
    for a in r["alertas"]:
        print(f"    alerta       {a}", file=out)



def _avisar_revisao():
    """Avisa (no stderr) se as regras do pacote passaram da data de revisão."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-canais"))
        import canais                                                    # noqa: E402
        canais.avisar_revisao()
    except Exception:                                                    # o aviso nunca derruba a ferramenta
        pass


def main():
    _avisar_revisao()
    ap = argparse.ArgumentParser(description="Dá nota para o gancho de um vídeo do YouTube em cinco critérios.")
    ap.add_argument("entrada", nargs="?", default="-", help="arquivo com um gancho por linha, ou - para stdin")
    ap.add_argument("--gancho", help="avalia um único gancho passado na linha de comando")
    ap.add_argument("--canal", help="usa as faixas do nicho deste canal (calibradas pelo usuário, se houver)")
    ap.add_argument("--nicho", help="usa as faixas deste nicho (ver canais.py nichos)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    faixas = faixas_do(args.canal, args.nicho)

    if args.gancho:
        lines = [args.gancho]
    else:
        if args.entrada != "-" and not os.path.exists(args.entrada):
            print(f"arquivo não encontrado: {args.entrada}", file=sys.stderr)
            sys.exit(2)
        raw = sys.stdin.read() if args.entrada == "-" else open(args.entrada, encoding="utf-8").read()
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        print("nada para avaliar", file=sys.stderr)
        sys.exit(2)

    rows = sorted((score(l, faixas) for l in lines), key=lambda r: -r["nota"])
    if args.json:
        print(json.dumps(rows if len(rows) > 1 else rows[0], indent=2, ensure_ascii=False))
        return
    if args.canal or args.nicho:
        print(f"\n  faixas: OK {faixas['ok']}, FORTE {faixas['forte']} - {faixas['origem']}")
    for r in rows:
        report(r)
    if len(rows) > 1:
        print(f"\n  vencedor: {rows[0]['gancho']}  ({rows[0]['nota']}, {rows[0]['faixa']})")
        if rows[0]["nota"] < faixas["ok"]:
            print(f"  Nenhum passou de {faixas['ok']}. Você ainda não tem o gancho; edição nenhuma resolve isso.")
    print()


if __name__ == "__main__":
    main()
