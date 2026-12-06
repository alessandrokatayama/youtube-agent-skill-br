#!/usr/bin/env python3
"""comentarios.py - o que o público pede, pergunta e corrige nos comentários, e onde há golpe.

Comentário é a pesquisa de pauta mais barata que existe: o assunto que dez pessoas
pediram é o próximo vídeo. Esta ferramenta lê os comentários do canal e separa:

  TEMAS PEDIDOS        "faz um vídeo sobre Chernobyl", contados por assunto
  PERGUNTAS            as que se repetem, agrupadas pelas palavras em comum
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

PEDIDO = re.compile(
    r"\b(?:faz|faça|faca|fazer|fala|fale|traz|traga|mostra|mostre|conta|conte|ensina|explica|explique|"
    r"aborda|aborde|cobre)\b\s+(?:um |uma |mais um |outro |outra |o |a )?(?:vídeo|video|episódio|episodio|parte|"
    r"história|historia)\b(?![^.!?]{0,15}\b(?:desse|deste|dessa|desta)\b)|"
    r"\b(?:faz|faça|faca|fazer|fala|fale|traz|traga|mostra|mostre|conta|conte|explica|explique|aborda|aborde)\b"
    r"[^.!?]{0,30}\bsobre\b|"
    r"\b(?:próximo vídeo|proximo video|parte 2|parte dois|segunda parte|continuação|continuacao|"
    r"faz um sobre|faz sobre|fala sobre|você podia|vc podia|você poderia|vc poderia|poderia fazer|"
    r"queria ver|quero ver|adoraria ver|sugestão|sugestao|sugiro)\b", re.I)
PERGUNTA = re.compile(
    r"\?|^\s*(?:como|qual|quais|por que|porque|pq|onde|quando|quanto|quantos|quantas|o que|alguém sabe|"
    r"alguem sabe|tem como|dá pra|da pra|vale a pena|é verdade|e verdade)\b", re.I)
CORRECAO = re.compile(
    r"\b(?:na verdade|corrigindo|correção|correcao|errado|errada|erro|equívoco|equivoco|não foi|nao foi|"
    r"não é bem|nao e bem|faltou|esqueceu de|confundiu|pequena correção)\b", re.I)
GOLPE = re.compile(
    r"https?://|www\.|\bbit\.ly\b|wa\.me|\bt\.me\b|whats\s?app|\bwhats\b|\bzap\b|\btelegram\b|"
    r"\+?55\s?\(?\d{2}\)?\s?9?\d{4}|me chama|chama no|ganhe|ganhar dinheiro|renda extra|investimento|"
    r"\blucro\b|\bpix\b|sorteio|você ganhou|voce ganhou|parabéns,? você|parabens,? voce|clique no link|"
    r"\bcripto\b|\bbitcoin\b|\bforex\b", re.I)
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
    """Devolve (canal, [comentário]). Comentário: {texto, curtidas, video, autor, do_canal, resposta}."""
    texto = ler_texto(caminho)
    if texto.lstrip()[:1] in ("{", "["):
        return ler_json(json.loads(texto))
    if caminho.lower().endswith(".csv"):
        return "", ler_csv(texto)
    return "", [{"texto": l.strip(), "curtidas": 0, "video": "", "autor": "", "do_canal": False, "resposta": False}
                for l in texto.splitlines() if l.strip()]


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


def temas(pedidos):
    """Assuntos com nome próprio dentro dos pedidos: 'faz sobre Chernobyl' -> Chernobyl.

    Cada comentário conta uma vez por tema; "Césio" e "Césio 137" são o mesmo tema."""
    cont = {}
    for n, c in enumerate(pedidos):
        achados = {m.strip() for m in SOBRE.findall(c["texto"])} | {m.strip() for m in NOME.findall(c["texto"])}
        achados = {a for a in achados if len(a) >= 4 and a.split()[0] not in TITULOS_COMUNS}
        for a in achados:
            k = dobrar(a)
            t = cont.setdefault(k, {"tema": a, "ids": set(), "exemplo": c["texto"], "curt": 0})
            t["ids"].add(n)
    chaves = sorted(cont, key=len)                              # o nome mais curto absorve o mais longo
    for i, k in enumerate(chaves):
        for maior in chaves[i + 1:]:
            if k in cont and maior in cont and re.search(r"\b" + re.escape(k) + r"\b", maior):
                cont[k]["ids"] |= cont.pop(maior)["ids"]
    out = []
    for t in cont.values():
        ids = sorted(t["ids"], key=lambda n: -pedidos[n]["curtidas"])
        out.append({"tema": t["tema"], "pedidos": len(ids), "curtidas": sum(pedidos[n]["curtidas"] for n in ids),
                    "exemplo": pedidos[ids[0]]["texto"]})
    return sorted(out, key=lambda t: (-t["pedidos"], -t["curtidas"]))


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


def analisar(canal, coms):
    raiz = [c for c in coms if not c["do_canal"]]
    golpes = [c for c in raiz if GOLPE.search(c["texto"]) or se_passa_pelo_canal(c, canal)]
    limpos = [c for c in raiz if c not in golpes and not c["resposta"]]
    pedidos = [c for c in limpos if PEDIDO.search(c["texto"])]
    perguntas = [c for c in limpos if c not in pedidos and PERGUNTA.search(c["texto"])]
    correcoes = [c for c in limpos if c not in pedidos and CORRECAO.search(c["texto"])]
    return {"canal": canal, "total": len(coms), "do_canal": len(coms) - len(raiz),
            "videos": len({c["video"] for c in coms if c["video"]}),
            "temas": temas(pedidos), "pedidos": agrupar(pedidos), "perguntas": agrupar(perguntas),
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
    print("\n  TEMAS PEDIDOS  (assunto com nome próprio dentro de um pedido)", file=out)
    if not a["temas"]:
        print("    nenhum tema pedido com nome.", file=out)
    for t in a["temas"][:15]:
        print(f"    {t['pedidos']:>3}x  {t['tema']:<30}  {t['curtidas']:>5} curtidas   \"{cortar(t['exemplo'], 70)}\"", file=out)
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
    lin += [f"- {t['tema']}: {t['pedidos']} pedido(s), {t['curtidas']} curtidas" for t in a["temas"][:15]] or ["- nenhum"]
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
