#!/usr/bin/env python3
"""
resultado.py - descobre o que funciona no PRÓPRIO canal: lê a exportação de
conteúdo do YouTube Studio (ou os dados públicos de qualquer canal, pelo
yt-dlp), cruza com o historico.md do canal e ranqueia as fórmulas de título e
de gancho pelo desempenho real.

O /yt-viral responde "o que funciona no meu nicho". Este responde "o que
funciona comigo", que é a pergunta que decide o próximo vídeo.

Como exportar do Studio
  Studio -> Análises -> Modo avançado (canto superior direito) -> Conteúdo,
  período "Todo o período" ou "Último ano" -> ícone de download -> "Valores
  separados por vírgula (.csv)". Vem um .zip: use o arquivo "Dados da tabela.csv"
  ("Table data.csv" com o Studio em inglês). O script também aceita o .zip inteiro.

Canal que não é seu (ou sem acesso ao Studio)
  python3 resultado.py --coletar "@canal"            # baixa a lista pública pelo yt-dlp e analisa
  Grava canal-publico.json (ou --saida) e dá para analisar de novo sem baixar.
  Sem Studio não há CTR nem retenção: a análise usa visualizações, curtidas,
  comentários e datas.

O que ele mede, por vídeo
  MÚLTIPLO   views divididas pela mediana do canal, com Shorts e longos separados
  CTR        taxa de cliques das impressões (se a coluna existir na exportação)
  RETENÇÃO   porcentagem média assistida (se a coluna existir)
  CURTIDAS   curtidas por mil visualizações (se houver)

E no canal
  ALCANCE OU CONTEÚDO  se os vídeos fracos têm MAIS curtidas por visualização que os
                       fortes, quem chega gosta: faltou gente chegar (título, thumbnail,
                       assunto). Se têm menos, o problema está no próprio vídeo.
  TENDÊNCIA            o múltiplo dos primeiros vídeos contra o dos mais recentes
                       (vídeos com menos de 14 dias ficam fora, ainda estão subindo).
  CONSTÂNCIA           o intervalo típico entre envios, os buracos e há quanto tempo
                       saiu o último.

E por fórmula
  A fórmula de TÍTULO vem das fórmulas do yt-roteiro/ganchos.json, aplicadas ao
  título. A fórmula de GANCHO vem do historico.md (o /yt-roteiro anota ao publicar).
  Uma fórmula só ganha veredito com 3 vídeos ou mais; abaixo disso, é anedota.

Uso
  python3 resultado.py "Dados da tabela.csv"
  python3 resultado.py exportacao.zip --canal lia          # usa e grava na pasta do canal
  python3 resultado.py "Dados da tabela.csv" --historico historico.md --json
  python3 resultado.py canal-publico.json          # JSON do yt-dlp (-J, sem --flat-playlist)
"""

import argparse
import csv
import datetime
import io
import json
import math
import os
import re
import statistics
import sys
import unicodedata
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "yt-roteiro"))
from gancho import classify  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "yt-titulo"))
from titulo import serie  # noqa: E402

FORMULAS = {}
try:
    with open(os.path.join(HERE, "..", "yt-roteiro", "ganchos.json"), encoding="utf-8") as _fh:
        FORMULAS = {h["id"]: h["name"] for h in json.load(_fh)["hooks"]}
except (OSError, ValueError, KeyError):
    pass


def _regras(secao):
    try:
        with open(os.path.join(HERE, "..", "yt-canais", "regras.json"), encoding="utf-8") as fh:
            return json.load(fh).get(secao, {})
    except (OSError, ValueError):
        return {}


SHORT_MAX = _regras("shorts").get("duracao_maxima_segundos", 180)
MIN_GRUPO = 3
MIN_FORMATO = 6


