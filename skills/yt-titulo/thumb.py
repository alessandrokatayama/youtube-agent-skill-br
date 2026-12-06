#!/usr/bin/env python3
"""thumb.py - as thumbnails do canal no tamanho do feed, e quais parecem o mesmo vídeo.

Thumbnail é metade da embalagem. Esta ferramenta não diz se uma thumbnail é bonita:
ela mostra como cada uma aparece pequena, aponta a que some no feed (escura, sem
contraste) e acha as que se repetem entre si. Quem já viu uma onda gigante acha que
já viu a outra.

Precisa do Pillow (python3 -m pip install pillow). É a única ferramenta do pacote
que depende de algo fora do Python.

Uso
  python3 thumb.py thumbs/                                  # uma pasta de imagens
  python3 thumb.py a.jpg b.png c.webp
  python3 thumb.py --json canal-publico.json --baixar       # baixa as do canal (do resultado.py --coletar)
  python3 thumb.py --json canal-publico.json                # já baixadas, na pasta thumbs/
  python3 thumb.py thumbs/ --folha folha.png --saida-json analise.json

O que mede, com a imagem reduzida ao tamanho do feed (168x94)
  BRILHO      0 a 100. Abaixo de 20, a thumbnail vira um borrão escuro no feed.
  CONTRASTE   0 a 100, a variação de claro e escuro. Abaixo de 12, nada se destaca.
  DETALHE     0 a 100, quanto a imagem muda de um ponto para o vizinho. Comparado com
              o resto do canal: muito acima da mediana costuma ser cena cheia, que
              pequena vira ruído.
  PARECIDAS   os pares que mais se parecem, pela composição (cor de cada parte da
              imagem), pela estrutura e pela paleta. O corte é relativo ao próprio
              canal: aparece o par que se destaca do resto. Não entende o assunto.

A folha (folha-thumbs.png) põe todas lado a lado no tamanho do feed. Abra e olhe:
é assim que o espectador vê. Texto na thumbnail, rosto e expressão quem julga é
você (ou o Claude, lendo a folha).
"""

import argparse
import json
import os
import re
import math
import statistics
import unicodedata
import sys
import urllib.request

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:                                        # pragma: no cover - depende da máquina
    Image = None

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

FEED = (168, 94)
EXT = (".jpg", ".jpeg", ".png", ".webp")
ESCURA, CLARA, SEM_CONTRASTE = 20, 88, 12
PARECIDA = 0.70         # piso; o par também precisa estar entre os 10% mais parecidos do próprio canal
MESMA_CARA = 0.62       # mediana de todos os pares acima disso: o canal inteiro tem a mesma cara
URL = "https://i.ytimg.com/vi/{id}/mqdefault.jpg"
VID = re.compile(r"^[A-Za-z0-9_-]{6,20}$")   # id do YouTube: sem / nem .. — sem isso, um id
# vindo do JSON escreveria fora da pasta de destino


def pixels(im):
    f = getattr(im, "get_flattened_data", None)            # Pillow 12+; getdata sai no Pillow 14
    return list(f() if f else im.getdata())


def exigir_pillow():
    if Image is None:
        print("o thumb.py precisa do Pillow. Instale com: python3 -m pip install pillow", file=sys.stderr)
        sys.exit(2)


