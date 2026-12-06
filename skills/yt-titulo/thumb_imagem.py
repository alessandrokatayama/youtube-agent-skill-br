#!/usr/bin/env python3
"""thumb_imagem.py - a legibilidade do texto da thumbnail no tamanho do feed.

O thumb.py mede brilho, contraste e detalhe, mas não lê o texto: quem julga
texto, rosto e expressão é você, olhando a folha. Este script mede o que dá
para medir e diz o resto na cara:

  OCR (quando existe)  tesseract + pytesseract: lê o texto da imagem e mede a
                       altura de cada palavra no tamanho do feed (168x94).
                       Texto legível no feed: letra com 8 px ou mais de altura
                       no tamanho do feed e confiança mediana 50 ou mais.
                       É heurística, não medição de olho humano.
  Sem OCR             sem tesseract, não há o que medir: o script diz isso e
                       dá só a heurística de contraste/brilho do thumb.py
                       (contraste 12 ou mais, brilho entre 20 e 88).
  Rosto e emoção      não há detecção aqui: o script devolve um checklist
                       manual (rosto visível a 168 px? emoção legível?),
                       porque prometer detecção sem dependência seria mentira.
  3 variações         três pontos de partida para o texto, a partir do texto
                       que você passar: só a promessa (4 palavras), pergunta
                       e duas palavras. São sugestões, não medição.

Uso
  python3 thumb_imagem.py thumb.jpg --texto "SEM ACADEMIA"
  python3 thumb_imagem.py thumb.jpg --texto "SEM ACADEMIA" --json
  Sem --texto, mede só a imagem (e o OCR, se existir, lê o texto dela).

Para o OCR: instale o tesseract no sistema e `pip install pytesseract`.
"""

import argparse
import json
import os
import re
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thumb  # noqa: E402

try:
    import pytesseract
except ImportError:                                            # pragma: no cover - depende da máquina
    pytesseract = None

# YT_BR_SEM_OCR=1 desliga o OCR (para testar o caminho sem OCR numa máquina que tem o tesseract)
OCR = (pytesseract is not None and shutil.which("tesseract") is not None
       and os.environ.get("YT_BR_SEM_OCR", "") not in ("1", "sim", "true"))
ALTURA_MINIMA_PX = 8       # altura da letra no tamanho do feed (168x94) para ler sem esforço
CONFIANCA_MINIMA = 50      # confiança mediana do OCR para confiar no texto lido
PALAVRAS_PARA = {"de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "e", "o", "a", "os", "as",
                 "um", "uma", "que", "se", "com", "por", "para", "é"}


def medir_imagem(caminho):
    """Brilho/contraste/detalhe do thumb.py + tamanho original."""
    from PIL import Image
    m = thumb.medir(caminho)
    with Image.open(caminho) as im:
        m["largura"], m["altura"] = im.size
    return m


def ler_texto_ocr(caminho):
    """[(palavra, confiança, altura_no_feed)] ou None quando não há OCR."""
    if not OCR:
        return None
    from PIL import Image
    with Image.open(caminho) as im:
        largura = im.size[0]
        dados = pytesseract.image_to_data(im, lang="por+eng", output_type=pytesseract.Output.DICT)
    out = []
    for i, texto in enumerate(dados.get("text", [])):
        if not texto.strip():
            continue
        try:
            conf = float(dados["conf"][i])
        except (ValueError, TypeError):
            continue
        if conf < 0:
            continue
        altura_feed = dados["height"][i] * thumb.FEED[0] / max(1, largura)
        out.append({"palavra": texto, "confianca": round(conf, 1), "altura_feed_px": round(altura_feed, 1)})
    return out


