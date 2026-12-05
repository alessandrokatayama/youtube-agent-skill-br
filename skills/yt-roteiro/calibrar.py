#!/usr/bin/env python3
"""
calibrar.py - mede se a nota do gancho.py separa gancho bom de gancho ruim num
acervo brasileiro, e sugere as faixas FORTE / OK / FRACO a partir do resultado.

É o mesmo teste que o autor original fez em inglês: os primeiros 15 segundos da
legenda automática dos vídeos mais vistos e dos menos vistos de cada canal.

Duas etapas, porque só a primeira precisa de internet:

  1. coletar   roda o yt-dlp na SUA máquina: lista os vídeos de cada canal, pega
               os mais vistos e os menos vistos e baixa só a legenda automática em
               português (nenhum vídeo é baixado). Grava a pasta do acervo e um
               rotulos.tsv.
  2. medir     roda offline: lê o acervo, dá nota aos primeiros 15 segundos de cada
               vídeo e calcula a AUC (a chance de um gancho de vídeo bom tirar nota
               maior que um de vídeo ruim; 0,50 é cara ou coroa, 1,00 é perfeito).

Uso
  python3 calibrar.py coletar "https://www.youtube.com/@canal1" "https://www.youtube.com/@canal2" --pasta acervo
  python3 calibrar.py medir --pasta acervo
  python3 calibrar.py medir --pasta acervo --gravar --nicho culinaria   # faixas próprias do nicho
  python3 calibrar.py medir --tsv meus_ganchos.tsv        # acervo à mão: canal, grupo (bom/ruim), gancho

O que a medição NÃO diz: views dependem de título, thumbnail, assunto, época e
sorte, não só da primeira frase. Uma AUC baixa entre os vídeos de um mesmo canal
é o resultado esperado e honesto, não um defeito a esconder.
"""

import argparse
import csv
import glob
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "yt-edicao"))
from gancho import PROPS, score  # noqa: E402
from cortes import load  # noqa: E402

REGRAS = os.path.join(HERE, "..", "yt-canais", "regras.json")

# Ganchos ruins de propósito, como no teste original: o painel tem que separar estes dos reais.
RUINS = [
    "Fala galera, beleza? Hoje eu vou falar sobre produtividade.",
    "Oi pessoal, sejam muito bem-vindos ao canal.",
    "E aí, turma, tudo certo com vocês? Vamos começar.",
    "Antes de começar, se inscreve no canal e ativa o sininho.",
    "Neste vídeo vamos falar sobre um assunto muito importante.",
    "Hoje eu trouxe um vídeo diferente pra vocês.",
    "Meu nome é Carlos e esse é o meu canal de tecnologia.",
    "Bom dia, boa tarde, boa noite, dependendo de quando você assiste.",
    "Esse vídeo é sobre marketing digital e redes sociais.",
    "Vamos falar sobre um tema incrível e muito poderoso.",
    "Deixa seu like e comenta aqui embaixo o que você achou.",
    "Seja bem-vindo de volta, hoje tem vídeo novo.",
    "Então, gente, hoje o vídeo vai ser rapidinho.",
    "Produtividade é importante porque ajuda a fazer mais coisas.",
    "Tipo, eu queria falar com vocês sobre uma coisa.",
    "Hoje eu vou mostrar algumas dicas legais pra vocês.",
    "Bom, basicamente, esse é um vídeo sobre edição.",
    "Salve, salve, família, mais um vídeo no canal.",
    "No vídeo de hoje a gente vai ver um pouco de tudo.",
    "Olá, tudo bem? Espero que sim. Vamos lá.",
]


# ---------- coletar ----------

def ytdlp():
    """O comando do yt-dlp como lista. No Windows o yt-dlp.exe costuma ficar fora do PATH depois do
    pip install; nesse caso usa o módulo pelo próprio Python (python -m yt_dlp), que funciona igual."""
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        print("yt-dlp não encontrado. Instale com:\n"
              f'  "{sys.executable}" -m pip install -U yt-dlp\n'
              "e rode este comando de novo com o mesmo Python.", file=sys.stderr)
        sys.exit(2)


