#!/usr/bin/env python3
"""plano.py - valida um plano de semana do /yt-plano antes de ele virar promessa.

O /yt-plano diz: plano que não cabe na semana é lista de arrependimentos. Este
script confere o plano em JSON contra as regras da skill, e só isso — ele não
escreve o plano por você:

  ERRO (o plano não vale)
  - as horas somadas passam das horas que o criador realmente tem;
  - não há UM âncora, ou há mais de um;
  - o âncora e o barato são o mesmo formato com outro tema;
  - mais de 3 vídeos longos na semana (três envios, não sete).
  AVISO (vale, mas olhe)
  - menos de 3 Shorts cortados do âncora (o plano pede três);
  - vídeo sem dia, ou sem horas;
  - Short que não diz de qual vídeo longo foi cortado.

Formato do plano (JSON)
  {"canal": "lia", "horas_disponiveis": 10, "videos": [
     {"titulo": "A retenção dos 30 segundos", "formato": "análise de dados",
      "tipo": "ancora", "horas": 6, "dia": "quinta"},
     {"titulo": "Eu testei o microfone", "formato": "teste",
      "tipo": "barato", "horas": 2, "dia": "sábado"},
     {"titulo": "O erro dos 30 segundos", "formato": "short",
      "tipo": "short", "origem": "ancora", "horas": 0.5, "dia": "sexta"}]}

"tipo" é ancora, barato ou short; "formato" é o molde do vídeo (tutorial,
análise, reação, lista...). "origem" só vale para short: "ancora" quando o
Short foi cortado do vídeo âncora.

Uso
  python3 plano.py plano.json [--json]
  Sai com código 1 quando há ERRO; com AVISO, sai com 0 e o aviso impresso.
"""

import argparse
import json
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TIPOS = ("ancora", "barato", "short")
MAX_LONGOS = 3
SHORTS_DO_ANCORA = 3


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def validar(plano):
    """Valida um plano (dict). Devolve {erros, avisos, total_horas, ...}."""
    erros, avisos = [], []
    if not isinstance(plano, dict):
        return {"erros": ["o plano precisa ser um objeto JSON."], "avisos": [], "total_horas": 0,
                "longos": 0, "shorts": 0, "shorts_do_ancora": 0}
    horas_disp = _num(plano.get("horas_disponiveis"))
    if horas_disp is None or horas_disp <= 0:
        erros.append("horas_disponiveis precisa ser um número maior que zero (as horas que você realmente tem).")
        horas_disp = 0
    videos = plano.get("videos")
    if not isinstance(videos, list) or not videos:
        erros.append("videos precisa ser uma lista com ao menos um vídeo.")
        return {"erros": erros, "avisos": avisos, "total_horas": 0, "longos": 0, "shorts": 0,
                "shorts_do_ancora": 0}
    total, longos, shorts, shorts_ancora = 0.0, [], [], []
    ancora = barato = None
    for i, v in enumerate(videos, 1):
        if not isinstance(v, dict):
            erros.append(f"vídeo {i}: precisa ser um objeto com titulo, formato, tipo e horas.")
            continue
        titulo = v.get("titulo") or f"vídeo {i}"
        if v.get("tipo") not in TIPOS:
            erros.append(f"{titulo}: tipo precisa ser ancora, barato ou short (veio {v.get('tipo')!r}).")
            continue
        h = _num(v.get("horas"))
        if h is None or h < 0:
            erros.append(f"{titulo}: horas precisa ser um número maior ou igual a zero.")
            h = 0
        total += h
        if not v.get("dia"):
            avisos.append(f"{titulo}: sem dia — marque o dia antes de publicar o plano.")
        if v["tipo"] == "short":
            shorts.append(v)
            if v.get("origem") == "ancora":
                shorts_ancora.append(v)
            elif not v.get("origem"):
                avisos.append(f"{titulo}: Short sem origem — diga de qual vídeo longo ele foi cortado.")
        else:
            longos.append(v)
            if v["tipo"] == "ancora":
                ancora = v
            elif v["tipo"] == "barato":
                barato = v
    if total > horas_disp:
        erros.append(f"o plano custa {total:g}h e você tem {horas_disp:g}h: corte {total - horas_disp:g}h "
                     "antes de prometer a semana.")
    n_ancora = sum(1 for v in videos if isinstance(v, dict) and v.get("tipo") == "ancora")
    if n_ancora == 0:
        erros.append("falta o âncora: o vídeo para o qual a semana existe.")
    elif n_ancora > 1:
        erros.append(f"há {n_ancora} âncoras: a semana tem UM âncora.")
    if ancora and barato and (ancora.get("formato") or "") == (barato.get("formato") or "") and ancora.get("formato"):
        erros.append(f"o âncora e o barato são o mesmo formato ({ancora['formato']!r}): variar o molde é "
                     "regra, não só gosto — série com cara de modelo pronto pode tirar a monetização.")
    if len(longos) > MAX_LONGOS:
        erros.append(f"são {len(longos)} vídeos longos numa semana: três envios, não sete.")
    if len(shorts_ancora) < SHORTS_DO_ANCORA:
        avisos.append(f"só {len(shorts_ancora)} Short(s) cortado(s) do âncora: o plano pede "
                      f"{SHORTS_DO_ANCORA}, cortados do vídeo longo, não escritos à parte.")
    return {"erros": erros, "avisos": avisos, "total_horas": total, "horas_disponiveis": horas_disp,
            "longos": len(longos), "shorts": len(shorts), "shorts_do_ancora": len(shorts_ancora)}


def render(r, out=sys.stdout):
    print(f"\n  PLANO DA SEMANA  ·  {r['total_horas']:g}h de {r['horas_disponiveis']:g}h  ·  "
          f"{r['longos']} longo(s)  ·  {r['shorts']} Short(s) ({r['shorts_do_ancora']} do âncora)", file=out)
    for e in r["erros"]:
        print(f"    ERRO   {e}", file=out)
    for a in r["avisos"]:
        print(f"    AVISO  {a}", file=out)
    if not r["erros"] and not r["avisos"]:
        print("    OK  o plano cabe na semana.", file=out)
    elif not r["erros"]:
        print("    O plano vale, mas olhe os avisos antes de publicar.", file=out)


def main():
    ap = argparse.ArgumentParser(description="Valida um plano de semana do /yt-plano.")
    ap.add_argument("arquivo", help="plano em JSON (ver o docstring do script)")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    a = ap.parse_args()
    try:
        with open(a.arquivo, encoding="utf-8") as fh:
            plano = json.load(fh)
    except (OSError, ValueError) as e:
        ap.error(f"não li {a.arquivo}: {e}")
    r = validar(plano)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        render(r)
    sys.exit(1 if r["erros"] else 0)


if __name__ == "__main__":
    main()
