#!/usr/bin/env python3
"""
batidas.py - cronometra um roteiro de vídeo longo antes de gravar e aponta onde
ele vai vazar.

O roteiro é um arquivo de texto com uma batida por parágrafo (parágrafos
separados por linha em branco). Dentro de cada batida, linhas no formato
[NA TELA: ...] dizem o que aparece na tela e não são faladas. Uma linha [PUBLI]
marca a leitura de patrocínio (o script também reconhece pelas palavras).

    O seu vídeo morre nos primeiros 30 segundos. E não é o assunto.
    [NA TELA: gráfico de retenção caindo em 0:30]

    Hoje eu vou abrir a retenção de três vídeos meus e mostrar onde cada um vazou.
    [NA TELA: Studio aberto na aba Engajamento]

O que ele confere, com a velocidade de fala do canal:
  GANCHO       a primeira batida cabe nos primeiros 15 segundos? (e a nota dela)
  VIRADA       o corpo começa até 0:45, sem vinheta, saudação ou pedido de inscrição?
  TELA         toda batida diz o que está na tela? Algum trecho fica parado demais?
  PUBLI        a identificação chega nos primeiros 30 segundos? Em que minuto entra a leitura?
  FECHO        um pedido só no fim?
  DURAÇÃO      o total contra o alvo

O tempo é estimado por palavras por minuto: serve para achar o problema antes
de gravar, não para substituir o cronômetro. Cronometre a sua fala uma vez e
passe --ppm, ou crie o canal com a velocidade certa no /yt-canais.

Uso
  python3 batidas.py roteiro.txt
  python3 batidas.py roteiro.txt --ppm 170 --alvo 10:00
  python3 batidas.py roteiro.txt --canal lia --json
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gancho import FLAGS, faixas_do, score as hook_score  # noqa: E402


def _regras(secao):
    try:
        with open(os.path.join(HERE, "..", "yt-canais", "regras.json"), encoding="utf-8") as fh:
            return json.load(fh).get(secao, {})
    except (OSError, ValueError):
        return {}


_R = _regras("roteiro")
PPM = _R.get("palavras_por_minuto", 150)
HOOK_S = _R.get("gancho_segundos", 15)
TURN_S = _R.get("virada_ate_segundos", 45)
AD_ID_S = _R.get("publi_identificar_ate_segundos", 30)

SCREEN_RE = re.compile(r"^\s*\[(?:NA TELA|TELA|B-?ROLL|CORTE)\s*:?\s*(.*?)\]\s*$", re.IGNORECASE)
TAG_RE = re.compile(r"^\s*\[(PUBLI|PATROC[ÍI]NIO|GANCHO|VIRADA|FECHO)(?:\s*:\s*(.*?))?\]\s*$", re.IGNORECASE)
WORD_RE = re.compile(r"[\wÀ-ÿ%$'’-]+")
AD_READ_RE = re.compile(r"(?i)\b(?:patroc[íi]n\w*|oferecimento|oferece este v[íi]deo|parceria paga|"
                        r"link de afiliad\w*|cupom|c[óo]digo de desconto|publi(?:cidade)?)\b")
AD_ID_RE = re.compile(r"(?i)(?:#publi\b|\bpubli(?:cidade)?\b|\bpatroc[íi]n\w*|\bparceria paga\b|"
                      r"\bv[íi]deo tem (?:patroc|parceria)|\blinks? de afiliad|\boferecimento\b)")
ASKS = {
    "inscrição": r"\b(?:se inscrev[ea]|inscreva-se|inscri[çc][ãa]o)\b",
    "like": r"\b(?:like|joinha|deix[ae] (?:o seu |seu )?gostei)\b",
    "sininho": r"\bsininho|notifica[çc][õo]es\b",
    "comentário": r"\bcoment[ae]\b|\bcomenta(?:m|ndo)?\b|\bnos coment[áa]rios\b",
    "link": r"\blink (?:na|da) descri[çc][ãa]o\b|\bna descri[çc][ãa]o\b",
    "próximo vídeo": r"\bpr[óo]ximo v[íi]deo\b|\bv[íi]deo (?:aqui|na tela|ao lado)\b|\bassist[ae] (?:esse|este) (?:aqui|outro)\b",
    "compartilhar": r"\bcompartilh[ae]\b|\bmand[ae] (?:pra|para) (?:quem|um amigo)\b",
    "grupo ou comunidade": r"\bgrupo\b|\bcomunidade\b|\bcanal de membros\b|\bseja membro\b",
}


def parse(text):
    beats = []
    for block in re.split(r"\n\s*\n", text.strip()):
        spoken, screens, tags = [], [], set()
        for line in block.splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            m = SCREEN_RE.match(line)
            if m:
                screens.append(m.group(1).strip())
                continue
            t = TAG_RE.match(line)
            if t:
                tag = t.group(1).upper().replace("Í", "I")
                tags.add("PUBLI" if tag.startswith("PATROC") else tag)
                if t.group(2) and tag == "PUBLI":
                    screens.append(t.group(2).strip())
                continue
            spoken.append(line.strip())
        fala = " ".join(spoken)
        if fala or screens:
            if AD_READ_RE.search(fala):
                tags.add("PUBLI")
            beats.append({"fala": fala, "telas": screens, "marcas": sorted(tags)})
    return beats


def mmss(s):
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def parse_time(v):
    if v is None:
        return None
    if ":" in v:
        p = [int(x) for x in v.split(":")]
        return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]
    return float(v.replace(",", "."))


def analyse(beats, ppm=PPM, alvo=None, max_tela=40, faixas=None):
    t = 0.0
    for b in beats:
        b["palavras"] = len(WORD_RE.findall(b["fala"]))
        b["segundos"] = round(b["palavras"] / ppm * 60, 1)
        b["inicio"], b["fim"] = round(t, 1), round(t + b["segundos"], 1)
        t += b["segundos"]
    total = t
    checks = []

    def add(level, item, msg):
        checks.append({"nivel": level, "item": item, "msg": msg})

    if not beats:
        add("ERRO", "ROTEIRO", "nenhuma batida encontrada - separe as batidas com uma linha em branco")
        return {"batidas": [], "total": 0, "ppm": ppm, "checagens": checks}

    # GANCHO
    first = beats[0]
    hs = hook_score(first["fala"], faixas) if first["fala"] else None
    nota = f", nota {hs['nota']} {hs['faixa']} ({hs['formula']})" if hs else ""
    if first["segundos"] > HOOK_S:
        add("ATENÇÃO", "GANCHO", f"a primeira batida dura ~{first['segundos']:.0f}s - o gancho cabe em {HOOK_S}s"
                                 f"{nota}. Corte ou divida")
    elif hs and hs["nota"] < 55:
        add("ATENÇÃO", "GANCHO", f"primeira batida em ~{first['segundos']:.0f}s{nota}. Rode o gancho.py com "
                                 "outras opções antes de gravar")
    else:
        add("OK", "GANCHO", f"primeira batida em ~{first['segundos']:.0f}s{nota}")

    # VIRADA
    abertura = " ".join(b["fala"] for b in beats if b["inicio"] < TURN_S)
    flags = [msg for pat, msg in FLAGS if pat.search(abertura)]
    for f in flags:
        add("ERRO", "VIRADA", f"nos primeiros {TURN_S}s: {f}")
    if len(beats) >= 3:
        corpo = beats[2]["inicio"]
        if corpo > TURN_S:
            add("ATENÇÃO", "VIRADA", f"o corpo (batida 3) só começa em {mmss(corpo)} - a virada tem que terminar "
                                     f"até {mmss(TURN_S)}")
        elif not flags:
            add("OK", "VIRADA", f"o corpo começa em {mmss(corpo)}")

    # TELA
    sem = [i + 1 for i, b in enumerate(beats) if not b["telas"] and b["palavras"]]
    if sem:
        add("ATENÇÃO", "TELA", f"batida(s) sem [NA TELA: ...]: {', '.join(map(str, sem[:12]))} - rosto falando "
                               "sem nada para olhar é podcast")
    paradas = []
    for i, b in enumerate(beats):
        trecho = b["segundos"] / max(1, len(b["telas"]))
        if trecho > max_tela:
            paradas.append(f"#{i + 1} ({mmss(b['inicio'])}, ~{trecho:.0f}s)")
    if paradas:
        add("ATENÇÃO", "TELA", f"tela parada por mais de {max_tela}s: {', '.join(paradas[:8])} - mude o quadro "
                               "ou divida a batida")
    if not sem and not paradas:
        add("OK", "TELA", "toda batida diz o que está na tela, nenhuma fica parada demais")

    # PUBLI
    publi = [i for i, b in enumerate(beats) if "PUBLI" in b["marcas"]]
    if publi:
        cedo = " ".join(b["fala"] + " " + " ".join(b["telas"]) for b in beats if b["inicio"] < AD_ID_S)
        if AD_ID_RE.search(cedo):
            add("OK", "PUBLI", f"identificada nos primeiros {AD_ID_S}s")
        else:
            add("ERRO", "PUBLI", f"o vídeo tem publi e nada a identifica nos primeiros {AD_ID_S}s. Uma frase ou "
                                 "uma cartela na abertura resolve (ver ../yt-canais/regras.md)")
        for i in publi:
            b = beats[i]
            msg = f"leitura na batida {i + 1}, em {mmss(b['inicio'])}, ~{b['segundos']:.0f}s"
            if i == 0:
                add("ATENÇÃO", "PUBLI", msg + " - abrindo o vídeo ela come o gancho; identifique cedo e leia depois "
                                              "da primeira entrega")
            elif b["segundos"] > 60:
                add("ATENÇÃO", "PUBLI", msg + " - mais de um minuto de leitura vira penhasco")
            else:
                add("OK", "PUBLI", msg)

    # FECHO
    last = beats[-1]["fala"].lower()
    pedidos = [k for k, pat in ASKS.items() if re.search(pat, last)]
    if len(pedidos) > 1:
        add("ATENÇÃO", "FECHO", f"{len(pedidos)} pedidos no fim ({', '.join(pedidos)}) - escolha um")
    elif pedidos:
        add("OK", "FECHO", f"um pedido: {pedidos[0]}")
    meio = [i + 1 for i, b in enumerate(beats[:-1]) if i > 0 and re.search(ASKS["inscrição"], b["fala"].lower())]
    if meio:
        add("ATENÇÃO", "FECHO", f"pedido de inscrição no meio (batida {', '.join(map(str, meio))}) - "
                                "ele custa retenção onde está")

    # DURAÇÃO
    if alvo:
        diff = total - alvo
        level = "OK" if abs(diff) <= alvo * 0.1 else "ATENÇÃO"
        add(level, "DURAÇÃO", f"~{mmss(total)} contra o alvo de {mmss(alvo)} "
                              f"({'+' if diff >= 0 else '-'}{mmss(abs(diff))})")
    else:
        add("OK", "DURAÇÃO", f"~{mmss(total)} a {ppm} palavras por minuto")
    return {"batidas": beats, "total": round(total, 1), "ppm": ppm, "checagens": checks}


def ppm_do_canal(nome):
    try:
        sys.path.insert(0, os.path.join(HERE, "..", "yt-canais"))
        import canais                                                    # noqa: E402
        n = canais.resolver(nome) if nome else canais.ativo()
        return canais.ler_meta(n).get("ppm") if n else None
    except Exception:
        return None


def render(r, out=sys.stdout):
    print(f"\n  MAPA DE BATIDAS  ·  {len(r['batidas'])} batidas  ·  {r['ppm']} ppm  ·  ~{mmss(r['total'])}\n", file=out)
    for i, b in enumerate(r["batidas"], 1):
        marca = (" [" + ", ".join(b["marcas"]) + "]") if b["marcas"] else ""
        print(f"  {mmss(b['inicio']):>6} - {mmss(b['fim']):<6} #{i:<3} {b['palavras']:>4} pal  "
              f"tela x{len(b['telas'])}{marca}  {b['fala'][:52]}", file=out)
    print(file=out)
    for c in r["checagens"]:
        print(f"  {c['nivel']:<8} {c['item']:<9} {c['msg']}", file=out)
    print(file=out)


def main():
    ap = argparse.ArgumentParser(description="Cronometra um roteiro de vídeo longo, batida por batida.")
    ap.add_argument("roteiro", help="arquivo de texto, uma batida por parágrafo")
    ap.add_argument("--ppm", type=int, help="palavras por minuto (padrão: o do canal, ou 150)")
    ap.add_argument("--canal", help="usa a velocidade e as faixas de gancho do nicho deste canal")
    ap.add_argument("--alvo", help="duração alvo, em segundos ou 10:00")
    ap.add_argument("--max-tela", type=float, default=40, help="segundos máximos com a mesma tela (padrão 40)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.roteiro):
        print(f"arquivo não encontrado: {a.roteiro}", file=sys.stderr)
        sys.exit(2)
    with open(a.roteiro, encoding="utf-8") as fh:
        beats = parse(fh.read())
    ppm = a.ppm or ppm_do_canal(a.canal) or PPM
    try:
        faixas = faixas_do(canal=a.canal) if a.canal else None
    except Exception:
        faixas = None
    r = analyse(beats, ppm, parse_time(a.alvo), a.max_tela, faixas)
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        render(r)
    sys.exit(1 if any(c["nivel"] == "ERRO" for c in r["checagens"]) else 0)


if __name__ == "__main__":
    main()
