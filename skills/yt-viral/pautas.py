#!/usr/bin/env python3
"""pautas.py - os vídeos que explodiram no nicho nos últimos dias, contra o normal do próprio canal.

View bruta mede o tamanho do canal. Um vídeo de 300 mil num canal que costuma fazer
5 mil é um sinal; um vídeo de 300 mil num canal que costuma fazer 1 milhão, não.
Esta ferramenta procura os vídeos recentes do nicho, calcula o múltiplo de cada um
sobre a mediana do próprio canal e mostra os que estouraram, com a fórmula do título
e os traços que se repetem entre eles. É pauta e embalagem que o público quer agora.

Uso
  python3 pautas.py culinaria                          # termos de busca do nicho (nichos.json)
  python3 pautas.py culinaria --termos "bolo de pote,marmita fit"
  python3 pautas.py games --dias 15 --min-multiplo 5
  python3 pautas.py culinaria --formato short          # Shorts em vez de vídeos longos
  python3 pautas.py culinaria --canal bia              # grava pautas.md na pasta do canal
  python3 pautas.py culinaria --json

Usa o yt-dlp (python3 -m pip install yt-dlp), só páginas públicas. Leva alguns
minutos: lista cada canal encontrado para achar o normal dele. Só canais em
português do Brasil entram.
"""

import argparse
import datetime
import json
import os
import re
import statistics
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ("yt-roteiro", "yt-canais", "yt-auditoria", "yt-titulo"):
    sys.path.insert(0, os.path.join(HERE, "..", _p))
import canais  # noqa: E402
from calibrar import idioma, listar, ytdlp  # noqa: E402
from gancho import classify  # noqa: E402

SHORT_MAX = 180


def formato(dur):
    return "short" if dur is not None and dur <= SHORT_MAX else "longo"


