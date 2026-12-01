#!/usr/bin/env python3
"""
swipe.py - ranqueia os vídeos coletados pelo quanto cada um superou o PRÓPRIO
canal e dá nome à fórmula do título.

View bruta mede o tamanho do canal, não a ideia. Um vídeo de 400 mil num canal
de 2 milhões de inscritos é uma terça-feira normal; um vídeo de 400 mil num
canal cuja mediana é 30 mil é a coisa que vale estudar. Então cada vídeo vira
um MÚLTIPLO DA MEDIANA DO PRÓPRIO CANAL, o que exige pelo menos quatro vídeos
por canal para significar alguma coisa. O script avisa em vez de ranquear
ruído em silêncio.

Shorts e vídeos longos têm medianas SEPARADAS. Desde 2025 o YouTube conta como
view de Short cada vez que ele começa a tocar ou repete, então misturar os dois
numa mediana só faz qualquer Short parecer fenômeno.

A fórmula vem do yt-roteiro/ganchos.json, aplicada ao TÍTULO. É uma leitura das
palavras na tela, não uma explicação de por que o vídeo foi bem.

Entradas aceitas
  * o JSON do yt-dlp:  yt-dlp --flat-playlist -J "https://www.youtube.com/@canal/videos" > canal.json
    (um arquivo por canal, ou vários arquivos de uma vez)
  * uma lista JSON:    [{"canal": "...", "titulo": "...", "views": 412000, "url": "...", "duracao": 613}]
  * TSV ou CSV com cabeçalho (canal, titulo, views, url, duracao), em português ou inglês.
    Views podem vir como o YouTube mostra: "412 mil", "1,2 mi", "412K".

Uso
  python3 swipe.py coletados.json
  python3 swipe.py canal1.json canal2.json --min 2
  python3 swipe.py coletados.tsv --canal lia            # grava no swipe.md do canal
  python3 swipe.py coletados.json --json
"""

import argparse
import csv
import io
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