def legibilidade(medida, palavras):
    """(veredito, motivos). Com OCR: mede. Sem OCR: só a heurística, e diz isso."""
    motivos = []
    if palavras is None:
        motivos.append("sem OCR (instale o tesseract e pip install pytesseract): o texto não foi lido")
        if medida["contraste"] < 12:
            motivos.append(f"contraste {medida['contraste']} (abaixo de 12: nada se destaca pequeno)")
        if medida["brilho"] < 20:
            motivos.append(f"brilho {medida['brilho']} (abaixo de 20: vira borrão no feed)")
        elif medida["brilho"] > 88:
            motivos.append(f"brilho {medida['brilho']} (acima de 88: some no fundo branco)")
        return ("não medido" if not motivos[1:] else "duvidoso", motivos)
    if not palavras:
        return "ilegível", ["o OCR não achou texto na imagem"]
    import statistics
    alturas = [p["altura_feed_px"] for p in palavras]
    confs = [p["confianca"] for p in palavras]
    med_alt, med_conf = statistics.median(alturas), statistics.median(confs)
    if med_alt < ALTURA_MINIMA_PX:
        motivos.append(f"letra com {med_alt} px no feed (o mínimo legível é {ALTURA_MINIMA_PX} px)")
    if med_conf < CONFIANCA_MINIMA:
        motivos.append(f"confiança mediana do OCR {med_conf} (abaixo de {CONFIANCA_MINIMA}: o texto pode estar borrado)")
    if not motivos:
        motivos.append(f"letra com {med_alt} px no feed e confiança {med_conf}: lê sem esforço")
        return "legível", motivos
    return "duvidoso" if med_alt >= ALTURA_MINIMA_PX * 0.6 else "ilegível", motivos


def checklist_rosto():
    """Rosto e emoção não são detectados aqui: o que olhar na folha, à mão."""
    return ["rosto visível a 168 px de largura (ou some no feed)?",
            "a emoção se lê sem ampliar (surpresa, dúvida, riso)?",
            "o rosto compete com o texto ou os dois cabem?",
            "o fundo atrás do rosto é limpo ou vira ruído pequeno?"]


def sugerir_variacoes(texto):
    """Três pontos de partida para o texto da thumbnail, a partir do texto dado."""
    base = thumb.curto(texto or "").strip()
    palavras = [p for p in re.findall(r"[A-Za-zÀ-ÿ0-9]+", base)]
    so_promessa = " ".join(palavras[:4])
    pergunta = base[:1].upper() + base[1:] if base else ""
    if pergunta and not pergunta.endswith("?"):
        pergunta += "?"
    informativas = [p for p in palavras if p.lower() not in PALAVRAS_PARA]
    duas = " ".join(sorted(informativas, key=len, reverse=True)[:2]) if len(informativas) >= 2 else so_promessa
    return [{"formato": "só a promessa (4 palavras)", "texto": so_promessa},
            {"formato": "pergunta", "texto": pergunta},
            {"formato": "duas palavras", "texto": duas}]


def analisar(caminho, texto=None):
    m = medir_imagem(caminho)
    palavras = ler_texto_ocr(caminho)
    veredito, motivos = legibilidade(m, palavras)
    return {"arquivo": caminho, "brilho": m["brilho"], "contraste": m["contraste"], "detalhe": m["detalhe"],
            "ocr_disponivel": OCR, "palavras_ocr": palavras,
            "legibilidade": veredito, "motivos": motivos,
            "checklist_rosto": checklist_rosto(),
            "variacoes": sugerir_variacoes(texto) if texto else []}


def render(a, out=sys.stdout):
    print(f"\n  THUMBNAIL — LEGIBILIDADE  ·  {a['arquivo']}", file=out)
    print(f"    brilho {a['brilho']}  contraste {a['contraste']}  detalhe {a['detalhe']}", file=out)
    print(f"    OCR: {'disponível' if a['ocr_disponivel'] else 'indisponível'}", file=out)
    if a["palavras_ocr"]:
        print("    texto lido: " + " ".join(p["palavra"] for p in a["palavras_ocr"]), file=out)
    print(f"    legibilidade: {a['legibilidade'].upper()}", file=out)
    for m in a["motivos"]:
        print(f"      - {m}", file=out)
    print("    rosto e emoção (olhe na folha, à mão):", file=out)
    for c in a["checklist_rosto"]:
        print(f"      [ ] {c}", file=out)
    if a["variacoes"]:
        print("    3 variações de texto (pontos de partida, não medição):", file=out)
        for v in a["variacoes"]:
            print(f"      {v['formato']}: {v['texto']}", file=out)


def main():
    ap = argparse.ArgumentParser(description="A legibilidade do texto da thumbnail no tamanho do feed.")
    ap.add_argument("imagem", help="a thumbnail (jpg, png ou webp)")
    ap.add_argument("--texto", default="", help="o texto da thumbnail, para sugerir 3 variações")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    thumb.exigir_pillow()
    try:
        r = analisar(a.imagem, a.texto)
    except OSError as e:
        ap.error(f"não abri {a.imagem}: {e}")
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        render(r)


if __name__ == "__main__":
    main()
