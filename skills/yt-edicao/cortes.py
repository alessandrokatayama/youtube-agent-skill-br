#!/usr/bin/env python3
"""
cortes.py - uma lista de cortes (EDL) a partir da transcrição com tempo de uma
gravação bruta.

Acha três coisas e imprime os cortes numa lista que dá pra seguir:
  SILÊNCIO   pausa entre falas maior que o piso, cortada pelo MEIO para os dois
             lados guardarem um respiro
  ENCHIMENTO trecho que é só "é...", "tipo", "então", "né", "basicamente"
  REPETIÇÃO  frase recomeçada: a segunda tentativa da mesma abertura

O QUE ELE NÃO FAZ: não corta o arquivo. Imprime a lista, o total que tiraria e a
duração final, e você aplica no editor que usa. Nada aqui encosta em vídeo ou
áudio. A porcentagem é da FALA: se o vídeo tem uma demonstração longa em
silêncio, confira a lista contra as imagens antes de acreditar no total.

Entradas aceitas: .srt, .vtt ou o .json do Whisper (com "segments").

Uso
  python3 cortes.py transcricao.srt
  python3 cortes.py transcricao.srt --piso 0.35 --json
"""

import argparse
import json
import os
import re
import sys
import unicodedata

FILLER_WORDS = (r"é+|ã+|hã+|ahã+|hum+|hm+|ah+|eh+|ahn+|uhm+|tipo|então|entao|aí|ai|né|ne|tá|ta|beleza|"
                r"enfim|assim|sabe|bom|olha|ok|okay|certo|basicamente|literalmente|na verdade|"
                r"quer dizer|deixa eu ver|peraí|pera aí|pera|vamos lá|bora|é isso|então tá|"
                r"e aí|tipo assim|como eu falei|sei lá")
FILLER_ONLY = re.compile(rf"^[\s,.!?…-]*(?:(?:{FILLER_WORDS})[\s,.!?…-]*)+$", re.IGNORECASE)


def parse_ts(s):
    s = s.strip().replace(",", ".")
    p = s.split(":")
    if len(p) == 3:
        return int(p[0]) * 3600 + int(p[1]) * 60 + float(p[2])
    if len(p) == 2:
        return int(p[0]) * 60 + float(p[1])
    return float(p[0])


def load(path):
    """Devolve [(início, fim, texto)] de um .srt, .vtt ou .json do Whisper."""
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        raw = fh.read()
    if path.lower().endswith(".json"):
        d = json.loads(raw)
        segs = d.get("segments", []) if isinstance(d, dict) else d
        return [(float(s["start"]), float(s["end"]), (s.get("text") or "").strip()) for s in segs]
    cues, cur = [], None
    for line in raw.splitlines():
        m = re.match(r"\s*(\d[\d:.,]+)\s*-->\s*(\d[\d:.,]+)", line)
        if m:
            cur = [parse_ts(m.group(1)), parse_ts(m.group(2)), []]
            cues.append(cur)
        elif cur is not None and line.strip() and not line.strip().isdigit():
            cur[2].append(re.sub(r"<[^>]+>", "", line.strip()))     # tira tags do .vtt
    return [(a, b, " ".join(t)) for a, b, t in cues if t]


def norm(t):
    """Sem acento e sem pontuação. Em português, apagar o acento não pode apagar a letra."""
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", t).split()


def is_filler(t):
    return bool(FILLER_ONLY.match(t))


def find_cuts(cues, floor=0.45):
    cuts = []
    for i, (s, e, t) in enumerate(cues):
        if is_filler(t):
            cuts.append({"tipo": "ENCHIMENTO", "inicio": s, "fim": e, "motivo": t.strip()[:48]})
        if i:
            gap = s - cues[i - 1][1]
            if gap > floor:
                keep = floor / 2
                cuts.append({"tipo": "SILÊNCIO", "inicio": round(cues[i - 1][1] + keep, 3),
                             "fim": round(s - keep, 3), "motivo": f"pausa de {gap:.2f}s".replace(".", ",")})
        # Recomeço é comparado com a última fala de verdade, não com o trecho anterior:
        # quase todo retake tem um "é..." entre as duas tentativas.
        if t.strip() and not is_filler(t):
            j = i - 1
            while j >= 0 and (is_filler(cues[j][2]) or not cues[j][2].strip()):
                j -= 1
            if j >= 0:
                a1, b1 = norm(cues[j][2])[:5], norm(t)[:5]
                if len(a1) >= 3 and a1 == b1:
                    cuts.append({"tipo": "REPETIÇÃO", "inicio": cues[j][0], "fim": cues[j][1],
                                 "motivo": f'recomeço de "{" ".join(a1)}"'})
    cuts = [c for c in cuts if c["fim"] > c["inicio"]]
    cuts.sort(key=lambda c: (c["inicio"], c["fim"]))
    return cuts


def removed_seconds(cuts):
    """Soma a UNIÃO dos cortes: dois cortes que se sobrepõem não tiram o mesmo trecho duas vezes."""
    total, cur_s, cur_e = 0.0, None, None
    for c in sorted(cuts, key=lambda c: c["inicio"]):
        if cur_e is None or c["inicio"] > cur_e:
            if cur_e is not None:
                total += cur_e - cur_s
            cur_s, cur_e = c["inicio"], c["fim"]
        else:
            cur_e = max(cur_e, c["fim"])
    if cur_e is not None:
        total += cur_e - cur_s
    return total


def tc(x):
    m, s = divmod(x, 60)
    h, m = divmod(int(m), 60)
    return (f"{h}:{m:02d}:{s:06.3f}" if h else f"{m:02d}:{s:06.3f}").replace(".", ",")


def main():
    ap = argparse.ArgumentParser(description="Lista de cortes a partir de uma transcrição com tempo.")
    ap.add_argument("transcricao", help=".srt, .vtt ou .json do Whisper")
    ap.add_argument("--piso", type=float, default=0.45, help="pausa mínima, em segundos, para virar corte")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.transcricao):
        print(f"arquivo não encontrado: {a.transcricao}", file=sys.stderr)
        sys.exit(2)
    cues = load(a.transcricao)
    if not cues:
        print("nenhuma fala encontrada - é um .srt, .vtt ou .json do Whisper?", file=sys.stderr)
        sys.exit(2)
    dur = cues[-1][1]
    cuts = find_cuts(cues, a.piso)
    removed = removed_seconds(cuts)
    if a.json:
        print(json.dumps({"fonte": a.transcricao, "duracao": dur, "cortes": cuts,
                          "removido": round(removed, 3), "final": round(dur - removed, 3)},
                         indent=2, ensure_ascii=False))
        return
    def n(x, d=2):
        return f"{x:.{d}f}".replace(".", ",")

    print(f"\n  {os.path.basename(a.transcricao)}   {n(dur)}s, {len(cues)} trechos, piso de silêncio {n(a.piso)}s\n")
    for c in cuts:
        print(f"    {c['tipo']:<11} {tc(c['inicio'])} -> {tc(c['fim'])}   {n(c['fim'] - c['inicio']):>6}s   {c['motivo']}")
    pct = removed / dur * 100 if dur else 0
    print(f"\n  {len(cuts)} cortes, {n(removed)}s removidos, {n(dur - removed)}s no final "
          f"({n(pct, 1)}% mais curto, contando só a fala)\n")


if __name__ == "__main__":
    main()