def _regras(secao):
    """Números de plataforma de yt-canais/regras.json. Os valores de reserva valem se o arquivo sumir."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-canais", "regras.json"),
                  encoding="utf-8") as fh:
            return json.load(fh).get(secao, {})
    except (OSError, ValueError):
        return {}


SHORT_MAX = _regras("shorts").get("duracao_maxima_segundos", 180)
sys.path.insert(0, os.path.join(HERE, "..", "yt-roteiro"))
try:
    from gancho import classify  # noqa: E402
except Exception:                 # yt-viral copiado sozinho
    def classify(title, formulas=None):
        return None, "sem fórmula", 0

COLS = {"canal": "channel", "channel": "channel", "uploader": "channel", "titulo": "title",
        "título": "title", "title": "title", "views": "views", "visualizacoes": "views",
        "visualizações": "views", "view_count": "views", "url": "url", "link": "url",
        "duracao": "duration", "duração": "duration", "duration": "duration"}


def to_int(value):
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    v = str(value).strip().lower()
    v = re.sub(r"\s*(?:de\s+)?(?:visualizações|visualizacoes|views|visualização)\s*$", "", v).replace(" ", "")
    mult = 1
    if re.search(r"(?:mil|k)$", v):
        mult, v = 1000, re.sub(r"(?:mil|k)$", "", v)
    elif re.search(r"(?:mi|m|mm)$", v):
        mult, v = 1_000_000, re.sub(r"(?:mi|mm|m)$", "", v)
    elif re.search(r"(?:bi|b)$", v):
        mult, v = 1_000_000_000, re.sub(r"(?:bi|b)$", "", v)
    if mult > 1 and re.fullmatch(r"\d+[.,]\d{1,2}", v):       # "1,2 mi", "1.5k"
        return int(round(float(v.replace(",", ".")) * mult))
    digits = re.sub(r"[^\d]", "", v)
    return int(digits) * mult if digits else 0


def to_seconds(value):
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    v = str(value).strip()
    if ":" in v:
        p = [int(x) for x in v.split(":")]
        return float(p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1])
    try:
        return float(v.replace(",", "."))
    except ValueError:
        return None


def from_ytdlp(d):
    ch = d.get("channel") or d.get("uploader") or d.get("title") or "?"
    ch = re.sub(r"\s+-\s+(?:Videos|Vídeos|Shorts)$", "", ch)
    out = []
    for e in d.get("entries") or []:
        if not isinstance(e, dict):
            continue
        if e.get("entries"):                                     # aba dentro de aba
            out += from_ytdlp(dict(e, channel=e.get("channel") or ch))
            continue
        out.append({"channel": e.get("channel") or e.get("uploader") or ch, "title": e.get("title") or "",
                    "views": to_int(e.get("view_count")), "url": e.get("url") or e.get("webpage_url") or "",
                    "duration": to_seconds(e.get("duration"))})
    return out


def from_rows(items):
    out = []
    for r in items:
        r = {COLS.get(str(k).strip().lower(), str(k).strip().lower()): v for k, v in r.items()}
        out.append({"channel": str(r.get("channel") or "?").strip(),
                    "title": str(r.get("title") or "").strip(), "views": to_int(r.get("views")),
                    "url": str(r.get("url") or "").strip(), "duration": to_seconds(r.get("duration"))})
    return out


def read_file(path):
    with open(path, encoding="utf-8-sig") as fh:
        raw = fh.read()
    s = raw.lstrip()
    if s.startswith("{") or s.startswith("["):
        d = json.loads(raw)
        if isinstance(d, dict) and "entries" in d:
            return from_ytdlp(d)
        if isinstance(d, dict):
            d = d.get("videos", [])
        if d and isinstance(d[0], dict) and "entries" in d[0]:
            return [v for x in d for v in from_ytdlp(x)]
        return from_rows(d)
    delim = "\t" if "\t" in raw.splitlines()[0] else (";" if ";" in raw.splitlines()[0] else ",")
    return from_rows(csv.DictReader(io.StringIO(raw), delimiter=delim))


def is_short(v):
    if "/shorts/" in (v.get("url") or ""):
        return True
    d = v.get("duration")
    return d is not None and d <= SHORT_MAX


def analyse(videos, lo=1.5, minimum=4):
    groups = {}
    for v in videos:
        if not v["title"]:
            continue
        v["formato"] = "short" if is_short(v) else "longo"
        groups.setdefault((v["channel"], v["formato"]), []).append(v)
    out, thin = [], []
    for (ch, fmt), vids in groups.items():
        if len(vids) < minimum:
            thin.append({"canal": ch, "formato": fmt, "videos": len(vids)})
            continue
        med = statistics.median(v["views"] for v in vids)
        for v in vids:
            m = v["views"] / med if med else 0
            fid, name, _ = classify(v["title"])
            out.append({"canal": ch, "formato": fmt, "titulo": v["title"], "views": v["views"],
                        "mediana": int(med), "multiplo": round(m, 2), "formula_id": fid,
                        "formula": name, "url": v["url"]})
    outliers = sorted((r for r in out if r["multiplo"] >= lo), key=lambda r: -r["multiplo"])
    counts = {}
    for r in outliers:
        counts[r["formula"]] = counts.get(r["formula"], 0) + 1
    return {"videos": len(videos), "canais": len({v["channel"] for v in videos}), "minimo": lo,
            "outliers": outliers, "formulas": sorted(counts.items(), key=lambda kv: -kv[1]),
            "canais_pulados": thin}


def br(n):
    return f"{n:,}".replace(",", ".")


def render(a, out=sys.stdout):
    print(f"\n  {a['videos']} vídeos de {a['canais']} canais, destaques a partir de "
          f"{str(a['minimo']).replace('.', ',')}x a mediana do próprio canal\n", file=out)
    for r in a["outliers"][:25]:
        mult = f"{r['multiplo']:.2f}".replace(".", ",")
        print(f"    {mult:>6}x  {br(r['views']):>11}  vs {br(r['mediana']):>9} de mediana  "
              f"{r['formato']:<5}  {r['canal'][:20]:<20}  {r['titulo'][:56]}", file=out)
        print(f"             {r['formula']}", file=out)
    if not a["outliers"]:
        print("    nada passou do mínimo - colete mais vídeos por canal ou baixe o --min", file=out)
    if a["canais_pulados"]:
        lista = ", ".join(f"{t['canal']} ({t['formato']}, {t['videos']})" for t in a["canais_pulados"][:6])
        print(f"\n  pulados {len(a['canais_pulados'])} grupo(s) com menos de 4 vídeos - mediana de um ou dois\n"
              f"  vídeos não é mediana: {lista}", file=out)
    if a["formulas"]:
        print("\n  fórmulas entre os destaques", file=out)
        for f, n in a["formulas"]:
            print(f"    {n:2d}x  {f}", file=out)
    print("\n  A fórmula é uma leitura do título, não o motivo de o vídeo ter ido bem.\n", file=out)


def to_markdown(a):
    lines = ["# Swipe file (YouTube)", "",
             f"{a['videos']} vídeos em {a['canais']} canais. Múltiplo sobre a mediana do próprio canal, "
             "Shorts e longos separados.", ""]
    for r in a["outliers"]:
        lines += [f"## {r['multiplo']:.1f}x  {r['formula']}  ({r['canal']}, {r['formato']})".replace(".", ",", 1),
                  f"- título: \"{r['titulo']}\"",
                  f"- views: {br(r['views'])}  mediana: {br(r['mediana'])}",
                  f"- {r['url']}" if r["url"] else "- (sem link)", ""]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Ranqueia vídeos pelo múltiplo sobre a mediana do próprio canal.")
    ap.add_argument("arquivos", nargs="+", help="JSON do yt-dlp, lista JSON, TSV ou CSV")
    ap.add_argument("--min", type=float, default=1.5, help="múltiplo mínimo para aparecer (padrão 1,5)")
    ap.add_argument("--canal", help="grava o swipe.md na pasta deste canal (ver /yt-canais)")
    ap.add_argument("--saida", help="grava o swipe file em markdown neste caminho")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    videos = []
    for f in a.arquivos:
        if not os.path.exists(f):
            print(f"arquivo não encontrado: {f}", file=sys.stderr)
            sys.exit(2)
        videos += read_file(f)
    if not videos:
        print("nenhum vídeo usável nesses arquivos", file=sys.stderr)
        sys.exit(2)
    res = analyse(videos, a.min)
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        render(res)
    path = None
    if a.canal:
        sys.path.insert(0, os.path.join(HERE, "..", "yt-canais"))
        import canais                                                   # noqa: E402
        nome = canais.resolver(a.canal)
        if not nome:
            print(f"canal \"{a.canal}\" não existe. Crie com: canais.py criar {canais.slug(a.canal)}",
                  file=sys.stderr)
            sys.exit(2)
        path = os.path.join(canais.pasta(nome), "swipe.md")
    elif a.saida:
        path = os.path.expanduser(a.saida)
    if path:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(to_markdown(res))
        print(f"gravado em {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
