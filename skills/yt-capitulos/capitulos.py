#!/usr/bin/env python3
"""
capitulos.py - capítulos do YouTube a partir de uma transcrição com tempo.

Imprime um bloco para colar na descrição. As regras do próprio YouTube são
conferidas aqui em vez de presumidas: a lista começa em 0:00, tem pelo menos
três capítulos, cada um tem no mínimo 10 segundos, e os tempos sobem em ordem.
Um bloco que quebra qualquer uma dessas não vira capítulo nenhum, e o YouTube
não avisa. Por isso o script confere.

As divisões vêm das pausas que você realmente fez entre um assunto e outro,
pontuadas pelo tamanho da pausa e por quanto o vocabulário muda de um lado
para o outro. Os títulos que ele sugere são as palavras do assunto: rascunho
para reescrever, não título pronto.

Uso
  python3 capitulos.py transcricao.srt                 # ou .vtt / .json do Whisper
  python3 capitulos.py transcricao.srt --alvo 8 --json
  python3 capitulos.py --validar descricao.txt         # confere um bloco já escrito
"""

import argparse
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-edicao"))
from cortes import load  # noqa: E402  (o mesmo leitor de legenda, uma implementação só)

def _regras(secao):
    """Números de plataforma de yt-canais/regras.json. Os valores de reserva valem se o arquivo sumir."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-canais", "regras.json"),
                  encoding="utf-8") as fh:
            return json.load(fh).get(secao, {})
    except (OSError, ValueError):
        return {}


_R = _regras("capitulos")
MIN = float(_R.get("segundos_minimos", 10))
MIN_COUNT = int(_R.get("minimo", 3))

STOP = set("""
a o as os um uma uns umas de do da dos das no na nos nas em por pra pro para com sem sob sobre
e ou mas se que quem qual quais quando onde como porque porquê então entao aí ai né ne tá ta
eu tu ele ela nós nos vocês voces você voce vc eles elas me te se lhe nos meu minha meus minhas
seu sua seus suas nosso nossa isso isto aquilo esse essa este esta esses essas estes estas aquele
aquela é era foi ser ser estar está estou tava estava tem ter tenho tinha vai vou vamos fazer faz
fiz feito muito muita muitos muitas mais menos bem tudo todo toda todos todas nada coisa coisas
aqui ali lá agora hoje ainda já só também tipo assim gente pessoal galera sim não nao pode posso
dá dar ver olha sabe acho certo bom boa vez vezes cada outro outra mesmo mesma porque depois antes
""".split())


def fold(w):
    w = unicodedata.normalize("NFD", w.lower())
    return "".join(c for c in w if unicodedata.category(c) != "Mn")


def keywords(text):
    """Palavras de conteúdo, com acento preservado para exibir e comparação sem acento."""
    out = {}
    for w in re.findall(r"[a-zà-ÿ']{4,}", text.lower()):
        if fold(w) not in STOP_FOLD:
            out.setdefault(fold(w), w)
    return out


STOP_FOLD = {fold(s) for s in STOP}


def mmss(t):
    t = int(t)
    h, m, s = t // 3600, (t % 3600) // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def parse_label(s):
    p = [int(x) for x in s.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


def validate(entries, duration=None):
    """entries: [(segundos, título)]. Devolve a lista de problemas (vazia = vale)."""
    problems = []
    if len(entries) < MIN_COUNT:
        problems.append(f"só {len(entries)} capítulo(s) - o YouTube exige pelo menos {MIN_COUNT}")
    if not entries or entries[0][0] != 0:
        problems.append("o primeiro capítulo tem que ser 0:00")
    for (t0, a), (t1, b) in zip(entries, entries[1:]):
        if t1 <= t0:
            problems.append(f"{mmss(t1)} não vem depois de {mmss(t0)} - os tempos têm que subir")
        elif t1 - t0 < MIN:
            problems.append(f'"{a}" tem {t1 - t0:.0f}s - o mínimo é {MIN:.0f}s')
    if duration and entries and duration - entries[-1][0] < MIN:
        problems.append(f'o último capítulo ("{entries[-1][1]}") tem menos de {MIN:.0f}s')
    return problems


def from_description(text):
    """Lê linhas tipo '0:00 Abertura' ou '1:02:10 - Fechamento' de uma descrição."""
    out = []
    for line in text.splitlines():
        m = re.match(r"^\s*(?:\(|\[)?((?:\d{1,2}:)?\d{1,2}:\d{2})(?:\)|\])?\s*[-–—:|]?\s*(.+)$", line)
        if m:
            out.append((parse_label(m.group(1)), m.group(2).strip()))
    return out


def chapters(cues, target=7):
    dur = cues[-1][1]
    cand = []
    for i in range(1, len(cues)):
        gap = cues[i][0] - cues[i - 1][1]
        before = " ".join(c[2] for c in cues[max(0, i - 12):i])
        after = " ".join(c[2] for c in cues[i:i + 12])
        kb, ka = set(keywords(before)), set(keywords(after))
        shift = 1 - (len(kb & ka) / len(kb | ka)) if (kb | ka) else 0
        cand.append((gap * 1.6 + shift * 3.2, cues[i][0], i))
    cand.sort(reverse=True)
    picked = [0.0]
    for _, t, _i in cand:
        if len(picked) >= target:
            break
        if all(abs(t - p) >= MIN for p in picked) and dur - t >= MIN:
            picked.append(t)
    picked.sort()
    result = []
    for n, t in enumerate(picked):
        end = picked[n + 1] if n + 1 < len(picked) else dur
        text = " ".join(c[2] for c in cues if c[0] >= t and c[1] <= end)
        kw = keywords(text)
        low = fold(text)
        ranked = sorted(kw, key=lambda k: -low.count(k))
        title = " ".join(kw[k].capitalize() for k in ranked[:3]) or "Seção"
        result.append({"inicio": round(t, 2), "rotulo": mmss(t), "titulo_rascunho": title,
                       "segundos": round(end - t, 2)})
    return result, dur


def main():
    ap = argparse.ArgumentParser(description="Capítulos do YouTube a partir de uma transcrição.")
    ap.add_argument("transcricao", nargs="?", help=".srt, .vtt ou .json do Whisper")
    ap.add_argument("--alvo", type=int, default=7, help="quantos capítulos tentar (padrão 7)")
    ap.add_argument("--validar", metavar="DESCRICAO", help="confere um bloco de capítulos já escrito")
    ap.add_argument("--duracao", help="duração do vídeo (segundos ou 12:34), para conferir o último capítulo")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    dur_arg = None
    if a.duracao:
        dur_arg = parse_label(a.duracao) if ":" in a.duracao else float(a.duracao.replace(",", "."))

    if a.validar:
        with open(a.validar, encoding="utf-8") as fh:
            entries = from_description(fh.read())
        probs = validate(entries, dur_arg)
        if a.json:
            print(json.dumps({"valido": not probs, "capitulos": len(entries), "problemas": probs},
                             indent=2, ensure_ascii=False))
        else:
            print(f"\n  {len(entries)} capítulo(s) encontrados")
            for p in probs:
                print(f"    x  {p}")
            print("  VALE: o YouTube vai mostrar os capítulos.\n" if not probs else
                  "  NÃO VALE: do jeito que está, o bloco fica parado na descrição sem virar capítulo.\n")
        sys.exit(0 if not probs else 1)

    if not a.transcricao or not os.path.exists(a.transcricao):
        ap.print_help()
        sys.exit(2)
    cues = load(a.transcricao)
    if len(cues) < 6:
        print("poucos trechos para dividir em capítulos", file=sys.stderr)
        sys.exit(2)
    result, dur = chapters(cues, a.alvo)
    probs = validate([(c["inicio"], c["titulo_rascunho"]) for c in result], dur_arg or dur)
    if a.json:
        print(json.dumps({"valido": not probs, "problemas": probs, "capitulos": result},
                         indent=2, ensure_ascii=False))
        return
    print()
    for c in result:
        print(f"  {c['rotulo']} {c['titulo_rascunho']}")
    print(f"\n  {len(result)} capítulos" + ("" if not probs else "  -- NÃO VALE: " + "; ".join(probs)))
    print("  Reescreva cada linha antes de colar. Estas são as palavras do assunto, não as suas.\n")


if __name__ == "__main__":
    main()