def fold(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn").strip()


# ---------- leitura da exportação do Studio ----------

def coluna(nome):
    """Nome de coluna do Studio (português ou inglês) -> chave interna."""
    n = fold(nome)
    if n in ("conteudo", "content", "id do video", "video id"):
        return "id"
    if "titulo" in n or n == "video title" or n == "title":
        return "titulo"
    if "publicacao" in n or "publish" in n:
        return "publicado"
    if "taxa de cliques" in n or "click-through" in n or n.startswith("ctr"):
        return "ctr"
    if n in ("impressoes", "impressions"):
        return "impressoes"
    if "porcentagem media" in n or "average percentage" in n or "percentual medio" in n:
        return "pct"
    if "duracao media" in n or "average view duration" in n:
        return "duracao_media"
    if n in ("duracao", "duration", "duracao (s)"):
        return "duracao"
    if n in ("visualizacoes", "views"):
        return "views"
    if "tempo de exibicao" in n or "watch time" in n:
        return "horas"
    if n in ("inscritos", "subscribers", "inscricoes"):
        return "inscritos"
    if "gostei" in n or n in ("curtidas", "likes", "like_count"):
        return "curtidas"
    if n in ("comentarios", "comentarios adicionados", "comments", "comments added", "comment_count"):
        return "comentarios"
    if n in ("data", "date", "upload_date"):
        return "publicado"
    return None


MESES = {"jan": 1, "fev": 2, "feb": 2, "mar": 3, "abr": 4, "apr": 4, "mai": 5, "may": 5, "jun": 6, "jul": 7,
         "ago": 8, "aug": 8, "set": 9, "sep": 9, "out": 10, "oct": 10, "nov": 11, "dez": 12, "dec": 12}


def data(v):
    """'2026-11-14', '20261114', '14/11/2026', '14 de nov. de 2026', 'Nov 14, 2026' -> date."""
    s = fold(str(v or ""))
    m = re.search(r"(\d{4})-?(\d{2})-?(\d{2})", s)
    try:
        if m:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
        if m:
            return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        m = re.search(r"(\d{1,2}) (?:de )?([a-z]{3})[a-z.]* (?:de )?(\d{4})", s)
        if m and m.group(2) in MESES:
            return datetime.date(int(m.group(3)), MESES[m.group(2)], int(m.group(1)))
        m = re.search(r"([a-z]{3})[a-z.]* (\d{1,2}),? (\d{4})", s)
        if m and m.group(1) in MESES:
            return datetime.date(int(m.group(3)), MESES[m.group(1)], int(m.group(2)))
    except ValueError:
        return None
    return None


def numero(v):
    """'1.234' / '1,234' / '4,5' / '4.5' / '0:03:45' / '12%' -> float."""
    s = str(v or "").strip().replace("%", "").replace(" ", "").replace(" ", "")
    if not s or s in ("-", "—"):
        return None
    if ":" in s:
        try:
            p = [float(x) for x in s.split(":")]
        except ValueError:
            return None
        return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        a, b = s.split(",", 1)
        s = a + b if (len(b) == 3 and a.isdigit() and len(a) <= 3 and "," not in b) else a + "." + b
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
        s = s.replace(".", "")                                # 12.345 = doze mil
    try:
        return float(s)
    except ValueError:
        return None


def ler_texto(caminho):
    if caminho.lower().endswith(".zip"):
        with zipfile.ZipFile(caminho) as z:
            nomes = [n for n in z.namelist() if n.lower().endswith(".csv")]
            preferidos = [n for n in nomes if re.search(r"(?i)tabela|table", n)] or nomes
            if not preferidos:
                raise ValueError("o .zip não tem nenhum .csv")
            dados = z.read(preferidos[0])
    else:
        with open(caminho, "rb") as fh:
            dados = fh.read()
    if dados[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dados.decode("utf-16")
    return dados.decode("utf-8-sig", errors="replace")


def ler_ytdlp(texto):
    """JSON do yt-dlp (-J de um canal, de uma aba ou de vários). Com --flat-playlist vêm só título,
    views e duração; sem ele vêm também data, curtidas e comentários."""
    d = json.loads(texto)
    pilha, videos = (d if isinstance(d, list) else [d]), []
    while pilha:
        e = pilha.pop(0)
        if not isinstance(e, dict):
            continue
        if e.get("entries"):
            pilha.extend(e["entries"])
            continue
        if not e.get("title") or e.get("view_count") is None:
            continue
        pub = e.get("upload_date") or (datetime.datetime.utcfromtimestamp(e["timestamp"]).strftime("%Y%m%d")
                                       if e.get("timestamp") else "")
        videos.append({"id": e.get("id", ""), "titulo": e["title"], "publicado": pub,
                       "views": float(e.get("view_count") or 0), "duracao": e.get("duration"),
                       "ctr": None, "pct": None, "impressoes": None, "duracao_media": None, "horas": None,
                       "inscritos": None, "curtidas": e.get("like_count"), "comentarios": e.get("comment_count")})
    vistos, unicos = set(), []
    for v in videos:
        if v["id"] and v["id"] in vistos:
            continue
        vistos.add(v["id"])
        unicos.append(v)
    return unicos


def ler_exportacao(caminho):
    texto = ler_texto(caminho)
    if texto.lstrip()[:1] in ("{", "["):
        try:
            return ler_ytdlp(texto)
        except ValueError:
            raise ValueError("o arquivo parece JSON mas não é o do yt-dlp (-J)")
    primeira = texto.splitlines()[0] if texto else ""
    delim = "\t" if primeira.count("\t") > primeira.count(",") else (";" if primeira.count(";") > primeira.count(",") else ",")
    leitor = csv.reader(io.StringIO(texto), delimiter=delim)
    cab = next(leitor, [])
    mapa = {i: coluna(c) for i, c in enumerate(cab)}
    if "views" not in mapa.values() or "titulo" not in mapa.values():
        raise ValueError("não achei as colunas de título e visualizações - é o 'Dados da tabela.csv' do modo avançado?")
    videos = []
    for linha in leitor:
        r = {}
        for i, cel in enumerate(linha):
            k = mapa.get(i)
            if k:
                r[k] = cel.strip()
        if not r.get("titulo") or fold(r.get("id", "")) == "total" or fold(r.get("titulo", "")) == "total":
            continue
        v = {"id": r.get("id", ""), "titulo": r["titulo"], "publicado": r.get("publicado", ""),
             "views": numero(r.get("views")) or 0}
        for k in ("duracao", "ctr", "pct", "impressoes", "duracao_media", "horas", "inscritos", "curtidas",
                  "comentarios"):
            v[k] = numero(r.get(k))
        videos.append(v)
    return videos


# ---------- historico.md ----------

LINHA = re.compile(r"^\s*-\s*(\d{4}-\d{2}-\d{2})\s*\|(.*)$")


def ler_historico(caminho):
    """Linhas no formato:  - 2026-12-01 | gancho: o-erro | título: ... | thumb: ... | id: abc123
    Devolve {título dobrado: {...}} e {id: {...}}."""
    por_titulo, por_id = {}, {}
    if not caminho or not os.path.exists(caminho):
        return por_titulo, por_id
    with open(caminho, encoding="utf-8", errors="replace") as fh:
        for linha in fh:
            m = LINHA.match(linha)
            if not m:
                continue
            reg = {"data": m.group(1)}
            for parte in m.group(2).split("|"):
                if ":" in parte:
                    k, v = parte.split(":", 1)
                    reg[fold(k)] = v.strip().strip('"')
            g = reg.get("gancho", "")
            if g and g not in FORMULAS:                       # aceita o nome ("O Erro") além do id
                for fid, nome in FORMULAS.items():
                    if fold(nome) == fold(g):
                        reg["gancho"] = fid
            if reg.get("titulo"):
                por_titulo[fold(reg["titulo"])] = {**por_titulo.get(fold(reg["titulo"]), {}), **reg}
            if reg.get("id"):
                por_id[reg["id"]] = {**por_id.get(reg["id"], {}), **reg}
    return por_titulo, por_id


# ---------- análise ----------

def mediana(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


TRACOS = {
    "número": r"\d",
    "tempo curto": r"\b(?:em|numa|nas?|nos?)\s+(?:uma\s+|um\s+|poucas?\s+|poucos\s+|\d+\s+)?(?:única\s+|só\s+)?"
                   r"(?:manhã|noite|tarde|madrugada|horas?|minutos?|segundos?)\b|\b\d+\s+(?:segundos|minutos|horas)\b",
    "superlativo": r"\bmais \w+(?: \w+)? que\b|\b(?:o|a|os|as) mais\b|\bmaior(?:es)?\b|\bpior(?:es)?\b|\bjá (?:registr|vist|feit)",
    "revelação": r"\b(?:a verdade|o segredo|ninguém|o que não|escondid[oa]s?|nunca (?:contad|revelad|mostrad))",
    "pergunta": r"\?",
    "você": r"\b(?:você|vocês|seu|sua|seus|suas|vc)\b",
}


def tracos(videos, formatos):
    """Mediana do múltiplo com e sem cada traço do título. Só compara com 3 vídeos ou mais de cada lado.

    É correlação dentro do canal, não causa: assunto e época pesam junto."""
    out = []
    for fmt in formatos:
        base = [v for v in videos if v["formato"] == fmt and v.get("multiplo") is not None]
        marcas = dict(TRACOS, **{"prefixo de série": None})
        for nome, rx in marcas.items():
            tem = (lambda v: bool(v.get("serie"))) if rx is None else (lambda v, rx=rx: bool(re.search(rx, v["titulo"], re.I)))
            com = [v for v in base if tem(v)]
            sem = [v for v in base if not tem(v)]
            if len(com) < MIN_GRUPO or len(sem) < MIN_GRUPO:
                continue
            mc, ms = statistics.median(v["multiplo"] for v in com), statistics.median(v["multiplo"] for v in sem)
            razao = round(mc / ms, 2) if ms else None
            leitura = ("COM é melhor" if razao and razao >= 1.5 else "SEM é melhor" if razao and razao <= 0.67
                       else "sem diferença clara")
            out.append({"formato": fmt, "traco": nome, "com": len(com), "sem": len(sem), "mult_com": round(mc, 2),
                        "mult_sem": round(ms, 2), "razao": razao, "leitura": leitura})
    out.sort(key=lambda t: (t["formato"], -(abs(math.log(t["razao"])) if t["razao"] else 0)))
    return out


def alcance(videos, formatos):
    """Curtidas por mil views nos vídeos fortes (metade de cima do múltiplo) contra os fracos.

    Vídeo fraco com MAIS curtidas por view: quem chegou gostou, faltou gente chegar (embalagem,
    assunto, distribuição). Vídeo fraco com MENOS: o vídeo não segurou quem chegou."""
    out = {}
    for fmt in formatos:
        vs = sorted((v for v in videos if v["formato"] == fmt and v.get("multiplo") is not None
                     and v.get("curtidas_mil") is not None), key=lambda v: -v["multiplo"])
        if len(vs) < MIN_FORMATO:
            continue
        meio = len(vs) // 2
        fortes, fracos = mediana(v["curtidas_mil"] for v in vs[:meio]), mediana(v["curtidas_mil"] for v in vs[-meio:])
        if not fortes:
            continue
        razao = round(fracos / fortes, 2)
        leitura = ("ALCANCE" if razao >= 1.3 else "CONTEÚDO" if razao <= 0.77 else "SEM DIFERENÇA")
        out[fmt] = {"fortes": fortes, "fracos": fracos, "razao": razao, "leitura": leitura, "videos": len(vs)}
    return out


IDADE_MIN = 14


def tendencia(videos, formatos, hoje):
    """Múltiplo mediano do primeiro terço (por data) contra o último terço, sem os vídeos muito novos."""
    out = {}
    for fmt in formatos:
        vs = sorted((v for v in videos if v["formato"] == fmt and v.get("multiplo") is not None and v.get("data")),
                    key=lambda v: v["data"])
        novos = [v for v in vs if (hoje - v["data"]).days < IDADE_MIN]
        vs = [v for v in vs if v not in novos]
        if len(vs) < MIN_FORMATO:
            continue
        n = max(2, len(vs) // 3)
        ini, fim = mediana(v["multiplo"] for v in vs[:n]), mediana(v["multiplo"] for v in vs[-n:])
        leitura = ("CAINDO" if fim <= ini * 0.6 else "SUBINDO" if fim >= ini * 1.6 else "ESTÁVEL")
        out[fmt] = {"inicio": ini, "fim": fim, "por_terco": n, "leitura": leitura,
                    "de": vs[0]["data"].isoformat(), "ate": vs[-1]["data"].isoformat(), "fora_por_serem_novos": len(novos)}
    return out


def constancia(videos, hoje):
    """Intervalo típico entre envios, buracos (mais que o dobro do típico) e dias desde o último."""
    datas = sorted({v["data"] for v in videos if v.get("data")})
    if len(datas) < 4:
        return {}
    intervalos = [(b - a).days for a, b in zip(datas, datas[1:])]
    tipico = statistics.median(intervalos)
    limite = max(tipico * 1.8, tipico + 4)
    buracos = [{"depois_de": a.isoformat(), "dias": (b - a).days}
               for a, b in zip(datas, datas[1:]) if (b - a).days > limite]
    desde = (hoje - datas[-1]).days
    return {"intervalo_tipico": tipico, "buracos": buracos, "ultimo": datas[-1].isoformat(),
            "dias_desde_o_ultimo": desde, "atrasado": desde > limite}


def analisar(videos, historico=({}, {}), hoje=None):
    hoje = hoje or datetime.date.today()
    por_titulo, por_id = historico
    for v in videos:
        d = v.get("duracao")
        v["formato"] = "short" if d is not None and d <= SHORT_MAX else "longo"
        prefixo, promessa = serie(" ".join(v["titulo"].split()))
        v["serie"] = prefixo
        fid, nome, hits = classify(promessa)                # título de série: a fórmula está na promessa
        if not fid and prefixo:
            fid, nome, hits = classify(v["titulo"])
        v["formula_titulo"] = fid
        reg = por_id.get(v["id"]) or por_titulo.get(fold(v["titulo"])) or {}
        v["formula_gancho"] = reg.get("gancho") or None
        v["no_historico"] = bool(reg)
    formatos, avisos = {}, []
    for fmt in ("longo", "short"):
        vs = [v for v in videos if v["formato"] == fmt]
        if not vs:
            continue
        if len(vs) < MIN_FORMATO:
            avisos.append(f"só {len(vs)} vídeo(s) {fmt}(s): pouco para tirar mediana, ficaram de fora")
            for v in vs:
                v["multiplo"] = None
            continue
        med = statistics.median(v["views"] for v in vs) or 1
        for v in vs:
            v["multiplo"] = round(v["views"] / med, 2)
        formatos[fmt] = {"videos": len(vs), "mediana_views": med,
                         "ctr_mediano": mediana(v["ctr"] for v in vs),
                         "pct_mediano": mediana(v["pct"] for v in vs)}

    def grupos(chave, sem_formula=True):
        out = []
        for fmt in formatos:
            base = [v for v in videos if v["formato"] == fmt and v.get("multiplo") is not None]
            ids = sorted({v[chave] for v in base if v[chave]})
            for fid in ids + ([None] if sem_formula else []):
                vs = [v for v in base if v[chave] == fid]
                if not vs:
                    continue
                out.append({"formato": fmt, "formula_id": fid,
                            "formula": FORMULAS.get(fid, "sem fórmula reconhecida") if fid else "sem fórmula reconhecida",
                            "videos": len(vs), "multiplo_mediano": round(statistics.median(v["multiplo"] for v in vs), 2),
                            "ctr_mediano": mediana(v["ctr"] for v in vs), "pct_mediano": mediana(v["pct"] for v in vs),
                            "sinal": len(vs) >= MIN_GRUPO, "quase_tudo": len(vs) > 0.6 * len(base)})
        out.sort(key=lambda g: (g["formato"], not g["sinal"], -g["multiplo_mediano"]))
        return out

    com_gancho = [v for v in videos if v["formula_gancho"]]
    try:
        from calibrar import idioma                                      # noqa: E402
        lingua = idioma([v["titulo"] for v in videos]) if len(videos) >= 3 else "pt"
    except Exception:                                                    # pragma: no cover
        lingua = "pt"
    if lingua != "pt":
        avisos.append("os títulos não parecem português do Brasil: este pacote é feito para canais brasileiros, "
                      "e as fórmulas e os traços do título não valem aqui (os números, sim). Se o canal usa "
                      "títulos traduzidos, exporte com o Studio em português.")
    em_serie = sum(1 for v in videos if v.get("serie"))
    if videos and em_serie >= 0.5 * len(videos):
        avisos.append(f"{em_serie} de {len(videos)} títulos têm prefixo de série (\"NOME: promessa\"): a fórmula "
                      "foi lida na promessa, depois dos dois-pontos.")
    for v in videos:
        v["data"] = data(v.get("publicado"))
        c = v.get("curtidas")
        v["curtidas_mil"] = round(c / v["views"] * 1000, 1) if c is not None and v["views"] else None
    return {"tracos": tracos(videos, formatos), "alcance": alcance(videos, formatos), "tendencia": tendencia(videos, formatos, hoje),
            "constancia": constancia(videos, hoje),"videos": len(videos), "formatos": formatos, "avisos": avisos,
            "titulos": grupos("formula_titulo"),
            "ganchos": grupos("formula_gancho", sem_formula=False) if com_gancho else [],
            "fora_do_historico": sum(1 for v in videos if not v["formula_gancho"]),
            "no_historico": sum(1 for v in videos if v["no_historico"]),
            "ranking": sorted((v for v in videos if v.get("multiplo") is not None), key=lambda v: -v["multiplo"])}


# ---------- saída ----------

def br(x, casas=1):
    return "-" if x is None else f"{x:.{casas}f}".replace(".", ",")


def mil(n):
    return f"{int(n):,}".replace(",", ".")


def pct(x):
    return "-" if x is None else br(x) + "%"


def veredito(g):
    if not g.get("formula_id"):
        return "-"                                   # "sem fórmula" não é uma fórmula para recomendar
    if g.get("quase_tudo"):
        return "é quase o canal inteiro"
    if not g["sinal"]:
        return "pouco dado"
    if g["multiplo_mediano"] >= 1.3:
        return "FUNCIONA AQUI"
    if g["multiplo_mediano"] <= 0.75:
        return "não funciona aqui"
    return "na média"


def render(a, out=sys.stdout):
    print(f"\n  RESULTADO DO CANAL  ·  {a['videos']} vídeos", file=out)
    for fmt, f in a["formatos"].items():
        print(f"    {fmt:<6} {f['videos']:>3} vídeos   mediana {mil(f['mediana_views'])} views   "
              f"CTR {pct(f['ctr_mediano'])}   assistido {pct(f['pct_mediano'])}", file=out)
    for av in a["avisos"]:
        print(f"    {av}", file=out)
    if a["formatos"] and all(f["ctr_mediano"] is None for f in a["formatos"].values()):
        print("    sem CTR e sem retenção (dados públicos ou exportação sem essas colunas)", file=out)

    def tabela(titulo, grupos):
        print(f"\n  {titulo}", file=out)
        for fmt in a["formatos"]:
            gs = [g for g in grupos if g["formato"] == fmt]
            if not gs:
                continue
            print(f"    [{fmt}]", file=out)
            for g in gs:
                print(f"    {br(g['multiplo_mediano'], 2):>6}x  {g['videos']:>2} vídeo(s)  CTR {pct(g['ctr_mediano']):>5}  "
                      f"assistido {pct(g['pct_mediano']):>5}   {g['formula'][:30]:<30} {veredito(g)}", file=out)

    tabela("FÓRMULAS DE TÍTULO  (múltiplo mediano sobre o próprio canal)", a["titulos"])
    if a.get("tracos"):
        print("\n  TRAÇOS DO TÍTULO  (múltiplo mediano com o traço contra sem; correlação, não causa)", file=out)
        fmt = None
        for t in a["tracos"]:
            if t["formato"] != fmt:
                fmt = t["formato"]
                print(f"    [{fmt}]", file=out)
            print(f"      {t['traco']:<17} com {br(t['mult_com'], 2):>6}x ({t['com']:>2})  ·  sem {br(t['mult_sem'], 2):>6}x "
                  f"({t['sem']:>2})   {t['leitura']}", file=out)
    if a["ganchos"]:
        tabela("FÓRMULAS DE GANCHO  (do historico.md)", a["ganchos"])
        print(f"    {a['fora_do_historico']} vídeo(s) sem a fórmula do gancho no historico.md ficaram fora desta tabela",
              file=out)
    else:
        print("\n  FÓRMULAS DE GANCHO  nenhum vídeo da exportação está no historico.md com a fórmula do gancho.\n"
              "                      O /yt-roteiro anota ao publicar; com o tempo esta tabela aparece.", file=out)
    render_canal(a, out)
    print("\n  MELHORES", file=out)
    for v in a["ranking"][:5]:
        print(f"    {br(v['multiplo'], 2):>6}x  {mil(v['views']):>9} views  {v['formato']:<5}  {v['titulo'][:60]}", file=out)
    print("  PIORES", file=out)
    for v in a["ranking"][-5:][::-1]:
        print(f"    {br(v['multiplo'], 2):>6}x  {mil(v['views']):>9} views  {v['formato']:<5}  {v['titulo'][:60]}", file=out)
    print("\n  O múltiplo mede o vídeo contra o próprio canal, não o título sozinho: assunto, thumbnail e\n"
          "  época também entram. Uma fórmula só ganha veredito com 3 vídeos ou mais.\n", file=out)


LEITURAS = {
    "ALCANCE": "os vídeos fracos têm MAIS curtidas por visualização: quem chega gosta. Faltou gente chegar -\n"
               "            olhe título, thumbnail e assunto antes de mexer no vídeo.",
    "CONTEÚDO": "os vídeos fracos têm MENOS curtidas por visualização: o vídeo não segurou quem chegou -\n"
                "            olhe gancho, ritmo e entrega (retenção) antes da embalagem.",
    "SEM DIFERENÇA": "as curtidas por visualização são parecidas nos fortes e nos fracos: a curtida não explica a diferença.",
}


def render_canal(a, out=sys.stdout):
    if not any(v for v in (a.get("alcance"), a.get("tendencia"), a.get("constancia"))):
        return
    if a.get("alcance"):
        print("\n  ALCANCE OU CONTEÚDO  (curtidas por mil visualizações)", file=out)
        for fmt, x in a["alcance"].items():
            print(f"    [{fmt}] fortes {br(x['fortes'])}  ·  fracos {br(x['fracos'])}  ->  {x['leitura']}", file=out)
            print(f"            {LEITURAS[x['leitura']]}", file=out)
    if a.get("tendencia"):
        print("\n  TENDÊNCIA  (múltiplo mediano, por ordem de publicação)", file=out)
        for fmt, x in a["tendencia"].items():
            extra = f"; {x['fora_por_serem_novos']} vídeo(s) com menos de {IDADE_MIN} dias fora" if x["fora_por_serem_novos"] else ""
            print(f"    [{fmt}] primeiros {x['por_terco']}: {br(x['inicio'], 2)}x  ·  últimos {x['por_terco']}: "
                  f"{br(x['fim'], 2)}x  ->  {x['leitura']}  ({x['de']} a {x['ate']}{extra})", file=out)
    c = a.get("constancia")
    if c:
        print("\n  CONSTÂNCIA", file=out)
        print(f"    um vídeo a cada {br(c['intervalo_tipico'], 0)} dia(s), em geral; último em {c['ultimo']}, "
              f"há {c['dias_desde_o_ultimo']} dia(s)" + ("  ->  ATRASADO" if c["atrasado"] else ""), file=out)
        for b in c["buracos"]:
            print(f"    buraco de {b['dias']} dias depois de {b['depois_de']}", file=out)


def para_markdown(a):
    lin = ["# Resultado do canal", "", f"{a['videos']} vídeos. Múltiplo sobre a mediana do próprio canal, Shorts e longos separados.", ""]
    for nome, grupos in (("Fórmulas de título", a["titulos"]), ("Fórmulas de gancho", a["ganchos"])):
        if not grupos:
            continue
        lin += [f"## {nome}", "", "| formato | fórmula | vídeos | múltiplo | CTR | assistido | veredito |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for g in grupos:
            lin.append(f"| {g['formato']} | {g['formula']} | {g['videos']} | {br(g['multiplo_mediano'], 2)}x | "
                       f"{br(g['ctr_mediano'])}% | {br(g['pct_mediano'])}% | {veredito(g)} |")
        lin.append("")
    if a.get("tracos"):
        lin += ["## Traços do título", ""]
        for t in a["tracos"]:
            lin.append(f"- {t['formato']}, {t['traco']}: com {br(t['mult_com'], 2)}x ({t['com']}), "
                       f"sem {br(t['mult_sem'], 2)}x ({t['sem']}): **{t['leitura']}**")
        lin.append("")
    if a.get("alcance"):
        lin += ["## Alcance ou conteúdo", ""]
        for fmt, x in a["alcance"].items():
            lin.append(f"- {fmt}: curtidas por mil views, fortes {br(x['fortes'])}, fracos {br(x['fracos'])}: **{x['leitura']}**")
        lin.append("")
    if a.get("tendencia"):
        lin += ["## Tendência", ""]
        for fmt, x in a["tendencia"].items():
            lin.append(f"- {fmt}: primeiros {br(x['inicio'], 2)}x, últimos {br(x['fim'], 2)}x: **{x['leitura']}**")
        lin.append("")
    c = a.get("constancia")
    if c:
        lin += ["## Constância", "", f"- um vídeo a cada {br(c['intervalo_tipico'], 0)} dia(s); último em {c['ultimo']}"
                + (" (atrasado)" if c["atrasado"] else "")]
        lin += [f"- buraco de {b['dias']} dias depois de {b['depois_de']}" for b in c["buracos"]]
        lin.append("")
    return "\n".join(lin) + "\n"


def url_do_canal(canal):
    c = canal.strip().rstrip("/")
    if c.startswith("http"):
        return re.sub(r"/(videos|shorts|streams|featured)$", "", c)
    return "https://www.youtube.com/" + (c if c.startswith("@") else "@" + c)


CAMPOS = ("id", "title", "view_count", "duration", "upload_date", "timestamp", "like_count", "comment_count")


def enxugar(no):
    """Guarda só o que a análise usa. O -J do yt-dlp traz formatos, legendas e miniaturas de cada
    vídeo, e o arquivo de um canal pequeno passava de 20 MB."""
    if isinstance(no, dict) and no.get("entries") is not None:
        return {"title": no.get("title"), "entries": [enxugar(e) for e in no["entries"] or []]}
    return {k: no.get(k) for k in CAMPOS if isinstance(no, dict) and no.get(k) is not None}


def coletar(canal, maximo, saida):
    """Lista pública do canal pelo yt-dlp: abas de vídeos e de Shorts, com data, curtidas e comentários.
    Só leitura de páginas públicas; nada de login."""
    import subprocess
    sys.path.insert(0, os.path.join(HERE, "..", "yt-roteiro"))
    from calibrar import ytdlp                                           # noqa: E402
    base, abas = url_do_canal(canal), []
    for aba in ("videos", "shorts"):
        print(f"baixando a lista de {aba} de {base} (pode levar alguns minutos)...", file=sys.stderr)
        r = subprocess.run(ytdlp() + ["-J", "--no-warnings", "--ignore-errors", "--skip-download",
                                      "--playlist-end", str(maximo), f"{base}/{aba}"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.stdout.strip().startswith("{"):
            abas.append(json.loads(r.stdout))
        elif aba == "videos":
            print(f"o yt-dlp não conseguiu ler {base}/videos:\n{r.stderr[-600:]}", file=sys.stderr)
            sys.exit(2)
    with open(saida, "w", encoding="utf-8") as fh:
        json.dump({"_type": "playlist", "entries": [enxugar(x) for x in abas]}, fh, ensure_ascii=False, indent=1)
    print(f"gravado em {saida} (dá para analisar de novo sem baixar: resultado.py {saida})", file=sys.stderr)
    return saida



def _avisar_revisao():
    """Avisa (no stderr) se as regras do pacote passaram da data de revisão."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-canais"))
        import canais                                                    # noqa: E402
        canais.avisar_revisao()
    except Exception:                                                    # o aviso nunca derruba a ferramenta
        pass


def main():
    _avisar_revisao()
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="O que funciona no próprio canal, a partir da exportação do Studio.")
    ap.add_argument("exportacao", nargs="?",
                    help='"Dados da tabela.csv" do modo avançado do Studio, o .zip inteiro, ou o JSON do yt-dlp')
    ap.add_argument("--coletar", metavar="CANAL",
                    help="@canal ou link: baixa os dados públicos pelo yt-dlp (vídeos e Shorts) e analisa")
    ap.add_argument("--max", type=int, default=60, help="com --coletar, quantos vídeos recentes por aba (padrão 60)")
    ap.add_argument("--saida", default="canal-publico.json", help="com --coletar, onde gravar o JSON (padrão canal-publico.json)")
    ap.add_argument("--canal", help="lê o historico.md deste canal e grava resultados.md na pasta dele")
    ap.add_argument("--historico", help="caminho de um historico.md (se não usar --canal)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.coletar:
        a.exportacao = coletar(a.coletar, a.max, a.saida)
    if not a.exportacao:
        ap.print_help()
        sys.exit(2)
    if not os.path.exists(a.exportacao):
        print(f"arquivo não encontrado: {a.exportacao}", file=sys.stderr)
        sys.exit(2)
    pasta = None
    if a.canal:
        sys.path.insert(0, os.path.join(HERE, "..", "yt-canais"))
        import canais                                                     # noqa: E402
        nome = canais.resolver(a.canal)
        if not nome:
            print(f'canal "{a.canal}" não existe. Crie com: canais.py criar {canais.slug(a.canal)}', file=sys.stderr)
            sys.exit(2)
        pasta = canais.pasta(nome)
    hist = a.historico or (os.path.join(pasta, "historico.md") if pasta else None)
    try:
        videos = ler_exportacao(a.exportacao)
    except (ValueError, zipfile.BadZipFile) as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
    if not videos:
        print("nenhum vídeo nessa exportação", file=sys.stderr)
        sys.exit(2)
    res = analisar(videos, ler_historico(hist))
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        render(res)
    if pasta:
        destino = os.path.join(pasta, "resultados.md")
        with open(destino, "w", encoding="utf-8") as fh:
            fh.write(para_markdown(res))
        print(f"gravado em {destino}", file=sys.stderr)


if __name__ == "__main__":
    main()
