#!/usr/bin/env python3
"""comentarios.py - o que o público pede, pergunta e corrige nos comentários, e onde há golpe.

Comentário é a pesquisa de pauta mais barata que existe: o assunto que dez pessoas
pediram é o próximo vídeo. Esta ferramenta lê os comentários do canal e separa:

  TEMAS PEDIDOS        "faz um vídeo sobre Chernobyl", contados por assunto
  PERGUNTAS            as que se repetem, agrupadas pelas palavras em comum
  CITADOS SEM PEDIR    o caso que o público conta ("aqui em Caraguatatuba houve uma tragédia")
  CORREÇÕES            "na verdade foi em 1755": confira antes de responder; pode virar vídeo
  GOLPES               link, WhatsApp, Telegram, Pix, "você ganhou", e perfil que se passa
                       pelo canal. Apague e bloqueie; ver /yt-resposta.

Uso
  python3 comentarios.py --coletar "@canal"                 # baixa pelo yt-dlp e analisa
  python3 comentarios.py --coletar "@canal" --videos 20 --max 300
  python3 comentarios.py comentarios.json                   # já baixados
  python3 comentarios.py comentarios.txt                    # um comentário por linha
  python3 comentarios.py exportacao.csv                     # coluna de texto (e de curtidas, se houver)
  python3 comentarios.py comentarios.json --canal lia       # grava comentarios.md na pasta do canal

No PowerShell, o @ do canal vai entre aspas.
"""

import argparse
import csv
import io
import json
import os
import re
import subprocess
import sys
import unicodedata

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))

VERBO = (r"(?:faz|faça|faca|façam|facam|fala|fale|falem|traz|traga|tragam|mostra|mostre|mostrem|ensina|"
         r"explica|explique|expliquem|aborda|aborde|abordem)")
PEDIDO = re.compile(
    VERBO + r"\b\s+(?:um |uma |mais um |mais uns |mais |outro |outra |o |a )?(?:vídeos?|videos?|episódios?|episodios?|"
    r"parte (?:2|dois|ii)|história|historia)\b(?![^.!?]{0,15}\b(?:desse|deste|dessa|desta)\b)|"
    r"\b" + VERBO + r"\b[^.!?]{0,30}\bsobre\b|"
    r"\b(?:queria|quero|gostaria de|adoraria) (?:ver|saber|conhecer)\b[^.!?]{0,15}\b(?:sobre|d[aoe]s?)\b|"
    r"\b(?:próximo vídeo|proximo video|parte 2|parte dois|segunda parte|continuação|continuacao|"
    r"faz um sobre|faz sobre|fala sobre|você podia|vc podia|você poderia|vc poderia|poderia fazer|"
    r"sugestão de (?:tema|vídeo|video)|sugestao de (?:tema|video)|sugiro)\b", re.I)
PERGUNTA = re.compile(
    r"\?|^\s*(?:como|qual|quais|por que|porque|pq|onde|quando|quanto|quantos|quantas|o que|alguém sabe|"
    r"alguem sabe|tem como|dá pra|da pra|vale a pena|é verdade|e verdade)\b", re.I)
CORRECAO = re.compile(
    r"\b(?:corrigindo|correção|correcao|o certo (?:é|e|seria)|na verdade[^.!?]{0,30}\b(?:foi|foram|eram|era|aconteceu)"
    r" (?:em |no |na )?\d+|não em \d{3,4}|nao em \d{3,4}|na realidade foi|na verdade (?:foi|eram|era|são|sao|é|e) "
    r"(?:em |no |na |o |a |de |\d+)|não foi (?:em|no|na) \d+|nao foi (?:em|no|na) \d+|não (?:eram|foram|morreram) \d+|"
    r"(?:você|vc|o narrador) (?:errou|se enganou|confundiu|disse errado|falou errado)|erro no (?:vídeo|video|nome|ano|dado)|"
    r"(?:errou|errada|errado) (?:o|a|no|na) (?:ano|data|nome|número|numero)|faltou (?:falar|dizer|mencionar|citar))\b", re.I)
