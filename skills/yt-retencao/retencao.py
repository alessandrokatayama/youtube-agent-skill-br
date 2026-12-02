#!/usr/bin/env python3
"""
retencao.py - lê a exportação de retenção de público do YouTube Studio e acha
onde as pessoas saíram.

Como baixar: Studio -> Conteúdo -> o vídeo -> Análises -> Engajamento -> o
gráfico de retenção de público -> o ícone de download. São duas colunas: a
posição no vídeo (em % ou em segundos) e a porcentagem que ainda assiste.
Aceita vírgula decimal ("45,3"), proporção (0,453) e cabeçalho em português.

Relata três coisas, porque são três problemas com três soluções diferentes:
  VAZAMENTO DO GANCHO  o que você perdeu nos primeiros 30 segundos
  PENHASCOS            quedas íngremes num ponto só: um momento em que saíram
  DESLIZE              a perda constante no meio do vídeo

Com --transcricao, ele imprime o que você estava falando em cada penhasco, que é
a única versão deste relatório que dá pra usar sem rever o vídeo inteiro.

Uso
  python3 retencao.py retencao.csv
  python3 retencao.py retencao.csv --duracao 10:35 --transcricao video.srt
  python3 retencao.py retencao.csv --json
"""

import argparse
import csv
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def to_float(cell):
    c = (cell or "").strip().replace("%", "").replace(" ", "").replace(" ", "")
    if not c:
        return None
    if "," in c and "." in c:                  # 1.234,5 ou 1,234.5
        c = c.replace(".", "").replace(",", ".") if c.rfind(",") > c.rfind(".") else c.replace(",", "")
    elif "," in c:
        c = c.replace(",", ".")                 # vírgula decimal
    if ":" in c:                                # 1:05 -> 65 segundos
        try:
            p = [float(x) for x in c.split(":")]
            return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]
        except ValueError:
            return None
    try:
        return float(c)
    except ValueError:
        return None


def load_csv(path):
    """Devolve (pontos, eixo), com eixo 'porcentagem', 'segundos' ou None (descobrir pelos números)."""
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        raw = fh.read()
    sample = raw[:4096]
    if sample.count("\t") > sample.count(";"):
        delim = "\t"
    elif ";" in sample:
        delim = ";"                             # planilha em português: ; separa, vírgula é decimal
    else:
        delim = ","
    rows, axis = [], None
    for r in csv.reader(io.StringIO(raw), delimiter=delim):
        vals = [v for v in (to_float(c) for c in r) if v is not None]
        if len(vals) >= 2:
            rows.append((vals[0], vals[1]))
        elif r and not rows and axis is None:
            head = r[0].lower()
            if "%" in head or "porcent" in head or "percent" in head:
                axis = "porcentagem"
            elif any(k in head for k in ("seg", "sec", "tempo", "time")):
                axis = "segundos"
    if not rows:
        return rows, axis
    xs, ys = [r[0] for r in rows], [r[1] for r in rows]
    if max(xs) <= 1.0001:                       # posição como proporção 0..1
        xs, axis = [x * 100 for x in xs], "porcentagem"
    if max(ys) <= 3:                            # retenção como proporção (0,45 = 45%)
        ys = [y * 100 for y in ys]
    return sorted(zip(xs, ys)), axis


