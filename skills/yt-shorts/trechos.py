#!/usr/bin/env python3
"""
trechos.py - acha os trechos de um vídeo longo que se sustentam sozinhos como
Short, a partir da transcrição com tempo.

Um bom trecho tem as três coisas que a skill pede:
  1. abre num pensamento completo: a primeira frase não depende do minuto
     anterior ("isso", "e aí", "como eu falei" são descartados);
  2. tem uma virada: uma afirmação e depois algo que complica ou prova
     ("mas", "só que", "na verdade", um número);
  3. termina numa frase, não numa frase que se arrasta.

Cada candidato leva a nota da primeira frase no gancho.py, que é a frase que um
desconhecido ouve primeiro. Os trechos escolhidos não se sobrepõem.

Funciona com transcrição pontuada (Whisper) e sem pontuação (legenda automática
do YouTube): sem pontuação, as pausas viram fim de frase.

Uso
  python3 trechos.py video.srt                  # .srt, .vtt ou .json do Whisper
  python3 trechos.py video.srt --top 8 --min 20 --max 55
  python3 trechos.py video.srt --json
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "yt-edicao"))
sys.path.insert(0, os.path.join(HERE, "..", "yt-roteiro"))
from cortes import is_filler, load  # noqa: E402
from gancho import score as hook_score  # noqa: E402

DEPENDENT = re.compile(
    r"(?i)^\s*(?:e|mas|então|entao|aí|ai|daí|isso|isto|esse|essa|este|esta|esses|essas|ele|ela|eles|"
    r"elas|também|tambem|porque|por isso|como eu (?:falei|disse|mostrei)|dele|dela|lá|depois|"
    r"ou seja|enfim|tipo|o outro|a outra|segundo|terceiro|a gente viu)\b")
TURN = re.compile(r"(?i)\b(?:mas|só que|porém|porem|o problema|na verdade|acontece que|aí eu percebi|"
                  r"o que ninguém|ao contrário|só que não|resultado|deu errado|funcionou)\b|\d")
SHIFT = re.compile(r"(?i)^\s*(?:agora (?:vamos|a gente)|como eu (?:falei|disse|mostrei)|e aí a gente vai|"
                   r"vamos (?:pro|para o|para a|pra|falar)|pr[óo]ximo ponto|segundo ponto|terceiro ponto|"
                   r"outra coisa|mudando de assunto|antes de (?:continuar|seguir))")
PUBLI = re.compile(r"(?i)\b(?:patroc[íi]n\w*|oferecimento|cupom|c[óo]digo de desconto|link (?:de|com) (?:desconto|afiliad)|"
                   r"parceria paga|publi(?:cidade)?)\b")
TRAILING = re.compile(r"(?i)\b(?:e|mas|então|aí|que|de|do|da|pra|com|porque)\s*[,]?\s*$")


def words_with_time(cues):
    out = []
    for s, e, t in cues:
        ws = t.split()
        if not ws:
            continue
        step = (e - s) / len(ws)
        for k, w in enumerate(ws):
            out.append((w, s + k * step, s + (k + 1) * step))
    return out


def sentences(cues, gap=0.6, max_words=40):
    ws = words_with_time(cues)
    if not ws:
        return []
    punctuated = sum(1 for w, _, _ in ws if re.search(r"[.!?]$", w)) >= max(2, len(ws) // 60)
    out, cur = [], []
    for i, (w, s, e) in enumerate(ws):
        cur.append((w, s, e))
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        end = nxt is None
        if punctuated:
            end = end or bool(re.search(r"[.!?]$", w))
        else:
            end = end or (nxt[1] - e >= gap) or len(cur) >= max_words
        if end:
            out.append({"texto": " ".join(x[0] for x in cur), "inicio": cur[0][1], "fim": cur[-1][2]})
            cur = []
    return out


def evaluate(sents, i, j):
    first, last = sents[i]["texto"], sents[j]["texto"]
    dur = sents[j]["fim"] - sents[i]["inicio"]
    hook = hook_score(first)
    pts = hook["nota"] * 0.6
    why = [f"primeira frase com nota {hook['nota']}"]
    if any(TURN.search(s["texto"]) for s in sents[i + 1:j + 1]):
        pts += 15
        why.append("tem virada")
    if re.search(r"[.!?]$", last.strip()) and not TRAILING.search(last) and len(last.split()) >= 4 \
            and not is_filler(last):
        pts += 10
        why.append("termina numa frase")
    elif TRAILING.search(last):
        pts -= 15
        why.append("termina arrastado")
    if 25 <= dur <= 45:
        pts += 5
    return round(pts, 1), why, hook


def find(sents, lo=20, hi=55, top=5):
    cands = []
    for i, s in enumerate(sents):
        if DEPENDENT.match(s["texto"]) or is_filler(s["texto"]) or len(s["texto"].split()) < 4 \
                or PUBLI.search(s["texto"]) or SHIFT.match(s["texto"]):
            continue
        best = None
        for j in range(i, len(sents)):
            dur = sents[j]["fim"] - s["inicio"]
            if dur > hi:
                break
            # Leitura de patrocínio não vira Short: fora do vídeo ela perde o contexto e a identificação.
            if PUBLI.search(sents[j]["texto"]):
                break
            # O trecho não atravessa troca de assunto nem pausa longa de fim de seção.
            if j > i and (SHIFT.match(sents[j]["texto"]) or sents[j]["inicio"] - sents[j - 1]["fim"] > 2.5):
                break
            if dur < lo:
                continue
            pts, why, hook = evaluate(sents, i, j)
            if best is None or pts > best["nota"]:
                best = {"inicio": round(s["inicio"], 2), "fim": round(sents[j]["fim"], 2),
                        "duracao": round(dur, 1), "nota": pts, "primeira": s["texto"],
                        "ultima": sents[j]["texto"], "motivos": why, "formula": hook["formula"]}
        if best:
            cands.append(best)
    cands.sort(key=lambda c: -c["nota"])
    chosen = []
    for c in cands:
        if all(c["fim"] <= o["inicio"] or c["inicio"] >= o["fim"] for o in chosen):
            chosen.append(c)
        if len(chosen) >= top:
            break
    return chosen


def tc(x):
    x = int(round(x))
    h, r = divmod(x, 3600)
    return (f"{h}:{r // 60:02d}:{r % 60:02d}" if h else f"{r // 60}:{r % 60:02d}")


def main():
    ap = argparse.ArgumentParser(description="Acha os trechos de um vídeo longo que funcionam como Short.")
    ap.add_argument("transcricao", help=".srt, .vtt ou .json do Whisper")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--min", type=float, default=20, help="duração mínima em segundos (padrão 20)")
    ap.add_argument("--max", type=float, default=55, help="duração máxima em segundos (padrão 55)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.transcricao):
        print(f"arquivo não encontrado: {a.transcricao}", file=sys.stderr)
        sys.exit(2)
    sents = sentences(load(a.transcricao))
    res = find(sents, a.min, a.max, a.top)
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return
    if not res:
        print("\n  nenhum trecho entre esses tempos abre num pensamento completo e fecha numa frase.\n"
              "  Tente --max 70, ou este vídeo não tem Short dentro dele.\n")
        sys.exit(1)
    print(f"\n  {len(res)} trecho(s) que se sustentam sozinhos, de {len(sents)} frases\n")
    for n, c in enumerate(res, 1):
        print(f"  #{n}  {tc(c['inicio'])} - {tc(c['fim'])}  ({c['duracao']:.0f}s)  nota {c['nota']:.0f}  "
              f"· {', '.join(c['motivos'])}".replace(".", ",", 0))
        print(f"      abre:  \"{c['primeira'][:90]}\"")
        print(f"      fecha: \"{c['ultima'][:90]}\"\n")
    print("  A primeira frase de cada um foi dita para quem já estava assistindo. Escreva uma nova\n"
          "  para quem chega frio e rode no gancho.py antes de gravar ou narrar por cima.\n")


if __name__ == "__main__":
    main()
