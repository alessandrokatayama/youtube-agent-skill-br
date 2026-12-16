#!/usr/bin/env python3
"""nicho.py - estudo do nicho (concorrência e sub-nichos) e o melhor dia e hora de publicar.

Antes de escolher o nicho, ou para decidir se muda: quanta gente procura,
quanto os grandes dominam o topo e se canal pequeno aparece, no nicho e em
pelo menos seis sub-nichos. E, olhando os concorrentes, em que dias e horas
eles publicam e quais horários renderam mais para eles.

  python3 nicho.py estudo culinaria                  # o nicho e os 6 sub-nichos
  python3 nicho.py estudo --canal bia                # o nicho do canal bia
  python3 nicho.py estudo culinaria --sub "bolo no pote" --sub "torta salgada"
  python3 nicho.py estudo "aquarismo plantado"       # assunto fora da lista: sub-nichos tirados dos títulos
  python3 nicho.py horarios culinaria                # dias e horas dos concorrentes e a sugestão
  python3 nicho.py horarios --canal bia --json

Só lê páginas públicas pelo yt-dlp, sem login. Só canais em português entram
na conta. Os números são do momento da coleta e da busca do YouTube, que muda
de pessoa para pessoa: servem para comparar sub-nichos entre si, não como
verdade absoluta. A régua (o que é alta, média e baixa) fica em
yt-canais/regras.json, em "estudo_nicho".
"""
import argparse
import datetime
import json
import os
import re
import statistics
import subprocess
import sys
import unicodedata
import urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ("yt-canais", "yt-roteiro"):
    sys.path.insert(0, os.path.join(HERE, "..", _p))
import canais  # noqa: E402
from calibrar import idioma, ytdlp  # noqa: E402

BRT = datetime.timezone(datetime.timedelta(hours=-3), "BRT")   # Brasil sem horário de verão desde 2019
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
REGUA_PADRAO = {"demanda_alta": 100000, "demanda_media": 20000, "canal_pequeno": 10000,
                "inscritos_altos": 1000000, "inscritos_medios": 200000, "pequenos_muitos": 0.4,
                "pequenos_poucos": 0.1, "concentracao_alta": 0.5, "horario_idade_minima_dias": 7,
                "horario_minimo_por_dia": 4,
                # quando o YouTube não mostra os inscritos, o tamanho do canal sai da mediana de views
                "pequeno_views": 2000, "views_altas": 200000, "views_medias": 30000}
NIVEL = {"alta": 2, "média": 1, "baixa": 0}
VAZIAS = set("de da do das dos e o a os as em no na nos nas um uma para pra com como que por sem seu sua "
             "meu minha mais muito ao à é ou se eu você vc voce isso esse essa este esta foi vai já ja "
             "fiz faça faz fazer the and of to in on".split())


def regua():
    r = dict(REGUA_PADRAO)
    try:
        with open(os.path.join(HERE, "..", "yt-canais", "regras.json"), encoding="utf-8") as fh:
            r.update({k: v for k, v in json.load(fh).get("estudo_nicho", {}).items() if k in REGUA_PADRAO})
    except (OSError, ValueError):
        pass
    return r