GOLPE = re.compile(
    r"https?://|www\.|\bbit\.ly\b|wa\.me|\bt\.me\b|whats\s?app|\bwhats\b|\bzap\b|\btelegram\b|"
    r"\+?55\s?\(?\d{2}\)?\s?9?\d{4}|me chama|chama no|ganhe|ganhar dinheiro|renda extra|investimento|"
    r"\blucro\b|\bpix\b|sorteio|você ganhou|voce ganhou|parabéns,? você|parabens,? voce|clique no link|"
    r"\bcripto\b|\bbitcoin\b|\bforex\b|business (?:contact|email|e-mail|inquir)|\bcollab(?:oration)?\b|"
    r"\bsponsor(?:ship)?\b|promotion (?:offer|deal)|contato comercial pra|proposta de parceria", re.I)
GENERICO = (r"(?:história|historia|tragédia|tragedia|terremoto|tsunami|vulcão|vulcao|naufrágio|naufragio|desastre|"
            r"cidade|ilha|acidente|explosão|explosao|incêndio|incendio|furacão|furacao|enchente|inferno|caso|batalha|"
            r"guerra|usina|navio|barragem|massacre|queda|erupção|erupcao|epidemia|peste|crise|catástrofe|catastrofe|"
            r"receita|prato|jogo|filme|série|serie|livro|lugar|país|pais|time|jogador|personagem|época|epoca|sobre)")
EVENTO = (r"(?:tragédia|tragedia|catástrofe|catastrofe|desastre|terremoto|tsunami|vulcão|vulcao|naufrágio|naufragio|"
          r"acidente|explosão|explosao|incêndio|incendio|furacão|furacao|enchente|massacre|erupção|erupcao|epidemia|"
          r"guerra|batalha|caso|receita|prato)")
ALVO = re.compile(r"\b(?:" + GENERICO + r")\s+(?:d[aoe]s?|em|no|na)\s+(?:o |a |os |as )?"
                  r"((?!(?:um|uma|uns|umas|ele|ela|isso|esse|essa|este|esta|tudo|mais|muito|como)\b)"
                  r"[a-zà-ÿ][\wà-ÿ'-]{2,}(?:\s+(?:de |do |da )?[a-zà-ÿ][\wà-ÿ'-]{2,})?)", re.I)
SOBRE = re.compile(r"\b(?:sobre|da|do|de)\s+(?:a\s+|o\s+|os\s+|as\s+)?((?:[A-ZÀ-Ý][\wÀ-ÿ'-]+)(?:\s+(?:de\s+|do\s+|da\s+)?"
                   r"[A-ZÀ-Ý0-9][\wÀ-ÿ'-]*){0,3})")
NOME = re.compile(r"(?<![.!?]\s)(?<!^)\b([A-ZÀ-Ý][a-zà-ÿ]{2,}(?:\s+(?:de\s+|do\s+|da\s+)?[A-ZÀ-Ý][a-zà-ÿ]+){0,2})")

STOP = set("""a o os as um uma uns umas de do da dos das pra pro para por em no na nos nas e ou com sem seu sua seus
suas voce voces vc meu minha eu isso este esta esse essa isto aquilo como que qual quais quando porque por se ja so
nao sim mais muito muita muitos muitas tambem ai la aqui ate ser ter foi era sao tem tinha fazer faz fala video videos
canal parabens obrigado obrigada top show legal otimo otima bom boa melhor sobre q pq tb tbm ne entao gente mano cara
ele ela eles elas lhe me te nos ao aos tudo todo toda todos todas onde quanto quantos depois antes ainda sempre nunca
alguem algum alguma pode poderia podia queria quero ver acho achei sei hoje agora vai vou vamos parte proximo esse
dessa desse nessa nesse deste desta""".split())

TITULOS_COMUNS = {"Deus", "Brasil", "Obrigado", "Obrigada", "Parabéns", "Excelente", "Muito", "Que", "Como", "Esse",
                  "Essa", "Este", "Esta", "Eu", "Você", "Vc", "Por", "Para", "Pra", "Qual", "Quando", "Onde",
                  "Show", "Top", "Amei", "Adorei", "Gostei", "Vídeo", "Canal", "Faz", "Fala", "Seria", "Poderia",
                  "Ótimo", "Otimo", "Sério", "Nossa", "Mano", "Cara", "Gente", "Olá", "Ola", "Oi", "Boa", "Bom"}