def tirar_tarjas(im):
    """A hqdefault do YouTube vem em 4:3 com tarjas pretas em cima e embaixo. Corta as tarjas."""
    g = im.convert("L")
    w, h = g.size
    px = g.load()

    def escura(y):
        return max(px[x, y] for x in range(0, w, max(1, w // 40))) < 24

    topo = 0
    while topo < h // 4 and escura(topo):
        topo += 1
    base = h - 1
    while base > h * 3 // 4 and escura(base):
        base -= 1
    if topo > h * 0.06 and (h - 1 - base) > h * 0.06:
        return im.crop((0, topo, w, base + 1))
    return im


def no_feed(im):
    """Corta para 16:9 pelo centro e reduz ao tamanho do feed."""
    return ImageOps.fit(tirar_tarjas(im.convert("RGB")), FEED, Image.LANCZOS)


def medir(caminho):
    im = no_feed(Image.open(caminho))
    g = im.convert("L")
    v = pixels(g)
    brilho = statistics.fmean(v) / 255 * 100
    contraste = statistics.pstdev(v) / 255 * 100
    w, h = g.size
    px = g.load()
    dif = [abs(px[x, y] - px[x + 1, y]) + abs(px[x, y] - px[x, y + 1]) for y in range(h - 1) for x in range(w - 1)]
    detalhe = statistics.fmean(dif) / 255 * 100 * 2
    return {"arquivo": caminho, "brilho": round(brilho, 1), "contraste": round(contraste, 1),
            "detalhe": round(min(detalhe, 100), 1), "hash": dhash(im), "hist": histograma(im), "layout": pixels(im.resize((4, 4), Image.BOX)), "_img": im}


def dhash(im):
    g = im.convert("L").resize((9, 8), Image.LANCZOS)
    px = pixels(g)
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (px[y * 9 + x] > px[y * 9 + x + 1])
    return bits


def histograma(im):
    p = pixels(im.resize((48, 27)))
    h = [0] * 64
    for r, g, b in p:
        h[(r // 64) * 16 + (g // 64) * 4 + b // 64] += 1
    total = float(len(p))
    return [c / total for c in h]


def parecenca(a, b):
    """0 a 1. Composição (a cor média de cada parte da imagem, numa grade 4x4), estrutura (hash de
    diferença) e paleta (interseção dos histogramas). Pega a mesma cena com as mesmas cores: duas
    ondas azuis, dois navios no escuro, duas erupções laranja. Não entende o assunto: o veredito
    final é de quem olha a folha."""
    comp = 1 - sum(math.dist(p, q) for p, q in zip(a["layout"], b["layout"])) / len(a["layout"]) / 441.7
    estrutura = 1 - bin(a["hash"] ^ b["hash"]).count("1") / 64
    cor = sum(min(x, y) for x, y in zip(a["hist"], b["hist"]))
    return round(0.4 * comp + 0.3 * estrutura + 0.3 * cor, 3)


def pares_parecidos(medidas, piso=PARECIDA, maximo=8):
    """Os pares mais parecidos do canal: acima do piso e entre os 10% mais parecidos dele.

    O corte é relativo porque todo canal tem uma paleta; o que interessa é o par que se destaca
    do resto. Devolve (pares, mediana de todos os pares)."""
    n = len(medidas)
    todos = [(i, j, parecenca(medidas[i], medidas[j])) for i in range(n) for j in range(i + 1, n)]
    if not todos:
        return [], None
    notas = sorted(p[2] for p in todos)
    p90 = notas[int(0.9 * (len(notas) - 1))]
    corte = max(piso, p90)
    return (sorted((p for p in todos if p[2] >= corte), key=lambda p: -p[2])[:maximo],
            round(statistics.median(notas), 3))


def alertas(m, med):
    out = []
    if m["brilho"] < ESCURA:
        out.append("escura: no feed vira um borrão")
    elif m["brilho"] > CLARA:
        out.append("clara demais: some no fundo branco do YouTube")
    if m["contraste"] < SEM_CONTRASTE:
        out.append("pouco contraste: nada se destaca pequeno")
    if med["detalhe"] and m["detalhe"] > med["detalhe"] * 1.5 and m["detalhe"] > 25:
        out.append("cena mais carregada que o resto do canal: pequena vira ruído")
    return out


FONTES = ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
          "LiberationSans-Regular.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
          "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf")


def fonte(tamanho=11):
    """Uma fonte do sistema com acentos (Arial no Windows, DejaVu no Linux, Helvetica no Mac).

    Devolve (fonte, tem_acento). A fonte embutida do Pillow não tem letra acentuada: sem fonte do
    sistema, as legendas saem sem acento, que é melhor que o símbolo quebrado."""
    for nome in FONTES:
        try:
            return ImageFont.truetype(nome, tamanho), True
        except OSError:
            continue
    return ImageFont.load_default(), False


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def curto(rotulo):
    """Título de série ("A TRAGÉDIA DE X: a promessa") vira só a promessa: é ela que diferencia."""
    m = re.match(r"^([^:]{3,45}):\s+(\S.*)$", rotulo)
    return m.group(2) if m else rotulo


def legenda(rotulo, largura, fnt, d):
    """O texto que cabe embaixo da thumbnail. Título de série mostra a promessa, não o nome da série."""
    texto = curto(rotulo)
    while texto and d.textlength(texto, font=fnt) > largura:
        texto = texto[:-2].rstrip() + "…" if len(texto) > 2 else ""
        texto = texto.replace("……", "…")
    return texto


def folha(medidas, caminho, por_linha=5):
    """Todas no tamanho do feed, numeradas, num fundo escuro como o do app."""
    m = 10
    w, h = FEED
    linhas = (len(medidas) + por_linha - 1) // por_linha
    fol = Image.new("RGB", (por_linha * (w + m) + m, linhas * (h + m + 16) + m), (15, 15, 15))
    d = ImageDraw.Draw(fol)
    fnt, acento = fonte()
    for k, x in enumerate(medidas):
        cx, cy = m + (k % por_linha) * (w + m), m + (k // por_linha) * (h + m + 16)
        fol.paste(x["_img"], (cx, cy))
        rot = x.get("rotulo", os.path.basename(x["arquivo"]))
        rot = rot if acento else sem_acento(rot)
        num = f"{k + 1}  "
        d.text((cx, cy + h + 2), num + legenda(rot, w - d.textlength(num, font=fnt), fnt, d), font=fnt,
               fill=(220, 220, 220))
    fol.save(caminho)
    return caminho


# ---------------------------------------------------------------- entrada

def arquivos(entradas):
    out = []
    for e in entradas:
        if os.path.isdir(e):
            out += sorted(os.path.join(e, f) for f in os.listdir(e) if f.lower().endswith(EXT))
        elif e.lower().endswith(EXT):
            out.append(e)
    return out


def videos_do_json(caminho):
    """Lista (id, título, views) do JSON do resultado.py --coletar (ou do yt-dlp -J)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-auditoria"))
    from resultado import ler_exportacao                               # noqa: E402
    return [(v["id"], v["titulo"], v["views"]) for v in ler_exportacao(caminho) if v.get("id")]


def baixar(videos, pasta):
    os.makedirs(pasta, exist_ok=True)
    feitos = 0
    for vid, _, _ in videos:
        if not VID.match(vid or ""):
            print(f"  id inválido, não baixei: {vid!r} (o id do YouTube tem 6 a 20 letras, números, _ ou -)",
                  file=sys.stderr)
            continue
        destino = os.path.join(pasta, f"{vid}.jpg")
        if os.path.exists(destino):
            continue
        try:
            with urllib.request.urlopen(URL.format(id=vid), timeout=20) as r, open(destino, "wb") as fh:
                fh.write(r.read())
            feitos += 1
        except OSError as e:
            print(f"  não baixou {vid}: {e}", file=sys.stderr)
    return feitos


# ---------------------------------------------------------------- relatório

def analisar(caminhos, rotulos=None, views=None):
    medidas = []
    for c in caminhos:
        try:
            m = medir(c)
        except OSError as e:
            print(f"  não abriu {c}: {e}", file=sys.stderr)
            continue
        base = os.path.splitext(os.path.basename(c))[0]
        m["rotulo"] = (rotulos or {}).get(base, base)
        if views and base in views:
            m["views"] = views[base]
        medidas.append(m)
    if not medidas:
        return None
    med = {k: statistics.median(m[k] for m in medidas) for k in ("brilho", "contraste", "detalhe")}
    for m in medidas:
        m["alertas"] = alertas(m, med)
    pares, mediana_pares = pares_parecidos(medidas)
    return {"medidas": medidas, "mediana": med, "pares": pares, "mediana_pares": mediana_pares}


def br(x, casas=0):
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render(a, out=sys.stdout):
    ms = a["medidas"]
    print(f"\n  THUMBNAILS NO TAMANHO DO FEED  ·  {len(ms)} imagem(ns)", file=out)
    print(f"    mediana do canal: brilho {br(a['mediana']['brilho'])}  contraste {br(a['mediana']['contraste'])}  "
          f"detalhe {br(a['mediana']['detalhe'])}", file=out)
    print(f"\n    {'#':>3}  {'brilho':>6} {'contr.':>6} {'detal.':>6}  thumbnail", file=out)
    for k, m in enumerate(ms, 1):
        v = f"  ({br(m['views'])} views)" if m.get("views") is not None else ""
        print(f"    {k:>3}  {br(m['brilho']):>6} {br(m['contraste']):>6} {br(m['detalhe']):>6}  {m['rotulo'][:60]}{v}",
              file=out)
        for al in m["alertas"]:
            print(f"           ATENÇÃO  {al}", file=out)
    print("\n  OS PARES MAIS PARECIDOS  (mesma composição e mesmas cores: no feed parecem o mesmo vídeo)", file=out)
    if not a["pares"]:
        print("    nenhum par se destaca do resto do canal.", file=out)
    for i, j, sc in a["pares"]:
        print(f"    {br(sc * 100):>3}  {i + 1} {curto(ms[i]['rotulo'])[:34]:<34}  ~  {j + 1} {curto(ms[j]['rotulo'])[:34]}", file=out)
    if a.get("mediana_pares") is not None and a["mediana_pares"] >= MESMA_CARA:
        print(f"    ATENÇÃO  o canal inteiro tem a mesma cara (parecença mediana {br(a['mediana_pares'] * 100)}): "
              "mesma paleta e mesma composição em tudo. É marca, mas o vídeo novo parece repetido.", file=out)
    if a.get("folha"):
        print(f"\n  folha com todas no tamanho do feed: {a['folha']}", file=out)
        print("  Abra e olhe como o espectador vê. Texto, rosto e expressão quem julga é você.", file=out)


def para_json(a):
    return {"mediana": a["mediana"], "folha": a.get("folha"),
            "thumbnails": [{k: v for k, v in m.items() if k not in ("_img", "hist", "hash")} for m in a["medidas"]],
            "mediana_pares": a.get("mediana_pares"),
            "pares": [{"a": a["medidas"][i]["rotulo"], "b": a["medidas"][j]["rotulo"], "parecenca": s}
                      for i, j, s in a["pares"]]}


def main():
    ap = argparse.ArgumentParser(description="As thumbnails no tamanho do feed, e quais se repetem.")
    ap.add_argument("entradas", nargs="*", help="imagens ou pastas com imagens")
    ap.add_argument("--json", help="canal-publico.json do resultado.py --coletar: usa os títulos e as views")
    ap.add_argument("--baixar", action="store_true", help="com --json, baixa as thumbnails do YouTube para a --pasta")
    ap.add_argument("--pasta", default="thumbs", help="onde ficam as thumbnails do --json (padrão thumbs)")
    ap.add_argument("--folha", default="folha-thumbs.png", help="imagem com todas no tamanho do feed ('' para não gerar)")
    ap.add_argument("--limite", type=float, default=PARECIDA, help=f"parecença para juntar (padrão {PARECIDA})")
    ap.add_argument("--saida-json", help="grava a análise em JSON")
    a = ap.parse_args()
    exigir_pillow()

    rotulos, views, caminhos = {}, {}, arquivos(a.entradas)
    if a.json:
        vids = videos_do_json(a.json)
        rotulos = {vid: t for vid, t, _ in vids}
        views = {vid: v for vid, _, v in vids}
        if a.baixar:
            print(f"baixando {len(vids)} thumbnail(s) para {a.pasta}/ ...", file=sys.stderr)
            baixar(vids, a.pasta)
        caminhos += [os.path.join(a.pasta, f"{vid}.jpg") for vid, _, _ in vids
                     if os.path.exists(os.path.join(a.pasta, f"{vid}.jpg"))]
    if not caminhos:
        ap.error("nenhuma imagem. Passe imagens, uma pasta, ou --json canal-publico.json --baixar")

    an = analisar(caminhos, rotulos, views)
    if not an:
        sys.exit("nenhuma imagem abriu.")
    an["pares"], an["mediana_pares"] = pares_parecidos(an["medidas"], a.limite)
    if a.folha:
        an["folha"] = folha(an["medidas"], a.folha)
    render(an)
    if a.saida_json:
        with open(a.saida_json, "w", encoding="utf-8") as fh:
            json.dump(para_json(an), fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