def dobrar(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", dobrar(t)).strip("-")[:60] or "nicho"


# ------------------------------------------------------------------ coleta

# Títulos na versão em português. SÓ para conferir o idioma: com a página em português, o yt-dlp
# lê errado os números ("1,2 mi de visualizações" vira 1), então views e inscritos vêm sempre
# da leitura normal.
PT = ["--extractor-args", "youtube:lang=pt"]


def rodar_json(exe, args, em_portugues=False):
    args = (PT if em_portugues else []) + args
    r = subprocess.run(exe + args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(r.stdout)
    except ValueError:
        print(f"  o yt-dlp falhou em {args[-1]}: {r.stderr.strip()[-200:]}", file=sys.stderr)
        return None


def buscar(exe, termo, n=25):
    """Os primeiros resultados da busca, na ordem do YouTube (relevância)."""
    d = rodar_json(exe, ["--flat-playlist", "-J", "--no-warnings", f"ytsearch{n}:{termo}"])
    return [e for e in (d or {}).get("entries") or [] if isinstance(e, dict) and e.get("id")]


def url_canal(e):
    if e.get("channel_url"):
        return e["channel_url"].rstrip("/")
    if e.get("channel_id"):
        return f"https://www.youtube.com/channel/{e['channel_id']}"
    return None


def numero_br(t):
    """'1,2 mi' -> 1200000; '47,4 milhões' -> 47400000; '32,5 mil' -> 32500; '840' -> 840; '1.2M' -> 1200000."""
    m = re.search(r"([\d.,]+)\s*(milh(?:ão|ao|ões|oes)|bilh(?:ão|ao|ões|oes)|mil|mi|bi|k|m|b)?\b", t.lower())
    if not m:
        return None
    u = m.group(2) or ""
    u = "mi" if u.startswith("milh") else "bi" if u.startswith("bilh") else u
    n, mult = m.group(1), {"mil": 1e3, "k": 1e3, "mi": 1e6, "m": 1e6, "bi": 1e9, "b": 1e9}.get(u, 1)
    if mult == 1:
        n = n.replace(".", "").replace(",", "")
    elif "," in n:
        n = n.replace(".", "").replace(",", ".")
    try:
        return round(float(n) * mult)
    except ValueError:
        return None


def inscritos_da_pagina(url, abrir=None):
    """Os inscritos lidos da página pública do canal, quando o yt-dlp não traz o número
    (acontece em várias versões). Sem login; None se a página não disser."""
    abrir = abrir or (lambda u: urllib.request.urlopen(urllib.request.Request(
        u, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "pt-BR,pt;q=0.9"}), timeout=20)
        .read().decode("utf-8", "replace"))
    try:
        # a aba de vídeos: o único número de inscritos nela é o do próprio canal
        html = abrir(url.rstrip("/") + "/videos?hl=pt-BR&gl=BR")
    except Exception:
        return None
    # o rótulo do cabeçalho: "accessibilityLabel":"632 mil inscritos, 322 vídeos" (a descrição do
    # canal também pode falar em "inscritos", por isso o rótulo vem primeiro)
    unid = r"(?:milh(?:ões|ão)|bilh(?:ões|ão)|mil|mi|bi)?"
    m = (re.search(r'"accessibilityLabel"\s*:\s*"(\d[\d.,]*\s*' + unid + r')\s*(?:de\s*)?inscritos?\b', html, re.I)
         or re.search(r'"(?:content|simpleText)"\s*:\s*"(\d[\d.,]*\s*' + unid + r')\s*(?:de\s*)?inscritos?\b', html, re.I)
         or re.search(r'"(?:accessibilityLabel|content|simpleText)"\s*:\s*"(\d[\d.,]*\s*[KMB]?)\s*subscribers?\b',
                      html, re.I))
    return numero_br(m.group(1)) if m else None


def info_canal(exe, url, cache, abrir=None):
    """Nome, inscritos, mediana de views e idioma de um canal (uma chamada, guardada no cache)."""
    if url in cache:
        return cache[url]
    d = rodar_json(exe, ["--flat-playlist", "-J", "--no-warnings", "--playlist-end", "15", url + "/videos"]) or {}
    vids = [e for e in d.get("entries") or [] if isinstance(e, dict) and e.get("view_count") is not None]
    nome = re.sub(r"\s+-\s+(?:Videos|Vídeos)$", "", d.get("channel") or d.get("uploader") or d.get("title") or url)
    lingua = idioma([v.get("title") or "" for v in vids]) if vids else "?"
    traduzido = False
    if lingua not in ("pt", "?"):
        # canal brasileiro com título traduzido (comum em "air fryer"): confere na versão em português
        d2 = rodar_json(exe, ["--flat-playlist", "-J", "--no-warnings", "--playlist-end", "15", url + "/videos"],
                        em_portugues=True) or {}
        if idioma([e.get("title") or "" for e in d2.get("entries") or [] if isinstance(e, dict)]) == "pt":
            lingua, traduzido = "pt", True
    insc = d.get("channel_follower_count")
    if insc is None and lingua in ("pt", "?"):
        insc = inscritos_da_pagina(url, abrir)
    info = {"url": url, "nome": nome, "inscritos": insc,
            "mediana": round(statistics.median(v["view_count"] for v in vids)) if vids else None,
            "idioma": lingua, "titulos_traduzidos": traduzido}
    cache[url] = info
    return info


# ------------------------------------------------------------------ medida

def medir(exe, termos, cache, r=None, por_termo=20, max_canais=10):
    """Demanda e concorrência de um grupo de buscas (um nicho ou um sub-nicho)."""
    r = r or regua()
    vistos, res = set(), []
    for t in termos:
        for e in buscar(exe, t, por_termo + 5)[:por_termo]:
            if e["id"] not in vistos and e.get("view_count") is not None:
                vistos.add(e["id"])
                res.append(e)
    m = {"termos": list(termos), "resultados": len(res)}
    if not res:
        m.update(demanda_nivel="?", concorrencia="?", veredito="a busca não trouxe resultados")
        return m
    m["demanda"] = round(statistics.median(e["view_count"] for e in res))
    m["shorts"] = round(sum(1 for e in res if (e.get("duration") or 999) <= 180) / len(res), 2)
    ordem = []
    for e in res:
        u = url_canal(e)
        if u and u not in ordem:
            ordem.append(u)
    pt, fora = [], 0
    for u in ordem[:max_canais]:
        i = info_canal(exe, u, cache)
        if i["idioma"] in ("pt", "?"):
            pt.append(i)
        else:
            fora += 1
    m["canais_no_topo"] = len(ordem)
    m["canais_estrangeiros"] = fora
    m["canais"] = [{k: i[k] for k in ("nome", "url", "inscritos", "mediana")} for i in pt]
    insc = [i["inscritos"] for i in pt if i["inscritos"] is not None]
    if len(insc) >= max(1, len(pt) // 2):
        m["tamanho_por"] = "inscritos"
        m["inscritos_mediana"] = round(statistics.median(insc))
        pequenos = {i["url"] for i in pt if i["inscritos"] is not None and i["inscritos"] < r["canal_pequeno"]}
        base = insc
    else:
        # o YouTube não mostrou os inscritos: o tamanho de cada canal vem da mediana de views dele
        meds = [i["mediana"] for i in pt if i["mediana"] is not None]
        m["tamanho_por"] = "views"
        m["mediana_views_canais"] = round(statistics.median(meds)) if meds else None
        m["inscritos_mediana"] = None
        pequenos = {i["url"] for i in pt if i["mediana"] is not None and i["mediana"] < r["pequeno_views"]}
        base = meds
    m["pequenos_no_topo"] = round(len(pequenos) / len(base), 2) if base else None
    por = Counter(url_canal(e) for e in res if url_canal(e))
    m["concentracao"] = round(sum(n for _, n in por.most_common(3)) / len(res), 2)
    destaque = max((e for e in res if url_canal(e) in pequenos), key=lambda e: e["view_count"], default=None)
    if destaque:
        m["destaque_pequeno"] = {"titulo": destaque.get("title") or "", "views": destaque["view_count"],
                                 "canal": destaque.get("channel") or ""}
    classificar(m, r)
    return m


def classificar(m, r):
    d = m.get("demanda") or 0
    m["demanda_nivel"] = "alta" if d >= r["demanda_alta"] else "média" if d >= r["demanda_media"] else "baixa"
    tamanho = m.get("inscritos_mediana") if m.get("tamanho_por") != "views" else m.get("mediana_views_canais")
    alto, medio = ((r["inscritos_altos"], r["inscritos_medios"]) if m.get("tamanho_por") != "views"
                   else (r["views_altas"], r["views_medias"]))
    if tamanho is None:
        m["concorrencia"] = "?"
        fora = m.get("canais_estrangeiros") or 0
        m["veredito"] = ("sem canais em português suficientes no topo para medir"
                         + (f" ({fora} de {m.get('canais_no_topo', 0)} canais do topo com títulos em outro idioma)"
                            if fora else " (o YouTube não devolveu os dados dos canais; rode de novo mais tarde)"))
        m["oportunidade"] = -9
        return m
    pts = 0
    if tamanho >= alto:
        pts += 2
    elif tamanho >= medio:
        pts += 1
    if m["pequenos_no_topo"] < r["pequenos_poucos"]:
        pts += 1
    elif m["pequenos_no_topo"] >= r["pequenos_muitos"]:
        pts -= 1
    if m["concentracao"] >= r["concentracao_alta"]:
        pts += 1
    m["pontos_concorrencia"] = pts
    m["concorrencia"] = "alta" if pts >= 3 else "média" if pts >= 1 else "baixa"
    dn, cn = NIVEL[m["demanda_nivel"]], NIVEL[m["concorrencia"]]
    m["oportunidade"] = round(dn - cn + (m["pequenos_no_topo"] or 0), 2)
    if m["demanda_nivel"] == "baixa":
        v = "pouca procura: serve como recorte, não como canal inteiro"
    elif m["concorrencia"] == "alta":
        v = "difícil para canal novo: os canais grandes ocupam o topo"
    elif m["concorrencia"] == "baixa":
        v = "boa entrada: tem procura e canal pequeno aparece no topo"
    elif m["demanda_nivel"] == "alta":
        v = "dá para entrar, com um ângulo próprio"
    else:
        v = "possível, sem folga: diferencie no formato ou no público"
    m["veredito"] = v
    return m


def sugerir_subnichos(titulos, termo, n=6):
    """Para assunto fora da lista: os pares de palavras que mais se repetem nos títulos do topo."""
    base = set(re.findall(r"[a-z0-9]+", dobrar(termo)))
    pares = Counter()
    for t in titulos:
        ws = [w for w in re.findall(r"[a-z0-9]+", dobrar(t)) if len(w) > 2 and w not in VAZIAS and w not in base]
        pares.update({f"{a} {b}" for a, b in zip(ws, ws[1:])})
    return [{"nome": p, "busca": [f"{termo} {p}"], "descoberto": True}
            for p, c in pares.most_common(n * 2) if c >= 2][:n]


# ------------------------------------------------------------------ alvo

def alvo(args):
    """(nome, chave do nicho, termos principais, sub-nichos) a partir do nicho, do texto ou do canal."""
    todos = canais.nichos()
    texto = getattr(args, "nicho", None)
    if getattr(args, "canal", None) or not texto:
        nome_canal = canais.resolver(args.canal) if getattr(args, "canal", None) else canais.ativo()
        if not nome_canal:
            sys.exit("Diga o nicho (ex.: nicho.py estudo culinaria) ou o canal (--canal NOME).")
        args.canal = nome_canal
        chave, dados = canais.nicho_do_canal(nome_canal)
        meta = canais.ler_meta(nome_canal)
        if chave == "outro" and meta.get("assunto"):
            return meta["assunto"], None, [meta["assunto"]], []
        return dados.get("nome", chave), chave, list(dados.get("busca") or [chave]), list(dados.get("subnichos") or [])
    chave = texto if texto in todos else canais.achar_nicho(texto)
    if chave and chave != "outro" and (texto in todos or dobrar(texto) == dobrar(todos[chave]["nome"])):
        d = todos[chave]
        return d["nome"], chave, list(d.get("busca") or [chave]), list(d.get("subnichos") or [])
    # texto livre: o próprio texto é a busca; os sub-nichos vêm da lista do nicho parecido ou dos títulos
    subs = list(todos.get(chave, {}).get("subnichos") or []) if chave else []
    return texto, chave, [texto], subs


def pasta_estudos():
    p = os.path.join(canais.base_dir(), "estudos")
    os.makedirs(p, exist_ok=True)
    return p


# ------------------------------------------------------------------ estudo

def estudo(exe, nome, chave, termos, subs, extras=(), r=None, cache=None, avisar=True):
    r = r or regua()
    cache = {} if cache is None else cache
    if avisar:
        print(f"Estudando \"{nome}\" e {len(subs) + len(extras)} sub-nicho(s). Leva alguns minutos...", file=sys.stderr)
    principal = medir(exe, termos, cache, r)
    principal["nome"] = nome
    grupos = list(subs) + [{"nome": e, "busca": [e], "seu": True} for e in extras]
    if len(grupos) < 5:
        tit = [e.get("title") or "" for t in termos for e in buscar(exe, t, 40)]
        ja = {dobrar(g["nome"]) for g in grupos}
        grupos += [g for g in sugerir_subnichos(tit, termos[0]) if dobrar(g["nome"]) not in ja][:6 - len(grupos)]
    linhas = []
    for g in grupos:
        if avisar:
            print(f"  sub-nicho: {g['nome']}", file=sys.stderr)
        m = medir(exe, g["busca"], cache, r)
        m["nome"] = g["nome"]
        m["descoberto"] = bool(g.get("descoberto"))
        m["seu"] = bool(g.get("seu"))
        linhas.append(m)
    linhas.sort(key=lambda m: -m.get("oportunidade", -9))
    return {"nicho": nome, "chave": chave, "data": canais.hoje().isoformat(), "principal": principal,
            "subnichos": linhas, "regua": r, "canais_lidos": len(cache)}


def mil(n):
    if n is None:
        return "-"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} mi".replace(".", ",")
    if n >= 1000:
        return f"{n / 1000:.0f} mil"
    return str(n)


def pct(x):
    return "-" if x is None else f"{round(x * 100)}%"


def tamanho_txt(m):
    if m.get("tamanho_por") == "views":
        v = m.get("mediana_views_canais")
        return "-" if v is None else f"~{mil(v)} views/vídeo"
    if m.get("inscritos_mediana") is not None:
        return f"{mil(m['inscritos_mediana'])} inscritos"
    return mil(m.get("inscritos_mediana"))


def linha_tabela(m):
    return (f"| {m['nome']}{' (seu)' if m.get('seu') else ''}{' *' if m.get('descoberto') else ''} "
            f"| {m.get('demanda_nivel', '?')} ({mil(m.get('demanda'))}) | {m.get('concorrencia', '?')} "
            f"| {tamanho_txt(m)} | {pct(m.get('pequenos_no_topo'))} | {pct(m.get('concentracao'))} "
            f"| {m.get('veredito', '')} |")


def para_markdown(e):
    p = e["principal"]
    out = [f"# Estudo do nicho: {e['nicho']} ({e['data']})", "",
           f"**O nicho:** demanda {p.get('demanda_nivel')} e concorrência {p.get('concorrencia')}. {p.get('veredito', '')}.",
           "", "| Sub-nicho | Demanda (views medianas no topo) | Concorrência | Tamanho dos canais do topo "
           "| Canais pequenos no topo | Topo nas mãos de 3 canais | Leitura |",
           "|---|---|---|---|---|---|---|", linha_tabela(dict(p, nome=f"**{e['nicho']} (geral)**"))]
    out += [linha_tabela(m) for m in e["subnichos"]]
    melhores = [m for m in e["subnichos"] if m.get("concorrencia") in ("baixa", "média")
                and m.get("demanda_nivel") in ("alta", "média")]
    out += ["", "**Como ler:** demanda é quanto os primeiros vídeos da busca costumam ter de views. Concorrência "
            "sobe quando os canais do topo são grandes, quando quase nenhum canal pequeno (menos de "
            f"{mil(e['regua']['canal_pequeno'])} inscritos) aparece e quando poucos canais ocupam o topo."]
    if any(m.get("descoberto") for m in e["subnichos"]):
        out.append("\\* sub-nicho tirado dos títulos mais vistos (o assunto não está na lista do pacote).")
    if melhores:
        out += ["", "**Melhores entradas agora:** " + "; ".join(m["nome"] for m in melhores[:3]) + "."]
    d = p.get("destaque_pequeno")
    if d:
        out += ["", f"**Prova de que canal pequeno cresce aqui:** \"{d['titulo']}\" ({d['canal']}), {mil(d['views'])} views."]
    out += ["", "Os números vêm da busca pública do YouTube no dia da coleta. Servem para comparar os sub-nichos "
            "entre si; a régua de alta, média e baixa é inicial e fica em yt-canais/regras.json."]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ horários

def videos_com_hora(exe, url, n=12):
    """Os últimos vídeos longos do canal com a hora exata de publicação (uma chamada por canal)."""
    d = rodar_json(exe, ["-J", "--no-warnings", "--ignore-errors", "--skip-download",
                         "--playlist-end", str(n), url + "/videos"]) or {}
    out = []
    for e in d.get("entries") or []:
        if not isinstance(e, dict) or e.get("view_count") is None:
            continue
        ts = e.get("release_timestamp") or e.get("timestamp")
        if not ts or e.get("was_live") or e.get("live_status") in ("is_live", "was_live", "is_upcoming"):
            continue
        out.append({"id": e.get("id"), "titulo": e.get("title") or "", "views": e["view_count"],
                    "quando": datetime.datetime.fromtimestamp(ts, BRT)})
    return out


def horarios(exe, concorrentes, hoje=None, r=None, por_canal=12):
    r = r or regua()
    hoje = hoje or canais.hoje()
    todos_v, por_conc = [], []
    for c in concorrentes:
        vids = [v for v in videos_com_hora(exe, c["url"], por_canal)
                if (hoje - v["quando"].date()).days >= r["horario_idade_minima_dias"]]
        if len(vids) < 3:
            continue
        med = statistics.median(v["views"] for v in vids) or 1
        for v in vids:
            v["multiplo"] = round(v["views"] / med, 2)
            v["canal"] = c["nome"]
        dia = Counter(v["quando"].weekday() for v in vids).most_common(1)[0][0]
        hora = Counter(v["quando"].hour for v in vids).most_common(1)[0][0]
        por_conc.append({"canal": c["nome"], "videos": len(vids), "dia_comum": DIAS[dia], "hora_comum": f"{hora:02d}h"})
        todos_v += vids
    if not todos_v:
        return {"videos": 0, "concorrentes": por_conc, "sugestao": None}
    dias = []
    for i, nome in enumerate(DIAS):
        vs = [v for v in todos_v if v["quando"].weekday() == i]
        dias.append({"dia": nome, "videos": len(vs),
                     "multiplo_mediano": round(statistics.median(v["multiplo"] for v in vs), 2) if vs else None})
    horas = []
    for h in range(24):
        vs = [v for v in todos_v if v["quando"].hour == h]
        if vs:
            horas.append({"hora": f"{h:02d}h", "videos": len(vs),
                          "multiplo_mediano": round(statistics.median(v["multiplo"] for v in vs), 2)})
    minimo = r["horario_minimo_por_dia"]
    validos = [d for d in dias if d["videos"] >= minimo]
    if validos:
        melhor_dia = max(validos, key=lambda d: (d["multiplo_mediano"], d["videos"]))
        base_dia = (f"rendeu {br(melhor_dia['multiplo_mediano'])} vez(es) o normal "
                    f"em {melhor_dia['videos']} vídeos dos concorrentes")
    else:
        melhor_dia = max(dias, key=lambda d: d["videos"])
        base_dia = "é quando eles mais publicam (poucos vídeos para comparar o resultado)"
    hv = [h for h in horas if h["videos"] >= minimo]
    if hv:
        melhor_hora = max(hv, key=lambda h: (h["multiplo_mediano"], h["videos"]))
        base_hora = (f"rendeu {br(melhor_hora['multiplo_mediano'])} vez(es) o normal "
                     f"em {melhor_hora['videos']} vídeos dos concorrentes")
    else:
        melhor_hora = max(horas, key=lambda h: h["videos"])
        base_hora = "é a hora mais comum"
    folga = [d for d in validos if d["multiplo_mediano"] >= 1 and d["dia"] != melhor_dia["dia"]]
    menos = min(folga, key=lambda d: d["videos"]) if folga else None
    return {"videos": len(todos_v), "concorrentes": por_conc, "dias": dias, "horas": horas,
            "sugestao": {"dia": melhor_dia["dia"], "por_que_dia": base_dia, "hora": melhor_hora["hora"],
                         "por_que_hora": base_hora, "dia_com_menos_disputa": menos["dia"] if menos else None},
            "fuso": "horário de Brasília"}


def br(x):
    return "-" if x is None else str(x).replace(".", ",")


def horarios_markdown(nome, h):
    if not h.get("sugestao"):
        return f"# Melhor dia e hora: {nome}\n\nNão deu para ler a hora dos vídeos dos concorrentes.\n"
    s = h["sugestao"]
    out = [f"# Melhor dia e hora para publicar: {nome}", "",
           f"**Sugestão:** {s['dia']}, perto das {s['hora']} (horário de Brasília). O dia {s['por_que_dia']}; "
           f"a hora {s['por_que_hora']}.", ""]
    if s.get("dia_com_menos_disputa"):
        out += [f"**Alternativa com menos disputa:** {s['dia_com_menos_disputa']}: os concorrentes publicam "
                "pouco nesse dia e, quando publicam, o vídeo vai bem.", ""]
    out += ["| Dia | Vídeos dos concorrentes | Resultado (1,0 = normal do canal) |", "|---|---|---|"]
    minimo = REGUA_PADRAO["horario_minimo_por_dia"]
    out += [f"| {d['dia']} | {d['videos']} | " + (br(d["multiplo_mediano"]) if d["videos"] >= minimo
                                                    else f"{br(d['multiplo_mediano'])} (poucos vídeos, não conta)") + " |"
            for d in h["dias"]]
    top = sorted(h["horas"], key=lambda x: -x["videos"])[:6]
    out += ["", "**Horas em que mais publicam:** " + ", ".join(
        f"{x['hora']} ({x['videos']} vídeos, {str(x['multiplo_mediano']).replace('.', ',')})" for x in sorted(top, key=lambda x: x["hora"]))]
    out += ["", "| Concorrente | Vídeos lidos | Dia mais comum | Hora mais comum |", "|---|---|---|---|"]
    out += [f"| {c['canal']} | {c['videos']} | {c['dia_comum']} | {c['hora_comum']} |" for c in h["concorrentes"]]
    out += ["", f"Base: {h['videos']} vídeos longos de {len(h['concorrentes'])} concorrentes, sem os da última semana "
            "(ainda crescendo). O horário pesa menos que o título, a thumbnail e a constância: escolha um dia e "
            "mantenha. Quando o seu canal tiver público, o YouTube Studio mostra a hora do SEU público em "
            "Análises > Público > \"Quando seus espectadores estão no YouTube\"; ela vale mais que esta sugestão."]
    return "\n".join(out) + "\n"


def concorrentes_de(exe, termos, cache, n=8, estudo_salvo=None):
    """Os canais em português que aparecem no topo do nicho (do estudo salvo, ou de uma busca nova)."""
    lista = []
    if estudo_salvo:
        for m in [estudo_salvo["principal"]] + estudo_salvo.get("subnichos", []):
            lista += m.get("canais") or []
    else:
        lista = medir(exe, termos, cache).get("canais") or []
    vistos, out = set(), []
    for c in lista:
        if c["url"] not in vistos:
            vistos.add(c["url"])
            out.append(c)
    return out[:n]


# ------------------------------------------------------------------ comando

def ler_salvo(chave_arq, dias=30):
    caminho = os.path.join(pasta_estudos(), chave_arq + ".json")
    try:
        with open(caminho, encoding="utf-8") as fh:
            e = json.load(fh)
        if (canais.hoje() - datetime.date.fromisoformat(e["data"])).days <= dias:
            return e
    except (OSError, ValueError, KeyError):
        pass
    return None


def gravar(chave_arq, dados, md, canal=None, md_nome="estudo-nicho.md"):
    with open(os.path.join(pasta_estudos(), chave_arq + ".json"), "w", encoding="utf-8") as fh:
        json.dump(dados, fh, ensure_ascii=False, indent=1, default=str)
    if canal:
        with open(os.path.join(canais.pasta(canal), md_nome), "w", encoding="utf-8") as fh:
            fh.write(md)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Estudo do nicho e melhor dia e hora de publicar.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome, ajuda in (("estudo", "concorrência e sub-nichos"), ("horarios", "dias e horas dos concorrentes")):
        s = sub.add_parser(nome, help=ajuda)
        s.add_argument("nicho", nargs="?", help="chave do nicho (culinaria) ou o assunto em texto")
        s.add_argument("--canal", help="usa o nicho deste canal e grava o resultado na pasta dele")
        s.add_argument("--json", action="store_true")
    sub.choices["estudo"].add_argument("--sub", action="append", default=[], help="um sub-nicho seu para medir junto")
    sub.choices["horarios"].add_argument("--concorrentes", type=int, default=8)
    sub.choices["horarios"].add_argument("--videos", type=int, default=12, help="vídeos lidos por concorrente")
    a = ap.parse_args(argv)
    canais.avisar_revisao()
    nome, chave, termos, subs = alvo(a)
    arq = slug(chave if chave and nome == canais.nichos().get(chave, {}).get("nome") else nome)
    exe = ytdlp()
    if a.cmd == "estudo":
        e = estudo(exe, nome, chave, termos, subs, a.sub)
        md = para_markdown(e)
        gravar(arq, e, md, a.canal)
        print(json.dumps(e, ensure_ascii=False, indent=1, default=str) if a.json else md)
        return 0
    salvo = ler_salvo(arq)
    conc = concorrentes_de(exe, termos, {}, a.concorrentes, salvo)
    if not conc:
        print("Não achei concorrentes em português no topo da busca.", file=sys.stderr)
        return 1
    print(f"Lendo a hora dos últimos vídeos de {len(conc)} concorrentes...", file=sys.stderr)
    h = horarios(exe, conc, por_canal=a.videos)
    md = horarios_markdown(nome, h)
    gravar(arq + "-horarios", h, md, a.canal, "horarios.md")
    print(json.dumps(h, ensure_ascii=False, indent=1, default=str) if a.json else md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