def dobrar(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def tokens(t):
    return {w for w in re.findall(r"[a-z0-9]+", dobrar(t)) if len(w) > 3 and w not in STOP}


# ---------------------------------------------------------------- entrada

def ler_texto(caminho):
    with open(caminho, "rb") as fh:
        dados = fh.read()
    if dados[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dados.decode("utf-16")
    if len(dados) > 2 and dados[1:2] == b"\x00":
        return dados.decode("utf-16-le")
    return dados.decode("utf-8-sig", errors="replace")


def ler(caminho):
    """Devolve (canal, [comentário]). Comentário: {texto, curtidas, video, autor, do_canal, resposta}.
    Com JSON, a lista de títulos dos vídeos fica em TITULOS (para marcar tema já feito)."""
    texto = ler_texto(caminho)
    if texto.lstrip()[:1] in ("{", "["):
        return ler_json(json.loads(texto))
    if caminho.lower().endswith(".csv"):
        return "", ler_csv(texto)
    return "", [{"texto": l.strip(), "curtidas": 0, "video": "", "autor": "", "do_canal": False, "resposta": False}
                for l in texto.splitlines() if l.strip()]


TITULOS = []


def ler_json(d):
    pilha, out, canal = (d if isinstance(d, list) else [d]), [], ""
    while pilha:
        e = pilha.pop(0)
        if not isinstance(e, dict):
            continue
        canal = canal or e.get("channel") or e.get("uploader") or ""
        if e.get("entries"):
            pilha.extend(e["entries"])
            continue
        if e.get("title"):
            TITULOS.append(e["title"])
        for c in e.get("comments") or []:
            if not c.get("text"):
                continue
            out.append({"texto": c["text"], "curtidas": int(c.get("like_count") or 0), "video": e.get("title", ""),
                        "autor": c.get("author", ""), "do_canal": bool(c.get("author_is_uploader")),
                        "resposta": (c.get("parent") or "root") != "root"})
    return canal, out


def ler_csv(texto):
    linhas = list(csv.reader(io.StringIO(texto)))
    if not linhas:
        return []
    cab = [dobrar(c) for c in linhas[0]]
    ix = next((i for i, c in enumerate(cab) if c in ("texto", "comentario", "comment", "comments", "text")), 0)
    il = next((i for i, c in enumerate(cab) if c in ("curtidas", "likes", "like_count", "gostei")), None)
    out = []
    for l in linhas[1:]:
        if len(l) <= ix or not l[ix].strip():
            continue
        try:
            cur = int(float(l[il])) if il is not None and l[il] else 0
        except ValueError:
            cur = 0
        out.append({"texto": l[ix].strip(), "curtidas": cur, "video": "", "autor": "", "do_canal": False,
                    "resposta": False})
    return out


# ---------------------------------------------------------------- análise

def se_passa_pelo_canal(c, canal):
    """Perfil com o nome do canal que não é o canal: o golpe mais comum em canal que cresce."""
    if not canal or c["do_canal"] or not c["autor"]:
        return False
    a, k = re.sub(r"[^a-z0-9]", "", dobrar(c["autor"])), re.sub(r"[^a-z0-9]", "", dobrar(canal))
    return len(k) >= 4 and k in a


PARADA = {"por", "favor", "pfv", "pf", "pls", "obrigado", "obrigada", "parabens", "please", "tambem", "tbm", "ai",
          "aqui", "hoje", "agora", "seria", "ficaria", "ia", "canal", "video", "videos", "narrador", "voces", "vcs"}


def alvos(texto):
    """O nome que vem depois de 'história de', 'tragédia em', 'catástrofe de'... Uma palavra, ou duas
    quando a segunda tem maiúscula ou vem depois de de/do/da ('Santa Helena', 'ilha de Páscoa')."""
    out = []
    for m in ALVO.finditer(texto):
        cabeca = m.group(0).split()[0]
        palavras = []
        for w in m.group(1).split():
            limpa = dobrar(w)
            if limpa in PARADA or (limpa in STOP and limpa not in ("de", "do", "da")):
                break
            if palavras and limpa not in ("de", "do", "da") and not w[:1].isupper() \
                    and dobrar(palavras[-1]) not in ("de", "do", "da"):
                break
            palavras.append(w)
        while palavras and palavras[-1].lower() in ("de", "do", "da"):
            palavras.pop()
        if palavras and re.fullmatch(GENERICO, palavras[0], re.I):
            palavras = palavras[1:]
        if palavras:
            out.append((" ".join(palavras), bool(re.fullmatch(EVENTO, cabeca, re.I)) or palavras[0][:1].isupper()))
    return out


def ja_feito(k, feitos):
    """Tema já coberto por um título do canal, inclusive com erro de digitação (Galviston, Galveston)."""
    import difflib
    if any(re.search(r"\b" + re.escape(k) + r"\b", f) for f in feitos):
        return True
    palavras = {w for f in feitos for w in re.findall(r"[a-z0-9]+", f) if len(w) >= 5}
    return all(any(difflib.SequenceMatcher(None, p, w).ratio() >= 0.8 for w in palavras)
               for p in k.split() if len(p) >= 5) and any(len(p) >= 5 for p in k.split())


def candidatos(texto):
    """Nomes de assunto num pedido: o que vem depois de 'história de', 'sobre', 'terremoto de'..., em
    maiúscula ou não (nos comentários quase ninguém usa maiúscula), e os nomes próprios."""
    achados = [a for a, _ in alvos(texto)]
    achados += [m.strip() for m in SOBRE.findall(texto)]
    achados += [m.group(1).strip() for m in NOME.finditer(texto)                # "Eu André Luis" é quem pede, não o tema
                if not re.search(r"\b(?:eu|sou|chamo|nome é|nome e)\s*$", texto[:m.start()], re.I)]
    return {a for a in achados if len(a) >= 4 and a.split()[0] not in TITULOS_COMUNS
            and not re.fullmatch(GENERICO, a.split()[0], re.I)}


def temas(pedidos, titulos=()):
    """Assuntos dentro dos pedidos: 'faz a história de cracatoa' -> Cracatoa.

    Cada comentário conta uma vez por tema; "Césio" e "Césio 137" são o mesmo tema. Tema que já
    aparece no título de um vídeo do canal vem marcado como já feito."""
    cont = {}
    for n, c in enumerate(pedidos):
        for a in candidatos(c["texto"]):
            k = dobrar(a)
            t = cont.setdefault(k, {"tema": a[:1].upper() + a[1:], "ids": set()})
            t["ids"].add(n)
    chaves = sorted(cont, key=len)                              # o nome mais curto absorve o mais longo
    for i, k in enumerate(chaves):
        for maior in chaves[i + 1:]:
            if k in cont and maior in cont and re.search(r"\b" + re.escape(k) + r"\b", maior):
                cont[k]["ids"] |= cont.pop(maior)["ids"]
    feitos = [dobrar(t) for t in titulos]
    out = []
    for k, t in cont.items():
        ids = sorted(t["ids"], key=lambda n: -pedidos[n]["curtidas"])
        out.append({"tema": t["tema"], "pedidos": len(ids), "curtidas": sum(pedidos[n]["curtidas"] for n in ids),
                    "exemplo": pedidos[ids[0]]["texto"],
                    "ja_feito": ja_feito(k, feitos)})
    return sorted(out, key=lambda t: (t["ja_feito"], -t["pedidos"], -t["curtidas"]))


def agrupar(coms, limite=0.34):
    """Agrupa comentários parecidos pelas palavras em comum (Jaccard), o mais curtido como exemplo."""
    grupos = []
    for c in sorted(coms, key=lambda c: -c["curtidas"]):
        tk = tokens(c["texto"])
        if not tk:
            continue
        for g in grupos:                                    # compara com o primeiro (o mais curtido) do grupo
            if len(tk & g["tokens"]) / len(tk | g["tokens"]) >= limite:
                g["itens"].append(c)
                break
        else:
            grupos.append({"tokens": set(tk), "itens": [c]})
    out = []
    for g in grupos:
        it = g["itens"]
        comuns = set.intersection(*(tokens(c["texto"]) for c in it)) if len(it) > 1 else set()
        out.append({"vezes": len(it), "curtidas": sum(c["curtidas"] for c in it), "exemplo": it[0]["texto"],
                    "palavras": sorted(comuns)[:6], "videos": sorted({c["video"] for c in it if c["video"]})[:3]})
    return sorted(out, key=lambda g: (-g["vezes"], -g["curtidas"]))


def citados(coms, titulos=()):
    """Assuntos que o público cita sem pedir ('aqui em Caraguatatuba houve uma tragédia...'):
    pauta em potencial. Só o que vem depois de um substantivo de assunto, sem nome solto."""
    feitos = [dobrar(t) for t in titulos]
    cont = {}
    for c in coms:
        vistos = set()
        for a, forte in alvos(c["texto"]):
            if not forte:                     # "livro de mitologia", "navio de cruzeiro": palavra comum, não caso
                continue
            k = dobrar(a)
            if len(k) < 4 or k in vistos or k in STOP or ja_feito(k, feitos):
                continue
            vistos.add(k)
            t = cont.setdefault(k, {"tema": a[:1].upper() + a[1:], "vezes": 0, "curtidas": 0, "exemplo": c["texto"]})
            t["vezes"] += 1
            t["curtidas"] += c["curtidas"]
    return sorted(cont.values(), key=lambda t: (-t["vezes"], -t["curtidas"]))


def analisar(canal, coms, titulos=None):
    raiz = [c for c in coms if not c["do_canal"]]
    golpes = [c for c in raiz if GOLPE.search(c["texto"]) or se_passa_pelo_canal(c, canal)]
    limpos = [c for c in raiz if c not in golpes and not c["resposta"]]
    pedidos = [c for c in limpos if PEDIDO.search(c["texto"])]
    perguntas = [c for c in limpos if c not in pedidos and PERGUNTA.search(c["texto"])]
    correcoes = [c for c in limpos if c not in pedidos and CORRECAO.search(c["texto"])]
    pt = sum(1 for c in raiz if re.search(r"\b(?:não|nao|você|voce|muito|que|de|é|uma|isso|pra)\b", c["texto"], re.I))
    lingua_ok = not raiz or pt >= 0.5 * len(raiz)
    return {"canal": canal, "total": len(coms), "do_canal": len(coms) - len(raiz), "portugues": lingua_ok,
            "videos": len({c["video"] for c in coms if c["video"]}),
            "temas": temas(pedidos, TITULOS if titulos is None else titulos),
            "citados": citados([c for c in limpos if c not in pedidos], TITULOS if titulos is None else titulos), "pedidos": agrupar(pedidos), "perguntas": agrupar(perguntas),
            "correcoes": sorted(correcoes, key=lambda c: -c["curtidas"])[:10],
            "golpes": {"total": len(golpes), "se_passam_pelo_canal": sum(1 for c in golpes if se_passa_pelo_canal(c, canal)),
                       "exemplos": [c["texto"][:120] for c in golpes[:5]]}}


# ---------------------------------------------------------------- saída

def cortar(t, n=110):
    t = " ".join(t.split())
    return t if len(t) <= n else t[:n - 1] + "…"


def render(a, out=sys.stdout):
    print(f"\n  COMENTÁRIOS  ·  {a['total']} lidos em {a['videos'] or '?'} vídeo(s)"
          + (f"  ·  canal {a['canal']}" if a["canal"] else ""), file=out)
    if not a.get("portugues", True):
        print("\n  ATENÇÃO  a maioria dos comentários não parece português do Brasil: este pacote lê comentários "
              "em português, e os temas e as perguntas abaixo podem estar incompletos.", file=out)
    print("\n  TEMAS PEDIDOS  (o assunto dentro de um pedido; \"já tem vídeo\" quando o canal já fez)", file=out)
    if not a["temas"]:
        print("    nenhum tema pedido com nome.", file=out)
    for t in a["temas"][:15]:
        feito = "  (já tem vídeo)" if t["ja_feito"] else ""
        print(f"    {t['pedidos']:>3}x  {t['tema'][:28]:<28}  {t['curtidas']:>5} curtidas   \"{cortar(t['exemplo'], 60)}\"{feito}",
              file=out)
    if a.get("citados"):
        print("\n  CITADOS SEM PEDIR  (o público conta de outro caso: pauta em potencial; confira antes)", file=out)
        for t in a["citados"][:8]:
            print(f"    {t['vezes']:>3}x  {t['tema'][:28]:<28}  {t['curtidas']:>5} curtidas   \"{cortar(t['exemplo'], 60)}\"",
                  file=out)
    for titulo, chave in (("PEDIDOS QUE SE REPETEM", "pedidos"), ("PERGUNTAS QUE SE REPETEM", "perguntas")):
        print(f"\n  {titulo}", file=out)
        rep = [g for g in a[chave] if g["vezes"] > 1]
        if not rep:
            print("    nenhum repetido" + (" (os temas pedidos estão acima)." if chave == "pedidos" else "."), file=out)
        for g in rep[:10]:
            pal = f"  [{', '.join(g['palavras'])}]" if g["palavras"] else ""
            print(f"    {g['vezes']:>3}x  {g['curtidas']:>5} curtidas{pal}", file=out)
            print(f"          \"{cortar(g['exemplo'])}\"", file=out)
    print("\n  CORREÇÕES  (confira na fonte antes de responder; a mais curtida pode virar vídeo ou fixado)", file=out)
    if not a["correcoes"]:
        print("    nenhuma.", file=out)
    for c in a["correcoes"][:6]:
        print(f"    {c['curtidas']:>5} curtidas  \"{cortar(c['texto'])}\"", file=out)
    g = a["golpes"]
    print("\n  GOLPES E SPAM", file=out)
    if not g["total"]:
        print("    nenhum sinal.", file=out)
    else:
        extra = f", {g['se_passam_pelo_canal']} com o nome do canal" if g["se_passam_pelo_canal"] else ""
        print(f"    {g['total']} comentário(s) com link, contato, Pix ou promessa de dinheiro{extra}.", file=out)
        for e in g["exemplos"][:3]:
            print(f"      \"{cortar(e, 90)}\"", file=out)
        print("    Apague e bloqueie. No Studio, Configurações > Comunidade: bloqueie links e ponha WhatsApp, "
              "Telegram e o nome do canal nas palavras bloqueadas.", file=out)


def para_markdown(a):
    lin = [f"# Comentários{(' de ' + a['canal']) if a['canal'] else ''}", "",
           f"{a['total']} comentários lidos em {a['videos'] or '?'} vídeo(s).", "", "## Temas pedidos", ""]
    lin += [f"- {t['tema']}: {t['pedidos']} pedido(s), {t['curtidas']} curtidas" + (" (já tem vídeo)" if t["ja_feito"] else "")
            for t in a["temas"][:15]] or ["- nenhum"]
    for titulo, chave in (("Pedidos que se repetem", "pedidos"), ("Perguntas que se repetem", "perguntas")):
        lin += ["", f"## {titulo}", ""]
        lin += [f"- {g['vezes']}x, {g['curtidas']} curtidas: \"{cortar(g['exemplo'])}\"" for g in a[chave][:10]] or ["- nenhuma"]
    lin += ["", "## Correções", ""]
    lin += [f"- {c['curtidas']} curtidas: \"{cortar(c['texto'])}\"" for c in a["correcoes"]] or ["- nenhuma"]
    lin += ["", "## Golpes", "", f"- {a['golpes']['total']} comentário(s) suspeitos"]
    return "\n".join(lin) + "\n"


# ---------------------------------------------------------------- coleta

def url_do_canal(canal):
    c = canal.strip().rstrip("/")
    if c.startswith("http"):
        return re.sub(r"/(videos|shorts|streams|featured)$", "", c)
    return "https://www.youtube.com/" + (c if c.startswith("@") else "@" + c)


CAMPOS_COM = ("text", "like_count", "author", "author_is_uploader", "parent", "timestamp")


def enxugar(no):
    if isinstance(no, dict) and no.get("entries") is not None:
        return {"channel": no.get("channel") or no.get("uploader"), "entries": [enxugar(e) for e in no["entries"] or []]}
    if not isinstance(no, dict):
        return {}
    return {"id": no.get("id"), "title": no.get("title"), "channel": no.get("channel") or no.get("uploader"),
            "comments": [{k: c.get(k) for k in CAMPOS_COM if c.get(k) is not None} for c in no.get("comments") or []]}


def coletar(canal, videos, maximo, saida):
    """Comentários mais relevantes dos vídeos recentes, pelo yt-dlp. Só páginas públicas, sem login."""
    sys.path.insert(0, os.path.join(HERE, "..", "yt-roteiro"))
    from calibrar import ytdlp                                           # noqa: E402
    base = url_do_canal(canal)
    print(f"baixando os comentários de {videos} vídeo(s) de {base} (leva alguns minutos)...", file=sys.stderr)
    r = subprocess.run(ytdlp() + ["-J", "--no-warnings", "--ignore-errors", "--skip-download", "--write-comments",
                                  "--playlist-end", str(videos), "--extractor-args",
                                  f"youtube:max_comments={maximo},{maximo},0,0;comment_sort=top", f"{base}/videos"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not r.stdout.strip().startswith("{"):
        print(f"o yt-dlp não conseguiu ler {base}/videos:\n{r.stderr[-600:]}", file=sys.stderr)
        sys.exit(2)
    with open(saida, "w", encoding="utf-8") as fh:
        json.dump(enxugar(json.loads(r.stdout)), fh, ensure_ascii=False, indent=1)
    print(f"gravado em {saida} (dá para analisar de novo sem baixar: comentarios.py {saida})", file=sys.stderr)
    return saida


def pasta_do_canal(nome):
    sys.path.insert(0, os.path.join(HERE, "..", "yt-canais"))
    import canais                                                        # noqa: E402
    n = canais.resolver(nome)
    return canais.pasta(n) if n else None


def main():
    ap = argparse.ArgumentParser(description="Pedidos, perguntas, correções e golpes nos comentários.")
    ap.add_argument("arquivo", nargs="?", help="JSON do --coletar (ou do yt-dlp --write-comments), .txt ou .csv")
    ap.add_argument("--coletar", metavar="CANAL", help='"@canal" ou link: baixa os comentários pelo yt-dlp')
    ap.add_argument("--videos", type=int, default=15, help="com --coletar, quantos vídeos recentes (padrão 15)")
    ap.add_argument("--max", type=int, default=200, help="com --coletar, comentários por vídeo (padrão 200)")
    ap.add_argument("--saida", default="comentarios.json", help="com --coletar, onde gravar (padrão comentarios.json)")
    ap.add_argument("--canal", help="grava comentarios.md na pasta deste canal")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.coletar:
        a.arquivo = coletar(a.coletar, a.videos, a.max, a.saida)
    if not a.arquivo:
        ap.print_help()
        sys.exit(2)
    if not os.path.exists(a.arquivo):
        sys.exit(f"não achei {a.arquivo}")
    canal, coms = ler(a.arquivo)
    if not coms:
        sys.exit("nenhum comentário no arquivo. Com o yt-dlp, use --coletar (ele pede os comentários).")
    an = analisar(canal, coms)
    if a.json:
        print(json.dumps(an, ensure_ascii=False, indent=1))
    else:
        render(an)
    if a.canal:
        p = pasta_do_canal(a.canal)
        if not p:
            sys.exit(f"canal {a.canal} não encontrado")
        with open(os.path.join(p, "comentarios.md"), "w", encoding="utf-8") as fh:
            fh.write(para_markdown(an))
        print(f"\n  gravado em {os.path.join(p, 'comentarios.md')}", file=sys.stderr)


if __name__ == "__main__":
    main()