def analyse(rows, duration=None, axis=None):
    xs, ys = [r[0] for r in rows], [r[1] for r in rows]
    if axis is None:
        # Sem cabeçalho: até 100 é porcentagem, a menos que a duração diga que são segundos.
        axis = "porcentagem" if max(xs) <= 100.5 else "segundos"
        if duration and duration <= 100.5 and abs(max(xs) - duration) <= 2:
            axis = "segundos"
    pct_axis = axis == "porcentagem"

    def at(x):
        if pct_axis:
            return x / 100.0 * duration if duration else None
        return x

    start = ys[0] or 100.0
    if pct_axis:
        cutoff = (30.0 / duration * 100) if duration else 10.0
    else:
        cutoff = 30.0
    hook_end = min((y for x, y in rows if x <= cutoff), default=start)
    hook_leak = start - hook_end
    drops = []
    for i in range(1, len(rows)):
        d = ys[i - 1] - ys[i]
        span = (xs[i] - xs[i - 1]) or 1
        drops.append((d / span, xs[i - 1], xs[i], d))
    # Um penhasco é um MOMENTO: amostras seguidas com queda íngreme viram um só, com a perda somada.
    taxas = sorted(r for r, _, _, _ in drops)
    base = taxas[len(taxas) // 2] if taxas else 0
    limite = max(base * 3, 1e-9)
    eventos, atual = [], None
    for rate, x0, x1, d in drops:
        if rate > limite and d > 0:
            if atual and abs(x0 - atual[1]) < 1e-9:
                atual = [atual[0], x1, atual[2] + d]
            else:
                if atual:
                    eventos.append(atual)
                atual = [x0, x1, d]
        elif atual:
            eventos.append(atual)
            atual = None
    if atual:
        eventos.append(atual)
    eventos = [e for e in eventos if e[2] > 0.8 and e[0] >= cutoff]       # a abertura já é o VAZAMENTO
    eventos.sort(key=lambda e: -e[2])
    cliffs = [{"de": round(a1, 2), "ate": round(b1, 2), "perdeu": round(d, 2),
               "segundo": (round(at(a1), 1) if at(a1) is not None else None),
               "ate_segundo": (round(at(b1), 1) if at(b1) is not None else None)}
              for a1, b1, d in eventos[:5]]
    middle = [rate for rate, x0, _, _ in drops if x0 > cutoff]
    slide = sum(middle) / len(middle) if middle else 0.0
    return {"pontos": len(rows), "eixo": axis,
            "inicio": round(start, 2), "fim": round(ys[-1], 2), "vazamento_gancho": round(hook_leak, 2),
            "corte_gancho": round(cutoff, 2), "penhascos": cliffs,
            "deslize_por_unidade": round(slide, 3)}


def verdict(leak):
    return "saudável" if leak < 25 else "vazando" if leak < 40 else "grave"


def main():
    ap = argparse.ArgumentParser(description="Lê a retenção de público exportada do YouTube Studio.")
    ap.add_argument("csv", help="arquivo exportado do Studio")
    ap.add_argument("--duracao", help="duração do vídeo em segundos ou 10:35 (necessária se o eixo é em %%)")
    ap.add_argument("--transcricao", help=".srt, .vtt ou .json do Whisper, para dizer o que foi falado em cada queda")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.csv):
        print(f"arquivo não encontrado: {a.csv}", file=sys.stderr)
        sys.exit(2)
    dur = to_float(a.duracao) if a.duracao else None
    rows, axis = load_csv(a.csv)
    if len(rows) < 8:
        print("não deu pra ler pelo menos 8 pontos desse csv", file=sys.stderr)
        sys.exit(2)
    out = analyse(rows, dur, axis)
    said = {}
    if a.transcricao and os.path.exists(a.transcricao):
        sys.path.insert(0, os.path.join(HERE, "..", "yt-edicao"))
        from cortes import load as load_cues
        cues = load_cues(a.transcricao)
        for c in out["penhascos"]:
            t0, t1 = c["segundo"], c["ate_segundo"]
            if t0 is None:
                continue
            # A queda acontece em algum ponto ENTRE as duas amostras: olha a janela inteira.
            near = [q[2] for q in cues if q[0] <= t1 + 2 and q[1] >= t0 - 2]
            c["falado"] = " ".join(near)[:140]
            said[c["de"]] = c["falado"]
    if a.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return

    def br(x, n=1):
        return f"{x:.{n}f}".replace(".", ",")

    print(f"\n  {a.csv}   {out['pontos']} pontos   {br(out['inicio'])}% -> {br(out['fim'])}%\n")
    print(f"  VAZAMENTO DO GANCHO  {br(out['vazamento_gancho'])}% perdidos na abertura   [{verdict(out['vazamento_gancho'])}]")
    print("                       abaixo de 25 é saudável. Corrija a primeira frase antes de qualquer outra coisa.")
    if out["eixo"] == "porcentagem" and not dur:
        print("                       (sem --duracao, a abertura foi medida como os primeiros 10% do vídeo)")
    print("\n  PENHASCOS            os momentos em que as pessoas saíram")
    for c in out["penhascos"]:
        where = f"{c['segundo']:.0f}s" if c["segundo"] is not None else f"{br(c['de'])}%"
        fala = f'   "{c["falado"]}"' if c.get("falado") else ""
        print(f"    -{br(c['perdeu']):>5}%  em {where:>8}{fala}")
    if not out["penhascos"]:
        print("    nenhum mais íngreme que 0,8% - a perda é toda deslize, não momento")
    if out["eixo"] == "porcentagem" and not dur and a.transcricao:
        print("    (passe --duracao para cruzar as quedas com a transcrição)")
    unidade = "ponto percentual do vídeo" if out["eixo"] == "porcentagem" else "segundo"
    print(f"\n  DESLIZE              {br(out['deslize_por_unidade'], 3)}% por {unidade}, no meio")
    print("                       deslize reto é ritmo, não conteúdo. Corte o meio, não reescreva.\n")


if __name__ == "__main__":
    main()