def buscar(exe, termo, n):
    """Os vídeos mais recentes da busca (ytsearchdate), em lista plana."""
    r = subprocess.run(exe + ["--flat-playlist", "-J", "--no-warnings", f"ytsearchdate{n}:{termo}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return [e for e in json.loads(r.stdout).get("entries") or [] if isinstance(e, dict)]
    except ValueError:
        print(f"  a busca \"{termo}\" falhou: {r.stderr.strip()[-200:]}", file=sys.stderr)
        return []


def data_do_video(exe, vid):
    """A data de publicação de um vídeo (a busca plana não traz). None se não der."""
    r = subprocess.run(exe + ["-J", "--no-warnings", "--skip-download", f"https://www.youtube.com/watch?v={vid}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(r.stdout).get("upload_date")
        return datetime.date(int(d[:4]), int(d[4:6]), int(d[6:8])) if d else None
    except (ValueError, TypeError, AttributeError):
        return None


def url_canal(e):
    if e.get("channel_url"):
        return e["channel_url"].rstrip("/")
    if e.get("channel_id"):
        return f"https://www.youtube.com/channel/{e['channel_id']}"
    return None


def cacar(exe, termos, fmt="longo", por_busca=50, min_views=1000, max_canais=25, min_multiplo=3.0,
          dias=30, detalhar=20, hoje=None):
    hoje = hoje or canais.hoje()
    candidatos, vistos = [], set()
    for t in termos:
        for e in buscar(exe, t, por_busca):
            if not e.get("id") or e["id"] in vistos or e.get("view_count") is None:
                continue
            if formato(e.get("duration")) != fmt or e["view_count"] < min_views:
                continue
            u = url_canal(e)
            if not u:
                continue
            vistos.add(e["id"])
            candidatos.append(dict(e, _canal=u, _termo=t))
    # canais pelo candidato mais visto: são os que mais podem ter outlier
    por_canal = {}
    for c in sorted(candidatos, key=lambda c: -c["view_count"]):
        por_canal.setdefault(c["_canal"], []).append(c)
    resultado, pulados = [], {"lingua": 0, "poucos": 0}
    for url in list(por_canal)[:max_canais]:
        aba = url + ("/shorts" if fmt == "short" else "/videos")
        nome, vids = listar(exe, aba, 30)
        if not vids or len(vids) < 6:
            pulados["poucos"] += 1
            continue
        if idioma([v.get("title") or "" for v in vids]) != "pt":
            pulados["lingua"] += 1
            continue
        mediana = statistics.median(v["view_count"] for v in vids)
        if not mediana:
            continue
        for c in por_canal[url]:
            mult = c["view_count"] / mediana
            if mult >= min_multiplo:
                resultado.append({"id": c["id"], "titulo": c.get("title") or "", "canal": nome or c.get("channel") or url,
                                  "url_canal": url, "views": c["view_count"], "mediana_canal": round(mediana),
                                  "multiplo": round(mult, 1), "duracao": c.get("duration"), "termo": c["_termo"]})
    resultado.sort(key=lambda r: -r["multiplo"])
    for r in resultado[:detalhar]:
        d = data_do_video(exe, r["id"])
        r["publicado"] = d.isoformat() if d else None
        r["idade_dias"] = (hoje - d).days if d else None
    if dias:
        resultado = [r for r in resultado if r.get("idade_dias") is None or r["idade_dias"] <= dias]
        resultado = [r for r in resultado if "idade_dias" in r]           # só os que foram detalhados
    for r in resultado:
        fid, nome, _ = classify(promessa(r["titulo"]))
        r["formula"], r["formula_nome"] = fid, nome
    return resultado, pulados


def promessa(titulo):
    m = re.match(r"^([^:]{3,45}):\s+(\S.*)$", titulo)
    return m.group(2) if m else titulo


def em_comum(resultado):
    """Fórmulas e traços do título que mais se repetem entre os vídeos que explodiram."""
    from resultado import TRACOS
    formulas, tracos = {}, {}
    for r in resultado:
        if r["formula"]:
            formulas[r["formula_nome"]] = formulas.get(r["formula_nome"], 0) + 1
        for nome, rx in TRACOS.items():
            if re.search(rx, r["titulo"], re.I):
                tracos[nome] = tracos.get(nome, 0) + 1
    ordem = lambda d: sorted(d.items(), key=lambda x: -x[1])                       # noqa: E731
    return {"formulas": ordem(formulas), "tracos": ordem(tracos)}


def br(x, casas=0):
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mil(n):
    return br(n / 1e6, 1) + " mi" if n >= 1e6 else br(n / 1e3, 1) + " mil" if n >= 1e3 else br(n)


def render(nicho, res, comum, pulados, dias, fmt, out=None):
    out = out or sys.stdout
    print(f"\n  PAUTAS DO NICHO {nicho}  ·  {len(res)} vídeo(s) {fmt} que explodiram"
          + (f" nos últimos {dias} dias" if dias else ""), file=out)
    if pulados["lingua"] or pulados["poucos"]:
        print(f"  ({pulados['lingua']} canal(is) fora por não ser português, {pulados['poucos']} com poucos vídeos)",
              file=out)
    if not res:
        print("\n  Nenhum vídeo estourou o próprio canal nesse período. Tente --dias 60, --min-multiplo 2 ou "
              "--termos com outras palavras do nicho.", file=out)
        return
    print(f"\n    {'múlt.':>6} {'views':>9} {'normal':>9} {'idade':>6}  título  ·  canal", file=out)
    for r in res[:25]:
        idade = f"{r['idade_dias']}d" if r.get("idade_dias") is not None else "-"
        print(f"    {br(r['multiplo'], 1):>5}x {mil(r['views']):>9} {mil(r['mediana_canal']):>9} {idade:>6}  "
              f"{r['titulo'][:62]}  ·  {r['canal'][:24]}", file=out)
        if r["formula"]:
            print(f"    {'':>34}fórmula: {r['formula_nome']}", file=out)
    if comum["formulas"] or comum["tracos"]:
        print("\n  O QUE SE REPETE ENTRE OS QUE EXPLODIRAM", file=out)
        if comum["formulas"]:
            print("    fórmulas: " + ", ".join(f"{n} ({k})" for n, k in comum["formulas"][:5]), file=out)
        if comum["tracos"]:
            print("    traços:   " + ", ".join(f"{n} ({k})" for n, k in comum["tracos"][:5]), file=out)
    print("\n  Use o assunto e a embalagem como ponto de partida, nunca o título copiado: escreva no ângulo e na\n"
          "  voz do seu canal (/yt-titulo, /yt-roteiro). Molde repetido é a regra de conteúdo inautêntico.", file=out)


def para_markdown(nicho, res, comum, dias):
    lin = [f"# Pautas do nicho {nicho}", "", "Vídeos que explodiram (múltiplo sobre o próprio canal)"
           + (f", últimos {dias} dias." if dias else "."), ""]
    for r in res[:25]:
        lin.append(f"- {br(r['multiplo'], 1)}x · {r['titulo']} · {r['canal']} · {mil(r['views'])} views"
                   + (f" · fórmula: {r['formula_nome']}" if r["formula"] else ""))
    if comum["formulas"]:
        lin += ["", "Fórmulas que se repetem: " + ", ".join(f"{n} ({k})" for n, k in comum["formulas"][:5])]
    return "\n".join(lin) + "\n"


def pasta_pautas():
    return os.path.join(canais.base_dir(), "pautas")


def main():
    ap = argparse.ArgumentParser(description="Os vídeos que explodiram no nicho, contra o normal do próprio canal.")
    ap.add_argument("nicho", help="chave do nicho (canais.py nichos)")
    ap.add_argument("--termos", help="termos de busca extras, separados por vírgula")
    ap.add_argument("--so-termos", action="store_true", help="usa só os --termos, sem os do nicho")
    ap.add_argument("--formato", choices=["longo", "short"], default="longo")
    ap.add_argument("--dias", type=int, default=30, help="idade máxima do vídeo (padrão 30; 0 = sem limite)")
    ap.add_argument("--min-multiplo", type=float, default=3.0, help="quantas vezes o normal do canal (padrão 3)")
    ap.add_argument("--min-views", type=int, default=1000)
    ap.add_argument("--max-canais", type=int, default=25, help="quantos canais listar (padrão 25)")
    ap.add_argument("--canal", help="grava pautas.md na pasta deste canal")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    nichos = canais.nichos()
    if a.nicho not in nichos:
        sys.exit(f"nicho desconhecido: {a.nicho}. Veja: canais.py nichos")
    termos = [] if a.so_termos else list(nichos[a.nicho].get("busca") or [])
    termos += [t.strip() for t in (a.termos or "").split(",") if t.strip()]
    if not termos:
        sys.exit("sem termos de busca: passe --termos \"palavra1,palavra2\"")
    print(f"procurando em {len(termos)} termo(s): {', '.join(termos)} (alguns minutos)...", file=sys.stderr)
    res, pulados = cacar(ytdlp(), termos, a.formato, min_views=a.min_views, max_canais=a.max_canais,
                         min_multiplo=a.min_multiplo, dias=a.dias)
    comum = em_comum(res)
    os.makedirs(pasta_pautas(), exist_ok=True)
    with open(os.path.join(pasta_pautas(), f"{a.nicho}.json"), "w", encoding="utf-8") as fh:
        json.dump({"nicho": a.nicho, "data": canais.hoje().isoformat(), "formato": a.formato, "dias": a.dias,
                   "videos": res, "em_comum": comum}, fh, ensure_ascii=False, indent=1)
    if a.json:
        print(json.dumps({"videos": res, "em_comum": comum, "pulados": pulados}, ensure_ascii=False, indent=1))
    else:
        render(a.nicho, res, comum, pulados, a.dias, a.formato)
    if a.canal:
        nome = canais.resolver(a.canal)
        if not nome:
            sys.exit(f"canal {a.canal} não encontrado")
        with open(os.path.join(canais.pasta(nome), "pautas.md"), "w", encoding="utf-8") as fh:
            fh.write(para_markdown(a.nicho, res, comum, a.dias))


if __name__ == "__main__":
    main()
