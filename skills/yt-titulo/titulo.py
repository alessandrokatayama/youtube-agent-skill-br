#!/usr/bin/env python3
"""
titulo.py - revisa o título e o texto da thumbnail de um vídeo do YouTube como
um par, antes de publicar.

O par é a unidade, não o título. Título que repete o texto da thumbnail
desperdiça metade da superfície de clique, e esse é o erro mais comum que o
script procura.

Tamanho: o YouTube corta o título por volta de 60 caracteres na busca do
computador e por volta de 40 na página inicial do celular. Os dois limites
aparecem porque são falhas diferentes: o corte do computador perde o fim, o do
celular pode perder o assunto. O limite duro do campo é 100 caracteres.

Série: um título no formato "A TRAGÉDIA DE POMPEIA: a cidade que..." tem um
prefixo de série antes dos dois-pontos. As maiúsculas do prefixo são marca, não
grito, e o aviso do celular olha se a promessa (o que vem depois dos
dois-pontos) sobrevive ao corte.

Uso
  python3 titulo.py --titulo "..." --thumb "SEM ACADEMIA"
  python3 titulo.py titulos.txt                 # um por linha, ranqueados
  python3 titulo.py titulos.txt --thumb "..."   # todos contra a mesma thumbnail
  python3 titulo.py --titulo "..." --json
"""

import argparse
import json
import os
import re
import sys
import unicodedata