def listar(exe, url, n):
    url = url.rstrip("/")
    if "/watch" not in url and not url.endswith("/videos"):
        url += "/videos"
    r = subprocess.run(exe + ["--flat-playlist", "-J", "--playlist-end", str(n), url],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        print(f"não consegui listar {url}: {r.stderr.strip()[-200:]}", file=sys.stderr)
        return None, []
    d = json.loads(r.stdout)
    nome = re.sub(r"\s+-\s+(?:Videos|Vídeos)$", "", d.get("channel") or d.get("uploader") or d.get("title") or url)
    vids = [e for e in d.get("entries") or [] if isinstance(e, dict) and e.get("id") and e.get("view_count")]
    return nome, vids


def cmd_coletar(a):
    exe = ytdlp()
    os.makedirs(a.pasta, exist_ok=True)
    rot = os.path.join(a.pasta, "rotulos.tsv")
    linhas = []
    for url in a.canais:
        nome, vids = listar(exe, url, a.n)
        if not vids:
            continue
        vids = vids[a.pular_recentes:]                     # os mais novos ainda estão crescendo
        if len(vids) < 2 * a.extremos:
            print(f"{nome}: só {len(vids)} vídeos com views, preciso de {2 * a.extremos}. Pulado.", file=sys.stderr)
            continue
        vids.sort(key=lambda e: -e["view_count"])
        grupos = [("bom", v) for v in vids[:a.extremos]] + [("ruim", v) for v in vids[-a.extremos:]]
        destino = os.path.join(a.pasta, re.sub(r"[^\w-]+", "_", nome))
        os.makedirs(destino, exist_ok=True)
        ids = [v["id"] for _, v in grupos]
        print(f"{nome}: baixando a legenda de {len(ids)} vídeos (nenhum vídeo é baixado)...", file=sys.stderr)
        subprocess.run(exe + ["--skip-download", "--write-auto-subs", "--write-subs", "--sub-langs", "pt.*",
                        "--sub-format", "vtt", "--sleep-requests", "1", "-o", os.path.join(destino, "%(id)s.%(ext)s")]
                       + [f"https://www.youtube.com/watch?v={i}" for i in ids])
        for g, v in grupos:
            linhas.append({"canal": nome, "id": v["id"], "views": v["view_count"], "grupo": g,
                           "pasta": os.path.relpath(destino, a.pasta)})
    with open(rot, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["canal", "id", "views", "grupo", "pasta"], delimiter="\t")
        w.writeheader()
        w.writerows(linhas)
    print(f"{len(linhas)} vídeos rotulados em {rot}. Agora: calibrar.py medir --pasta {a.pasta}", file=sys.stderr)


# ---------- medir ----------

def abertura(cues, segundos=15):
    """Texto dos primeiros segundos. Tira a repetição da legenda automática, que repete a linha anterior."""
    stream = []
    for s, _e, t in cues:
        if s >= segundos:
            break
        ws = t.split()
        k = min(len(stream), len(ws))
        while k and stream[-k:] != ws[:k]:
            k -= 1
        stream += ws[k:]
    return " ".join(stream)


def limpar(texto):
    """Tira marcações da legenda automática: [música], [risos], >> de troca de falante, entidades HTML."""
    t = re.sub(r"\[[^\]]{1,40}\]", " ", texto)
    t = t.replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&").replace("&quot;", '"')
    t = re.sub(r"\s*>>\s*", " ", t)
    return " ".join(t.split())


def primeira_afirmacao(texto, minimo=9):
    """O gancho que o painel avalia: frases inteiras, desde o começo, até somar pelo menos 9 palavras.

    Os 15 segundos de fala têm uns 40 palavras, e o critério TAMANHO foi feito para a primeira
    afirmação (9 a 24 palavras). Dar nota ao bloco inteiro zera o TAMANHO de quase todo vídeo e
    a nota passa a medir só isso."""
    frases = [f for f in re.split(r"(?<=[.!?])\s+", limpar(texto)) if f]   # "1.000" não é fim de frase
    out = []
    for f in frases:
        out.append(f.strip())
        if len(" ".join(out).split()) >= minimo:
            break
    return " ".join(out)


def sem_mojibake(t):
    """Texto que passou pelo '>' do PowerShell chega com 'Ã§' virado '├º'. Desfaz quando dá."""
    if "├" in t or "┬" in t:
        try:
            return t.encode("cp850").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return t
    return t


def ler_texto(caminho):
    """Lê UTF-8 ou UTF-16. O '>' do Windows PowerShell grava UTF-16, e o PowerShell 7 grava UTF-8."""
    with open(caminho, "rb") as fh:
        dados = fh.read()
    if dados[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dados.decode("utf-16")
    if len(dados) > 1 and dados[1:2] == b"\x00":                  # UTF-16 sem marca no começo
        return dados.decode("utf-16-le")
    return dados.decode("utf-8-sig", errors="replace")


def norm8(t):
    return " ".join(re.findall(r"\w+", t.lower())[:8])


def auc(pos, neg):
    """Chance de um valor de 'pos' ser maior que um de 'neg' (empate vale meio)."""
    if not pos or not neg:
        return None
    ganhos = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return ganhos / (len(pos) * len(neg))


def carregar_acervo(a):
    itens = []
    if getattr(a, "de_json", None):
        d = json.loads(sem_mojibake(ler_texto(a.de_json)))
        for i in d.get("itens") or []:
            if i.get("gancho") and i.get("grupo") in ("bom", "ruim"):
                itens.append({"canal": i.get("canal", "?"), "grupo": i["grupo"], "gancho": i["gancho"],
                              "id": i.get("id")})
        return itens
    if a.tsv:
        with open(a.tsv, encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                g = (r.get("grupo") or "").strip().lower()
                if r.get("gancho") and g in ("bom", "ruim"):
                    itens.append({"canal": r.get("canal") or "?", "grupo": g, "gancho": r["gancho"].strip()})
        return itens
    rot = os.path.join(a.pasta, "rotulos.tsv")
    with open(rot, encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            achados = sorted(glob.glob(os.path.join(a.pasta, r["pasta"], r["id"] + "*.vtt")))
            if not achados:
                continue
            texto = abertura(load(achados[0]), a.segundos)
            if len(texto.split()) >= 3:
                itens.append({"canal": r["canal"], "grupo": r["grupo"], "gancho": texto, "id": r["id"]})
    return itens


def deduplicar(itens):
    """O mesmo vídeo publicado duas vezes (um foi bem, o outro não) não diz nada sobre o gancho."""
    vistos, fora = {}, set()
    for k, it in enumerate(itens):
        chave = (it["canal"], norm8(limpar(it["gancho"])))
        if chave in vistos and itens[vistos[chave]]["grupo"] != it["grupo"]:
            fora |= {k, vistos[chave]}
        vistos.setdefault(chave, k)
    return [it for k, it in enumerate(itens) if k not in fora], len(fora)


def medir(itens, minimo_grupo=4):
    itens, repetidos = deduplicar(itens)
    for it in itens:
        it["abertura"] = limpar(it["gancho"])
        it["gancho"] = primeira_afirmacao(it["gancho"])
        r = score(it["gancho"])
        it["nota"], it["criterios"] = r["nota"], r["criterios"]
    bons = [i["nota"] for i in itens if i["grupo"] == "bom"]
    maus = [i["nota"] for i in itens if i["grupo"] == "ruim"]
    canais = sorted({i["canal"] for i in itens})
    por_canal, poucos = {}, []
    for c in canais:
        b = [i["nota"] for i in itens if i["canal"] == c and i["grupo"] == "bom"]
        m_ = [i["nota"] for i in itens if i["canal"] == c and i["grupo"] == "ruim"]
        if min(len(b), len(m_)) < minimo_grupo:
            poucos.append(f"{c} ({len(b)} bons, {len(m_)} ruins)")
            continue
        por_canal[c] = round(auc(b, m_), 3)
    reais = [i["nota"] for i in itens]
    ruins = [score(t)["nota"] for t in RUINS]
    crit = {}
    for p in PROPS:
        vals = [auc([i["criterios"][p] for i in itens if i["canal"] == c and i["grupo"] == "bom"],
                    [i["criterios"][p] for i in itens if i["canal"] == c and i["grupo"] == "ruim"]) for c in por_canal]
        vals = [v for v in vals if v is not None]
        crit[p] = round(statistics.mean(vals), 3) if vals else None
    faixas = None
    if reais and bons:
        # OK: o corte que melhor separa gancho real de gancho ruim de propósito, que é o que o painel faz bem.
        # FORTE: a nota mediana dos vídeos mais vistos.
        def youden(c):
            return sum(r >= c for r in reais) / len(reais) - sum(x >= c for x in ruins) / len(ruins)
        ok = max(range(0, 101), key=lambda c: (youden(c), -c))
        faixas = {"ok": ok, "forte": max(ok + 5, round(statistics.median(bons)))}
    return {
        "data": date.today().isoformat(), "videos": len(itens), "canais": len(canais),
        "auc_real_contra_ruim": round(auc(reais, ruins), 3) if reais else None,
        "auc_bom_contra_ruim": round(auc(bons, maus), 3) if bons and maus else None,
        "auc_dentro_do_canal": round(statistics.mean(por_canal.values()), 3) if por_canal else None,
        "auc_por_canal": por_canal, "canais_com_poucos_videos": poucos, "repetidos_removidos": repetidos,
        "auc_por_criterio_dentro_do_canal": crit,
        "mediana_bons": statistics.median(bons) if bons else None,
        "mediana_ruins": statistics.median(maus) if maus else None,
        "mediana_ruins_de_proposito": statistics.median(ruins),
        "faixas_sugeridas": faixas,
    }


def leitura(x):
    if x is None:
        return "sem dados"
    return ("separa bem" if x >= 0.75 else "separa um pouco" if x >= 0.6 else
            "quase cara ou coroa" if x >= 0.45 else "ao contrário")


def render(m, out=sys.stdout):
    br = lambda v: "-" if v is None else f"{v:.2f}".replace(".", ",")      # noqa: E731
    print(f"\n  CALIBRAGEM DO GANCHO  ·  {m['videos']} vídeos  ·  {m['canais']} canais  ·  {m['data']}\n", file=out)
    print(f"  real x ruim de propósito   AUC {br(m['auc_real_contra_ruim'])}   {leitura(m['auc_real_contra_ruim'])}",
          file=out)
    print(f"  vídeo bom x vídeo ruim     AUC {br(m['auc_bom_contra_ruim'])}   {leitura(m['auc_bom_contra_ruim'])}",
          file=out)
    print(f"  dentro do mesmo canal      AUC {br(m['auc_dentro_do_canal'])}   {leitura(m['auc_dentro_do_canal'])}\n",
          file=out)
    for c, v in m["auc_por_canal"].items():
        print(f"    {c[:26]:<26} {br(v):>5}   {leitura(v)}", file=out)
    if m["canais_com_poucos_videos"]:
        print("    fora da conta por canal (menos de 4 por grupo): " + ", ".join(m["canais_com_poucos_videos"]), file=out)
    if m["repetidos_removidos"]:
        print(f"    {m['repetidos_removidos']} vídeo(s) com a mesma abertura em grupos opostos removidos", file=out)
    print(file=out)
    print("  por critério, dentro do canal", file=out)
    for k, v in m["auc_por_criterio_dentro_do_canal"].items():
        print(f"    {k:<12} {br(v):>5}   {leitura(v)}", file=out)
    n = lambda v: "-" if v is None else f"{v:g}".replace(".", ",")      # noqa: E731
    print(f"\n  nota mediana: vídeos bons {n(m['mediana_bons'])}, vídeos ruins {n(m['mediana_ruins'])}, "
          f"ruins de propósito {n(m['mediana_ruins_de_proposito'])}", file=out)
    if m["faixas_sugeridas"]:
        f = m["faixas_sugeridas"]
        print(f"  faixas sugeridas: OK a partir de {f['ok']} (o corte que mais separa real de ruim de propósito),\n"
              f"                   FORTE a partir de {f['forte']} (a mediana dos vídeos mais vistos)", file=out)
    if m["videos"] < 60:
        print("\n  Menos de 60 vídeos: trate como indício, não como medida. O original usou 74.", file=out)
    print(file=out)


def gravar(m, nicho):
    """Grava as faixas de um nicho na pasta do usuário (calibragem/<nicho>.json), que
    sobrevive à atualização do pacote. --nicho pacote grava no regras.json (quem mantém o pacote)."""
    f = m["faixas_sugeridas"]
    g = {"forte": f["forte"], "ok": f["ok"], "medido_em": m["data"], "videos": m["videos"],
         "canais": m["canais"], "auc_real_contra_ruim": m["auc_real_contra_ruim"],
         "auc_dentro_do_canal": m["auc_dentro_do_canal"]}
    if nicho == "pacote":
        with open(REGRAS, encoding="utf-8") as fh:
            r = json.load(fh)
        g["nota"] = r.get("gancho", {}).get("nota", "")
        r["gancho"] = g
        destino = REGRAS
        dados = r
    else:
        sys.path.insert(0, os.path.join(HERE, "..", "yt-canais"))
        import canais                                                    # noqa: E402
        destino = canais.arquivo_calibragem(nicho)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        dados = dict(g, nicho=nicho)
    with open(destino, "w", encoding="utf-8") as fh:
        json.dump(dados, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    return destino


def cmd_medir(a):
    if not a.tsv and not a.de_json and not os.path.exists(os.path.join(a.pasta or "", "rotulos.tsv")):
        print("passe --pasta (com rotulos.tsv, do coletar), --tsv ou --de-json", file=sys.stderr)
        sys.exit(2)
    itens = carregar_acervo(a)
    if len(itens) < 8:
        print(f"só {len(itens)} ganchos legíveis - colete mais canais antes de medir", file=sys.stderr)
        sys.exit(2)
    m = medir(itens)
    itens = [i for i in itens if "nota" in i]                 # os repetidos removidos ficam de fora
    if a.saida:
        with open(a.saida, "w", encoding="utf-8") as fh:
            json.dump(dict(m, itens=itens), fh, indent=2, ensure_ascii=False)
        print(f"gravado em {a.saida} (UTF-8, com a nota de cada gancho)", file=sys.stderr)
    if a.json:
        print(json.dumps(dict(m, itens=itens if a.detalhes else None), indent=2, ensure_ascii=False))
    else:
        render(m)
    if a.gravar:
        if not a.nicho:
            print("não gravei: diga o nicho com --nicho (ex.: --nicho culinaria). Veja: canais.py nichos", file=sys.stderr)
            sys.exit(2)
        if m["videos"] < 60:
            print("não gravei: com menos de 60 vídeos as faixas mudariam por ruído. Colete mais.", file=sys.stderr)
            sys.exit(1)
        if not m["faixas_sugeridas"]:
            print("não gravei: a medição não separou os grupos o bastante para sugerir faixas.", file=sys.stderr)
            sys.exit(1)
        destino = gravar(m, a.nicho)
        print(f"faixas gravadas em {destino}. O gancho.py --canal (ou --nicho {a.nicho}) passa a usar.",
              file=sys.stderr)


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")       # acento certo no PowerShell e no Prompt de Comando
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Calibra a nota do gancho num acervo brasileiro.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("coletar", help="baixa as legendas automáticas dos extremos de cada canal (usa yt-dlp)")
    s.add_argument("canais", nargs="+", help="URLs dos canais (https://www.youtube.com/@canal)")
    s.add_argument("--pasta", default="acervo")
    s.add_argument("--n", type=int, default=40, help="quantos vídeos recentes listar por canal (padrão 40)")
    s.add_argument("--extremos", type=int, default=8, help="quantos dos mais e dos menos vistos (padrão 8)")
    s.add_argument("--pular-recentes", type=int, default=3, help="ignora os N mais novos (padrão 3)")
    s.set_defaults(fn=cmd_coletar)
    s = sub.add_parser("medir", help="calcula a AUC e sugere as faixas (offline)")
    s.add_argument("--pasta", help="a pasta criada pelo coletar")
    s.add_argument("--tsv", help="acervo feito à mão: colunas canal, grupo (bom/ruim), gancho")
    s.add_argument("--de-json", help="mede de novo a partir de um --saida (ou --json --detalhes) anterior")
    s.add_argument("--saida", help="grava o resultado completo em JSON UTF-8 (use no lugar do > do PowerShell)")
    s.add_argument("--segundos", type=float, default=15)
    s.add_argument("--gravar", action="store_true", help="grava as faixas sugeridas para o --nicho")
    s.add_argument("--nicho", help="o nicho medido (chave de canais.py nichos); 'pacote' grava no regras.json")
    s.add_argument("--json", action="store_true")
    s.add_argument("--detalhes", action="store_true", help="com --json, inclui a nota de cada gancho")
    s.set_defaults(fn=cmd_medir)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