def _regras(secao):
    """Números de plataforma de yt-canais/regras.json. Os valores de reserva valem se o arquivo sumir."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-canais", "regras.json"),
                  encoding="utf-8") as fh:
            return json.load(fh).get(secao, {})
    except (OSError, ValueError):
        return {}


_R = _regras("titulo")
DESKTOP, MOBILE, HARD = _R.get("corte_computador", 60), _R.get("corte_celular", 40), _R.get("limite", 100)
THUMB_MAX, CAPS_MAX = _R.get("palavras_thumbnail", 3), _R.get("palavras_caixa_alta", 2)

VAGUE = {"incrivel", "insano", "insana", "absurdo", "absurda", "surreal", "enorme", "gigante",
         "gigantesco", "definitivo", "definitiva", "revolucionario", "revolucionaria", "sensacional",
         "inacreditavel", "epico", "epica", "perfeito", "perfeita", "completo", "completa", "tudo",
         "poderoso", "poderosa", "bizarro", "chocante", "melhor", "segredo", "segredos", "magico",
         "fantastico", "impressionante", "brabo", "top"}
STOP = {"o", "a", "os", "as", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das", "pra",
        "pro", "para", "por", "em", "no", "na", "nos", "nas", "e", "ou", "e", "sao", "com", "sem",
        "seu", "sua", "seus", "suas", "voce", "vc", "meu", "minha", "eu", "isso", "este", "esta",
        "esse", "essa", "isto", "como", "que", "qual", "quando", "porque", "por", "se", "ja", "so",
        "mais", "menos", "muito", "ao", "aos", "te", "me", "nao"}
SPOKEN_NUMBERS = {"dois", "duas", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez",
                  "onze", "doze", "quinze", "vinte", "trinta", "cinquenta", "cem", "mil", "milhao",
                  "milhoes", "metade", "dobro"}
BAIT = ["assista até o final", "assiste até o final", "você não vai acreditar", "ninguém esperava",
        "chocante", "não clique", "olha o que aconteceu", "veja o que aconteceu", "até o fim"]
CAP_WORD = re.compile(r"^[A-ZÀ-Ý][a-zà-ÿ]{2,}$")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")


def fold(s):
    """Minúsculas e sem acento, para comparar 'VOCÊ' com 'voce'."""
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def words(t):
    return re.findall(r"[a-z0-9]+", fold(t))


def is_name(c):
    """'Ana', 'YouTube', 'iPhone' fora; 'IA' e 'CLT' (sigla curta) dentro; 'SEGREDO' (grito) fora."""
    if len(c) < 2 or not c[0].isalpha():
        return False
    if c.isupper():
        # sigla curta conta (IA, CLT, PIX); palavra comum em caixa alta não ("QUE", "OS", "NÃO")
        return len(c) <= 4 and fold(c) not in STOP and fold(c) not in {"nao", "sim", "voce", "vc", "ja", "so"}
    return c[0].isupper() and any(ch.islower() for ch in c[1:])


TITLE_STOP = {"De", "Do", "Da", "Dos", "Das", "No", "Na", "Nos", "Nas", "Em", "Com", "Pra", "Para",
              "Por", "Que", "Um", "Uma", "Os", "As", "E", "O", "A", "Ou", "Sem", "Seu", "Sua"}


def title_case(toks):
    """'Como Crescer No YouTube' é caixa de título: até a preposição vem maiúscula."""
    mid = [t.strip(".,!?:;\"'()|") for t in toks[1:]]
    if any(t in TITLE_STOP for t in mid):
        return True
    words_ = [t for t in mid if t and t[0].isalpha()]
    return bool(words_) and sum(1 for t in words_ if t[0].isupper()) / len(words_) > 0.8 and len(words_) >= 3


def names(t):
    """Palavras com maiúscula no meio da frase. Num Título Com Tudo Maiúsculo, não conta."""
    toks = t.split()
    if title_case(toks):
        return []
    out = []
    for i, x in enumerate(toks[1:], 1):
        if re.search(r"[.!?:|]$", toks[i - 1]):
            continue
        c = x.strip(".,!?:;\"'()|")
        if is_name(c):
            out.append(c)
    return out


SERIE = re.compile(r"^([^:]{3,45}):\s+(\S.*)$")


def serie(t):
    """'A TRAGÉDIA DE POMPEIA: A cidade...' -> ('A TRAGÉDIA DE POMPEIA', 'A cidade...').

    Só vale como prefixo de série quando o trecho antes dos dois-pontos tem até 7 palavras e
    pelo menos uma em maiúsculas ou com inicial maiúscula (nome do lugar, da série, do caso)."""
    m = SERIE.match(t)
    if not m:
        return None, t
    pre = m.group(1)
    toks = pre.split()
    if len(toks) > 7 or not any(w[:1].isupper() for w in toks):
        return None, t
    return pre, m.group(2)


ENCHIMENTO = {"ai", "hoje", "vou", "vai", "vamos", "falar", "aqui", "entao", "gente", "galera", "pessoal",
              "sobre", "video", "neste", "nesse", "assunto", "coisa", "coisas", "voces", "ver", "mostrar",
              "bem", "olha", "tipo", "fala"}


def conteudo(trecho):
    """Palavras que carregam assunto: não são enchimento, ou são número."""
    return [w for w in words(trecho) if (w not in STOP and w not in ENCHIMENTO) or w.isdigit()]


def check(title, thumb=None):
    t = " ".join(title.split())
    n = len(t)
    issues, good = [], []
    prefixo, promessa = serie(t)
    if n > HARD:
        issues.append(("tamanho", f"{n} caracteres - o limite do YouTube é {HARD}, não vai salvar"))
    elif n > DESKTOP:
        issues.append(("tamanho", f"{n} caracteres - a busca no computador corta perto de {DESKTOP}"))
    else:
        good.append(f"{n} caracteres, dentro do corte de {DESKTOP} do computador")
    if n > MOBILE:
        head = t[:MOBILE].rsplit(" ", 1)[0]
        if prefixo and len(head) > len(prefixo):
            visivel = head[len(prefixo) + 1:]
            if len(conteudo(visivel)) < 2:
                issues.append(("celular", f'no celular aparece mais ou menos "{head}..." - sobra só o nome da série; '
                                          "a promessa depois dos dois-pontos fica cortada"))
            else:
                good.append(f'no celular aparece "{head}...", com a série e o começo da promessa')
        elif prefixo:
            issues.append(("celular", f'no celular aparece mais ou menos "{head}..." - nem o prefixo da série cabe; '
                                      "encurte o prefixo"))
        elif len(conteudo(head)) < 3:
            issues.append(("celular", f'no celular aparece mais ou menos "{head}..." - o assunto não sobrevive ao corte'))
        else:
            good.append(f'no celular aparece "{head}...", com o assunto')
    if re.search(r"[<>]", t):
        issues.append(("caractere", "o YouTube não aceita < nem > no título"))
    caps = [w for w in (promessa if prefixo else t).split() if len(re.sub(r"\W", "", w)) > 2 and w.isupper()]
    if prefixo and any(w.isupper() and len(re.sub(r"\W", "", w)) > 2 for w in prefixo.split()):
        good.append(f'prefixo de série em maiúsculas ("{prefixo}") conta como marca, não como grito')
    if len(caps) > CAPS_MAX:
        issues.append(("grito", f"{len(caps)} palavras em maiúsculas - {CAPS_MAX} é o teto antes de parecer spam"))
    elif caps:
        good.append(f"{len(caps)} palavra em maiúsculas para ênfase")
    if len(EMOJI_RE.findall(t)) > 1:
        issues.append(("emoji", "mais de um emoji - cada um come caracteres do corte do celular"))
    bait = [b for b in BAIT if fold(b) in fold(t)]
    if bait:
        issues.append(("isca", f'"{bait[0]}" - o título promete o vídeo, não pede para assistir'))
    v = sorted({w for w in words(t) if w in VAGUE})
    if v:
        issues.append(("vago", f"{', '.join(v)} - troque por um número, um nome ou uma data"))
    nums = re.findall(r"R\$\s?\d[\d.,]*|\d[\d.,]*%?", t)
    spoken = [w for w in words(t) if w in SPOKEN_NUMBERS]
    nm = names(t)
    if nums or spoken:
        good.append(f"tem um número ({', '.join((nums + spoken)[:3])})")
    elif nm:
        good.append(f"tem um nome ({', '.join(nm[:2])})")
    else:
        issues.append(("sem-numero", "sem número, data ou nome - é a correção mais confiável que existe"))
    if t.endswith("?"):
        good.append("pergunta aberta no título")
    front = [w for w in words(t)[:3] if w not in STOP]
    if not front:
        issues.append(("na-frente", "as três primeiras palavras são enchimento - traga o assunto pra frente"))
    if thumb:
        tw, hw = set(words(t)) - STOP, set(words(thumb)) - STOP
        shared = tw & hw
        if shared:
            issues.append(("repete", f"a thumbnail repete o título em: {', '.join(sorted(shared))} - "
                                     "a thumbnail tem que dizer o que o título não diz"))
        else:
            good.append("thumbnail e título usam palavras diferentes")
        nthumb = len(re.findall(r"[\w$%]+", thumb))
        if nthumb > THUMB_MAX:
            issues.append(("thumb-longa", f"{nthumb} palavras na thumbnail - {THUMB_MAX} é o teto no tamanho do feed"))
    score = max(0, min(100, 100 - 14 * len(issues) + 4 * len(good)))
    return {"titulo": t, "thumb": thumb, "caracteres": n, "nota": score,
            "problemas": [{"tipo": k, "msg": m} for k, m in issues], "ok": good}


def show(r, out=sys.stdout):
    print(f'\n  "{r["titulo"]}"' + (f'   thumb: "{r["thumb"]}"' if r["thumb"] else ""), file=out)
    print(f"  {r['caracteres']} caracteres   nota {r['nota']}/100", file=out)
    for p in r["problemas"]:
        print(f"    x   {p['tipo']:<12} {p['msg']}", file=out)
    for m in r["ok"]:
        print(f"    ok               {m}", file=out)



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
    ap = argparse.ArgumentParser(description="Revisa título e thumbnail do YouTube como um par.")
    ap.add_argument("arquivo", nargs="?", help="arquivo com um título por linha")
    ap.add_argument("--titulo", help="um título só")
    ap.add_argument("--thumb", help="o texto da thumbnail")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.titulo:
        rows = [check(a.titulo, a.thumb)]
    elif a.arquivo and os.path.exists(a.arquivo):
        with open(a.arquivo, encoding="utf-8") as fh:
            rows = [check(l, a.thumb) for l in fh.read().splitlines() if l.strip()]
    else:
        ap.print_help()
        sys.exit(2)
    rows.sort(key=lambda r: -r["nota"])
    if a.json:
        print(json.dumps(rows if len(rows) > 1 else rows[0], indent=2, ensure_ascii=False))
        return
    for r in rows:
        show(r)
    print()


if __name__ == "__main__":
    main()
