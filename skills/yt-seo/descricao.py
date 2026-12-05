#!/usr/bin/env python3
"""
descricao.py - revisa a descrição de um vídeo do YouTube antes de publicar.

A primeira coisa que ele imprime é o pedaço que aparece antes do "...mais",
porque é a única parte que quase todo mundo lê e é ela que vira o trecho da
busca. O tamanho exato muda com a tela; o script usa as duas primeiras linhas
ou 150 caracteres, o que vier antes, como aproximação.

Confere também:
  BUSCA        os termos que o vídeo precisa ganhar estão no título ou nas duas
               primeiras linhas? (ignora acento e maiúscula)
  PUBLICIDADE  se há patrocínio, presente, permuta ou link de afiliado, a
               identificação precisa estar visível sem clicar em "...mais".
               O guia do CONAR em vigor desde 1º de junho de 2026 trata link
               com comissão como publicidade e pede identificação ostensiva.
  HASHTAGS     o YouTube mostra até 3 acima do título; com mais de 60, ignora
               todas. Hashtag não tem espaço.
  CAPÍTULOS    se há marcações de tempo, elas valem (0:00 primeiro, 3 ou mais,
               10 segundos cada, em ordem)?
  LIMITES      5.000 caracteres na descrição, 500 nas tags, e nada de < ou >.

Uso
  python3 descricao.py descricao.txt --titulo "..." --busca "termo um,termo dois"
  python3 descricao.py descricao.txt --publi --tags "claude,youtube studio"
  python3 descricao.py descricao.txt --json
"""

import argparse
import json
import os
import re
import sys
import textwrap
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "yt-capitulos"))
try:
    from capitulos import from_description, validate  # noqa: E402
except Exception:                                      # yt-seo copiado sozinho
    from_description = validate = None

def _regras(secao):
    """Números de plataforma de yt-canais/regras.json. Os valores de reserva valem se o arquivo sumir."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-canais", "regras.json"),
                  encoding="utf-8") as fh:
            return json.load(fh).get(secao, {})
    except (OSError, ValueError):
        return {}


_R = _regras("descricao")
PREVIEW, PREVIEW_LINES = _R.get("previa_caracteres", 150), _R.get("previa_linhas", 2)
MAX_DESC, MAX_TAGS = _R.get("limite", 5000), _R.get("tags_limite_caracteres", 500)
MAX_HASH, SHOWN_HASH = _R.get("hashtags_ignora_acima_de", 60), _R.get("hashtags_acima_do_titulo", 3)

AD_STRONG = re.compile(r"(?i)\b(?:patrocin\w*|publi(?:cidade)?|publipost|permuta|comiss[ãa]o|afiliad[oa]s?)")
AD_WEAK = re.compile(r"(?i)\b(?:parceria|cupom|c[óo]digo de desconto|recebid[oa]s? (?:da|do|de presente)|"
                     r"presente(?:ado)? (?:da|do|pela|pelo))")
AD_LINKS = re.compile(r"(?i)(?:amzn\.to|amazon\.com\.br/[^\s]*tag=|shope\.ee|s\.shopee|shopee\.com\.br/[^\s]*(?:af|aff)|"
                      r"mercadolivre\.com/sec|mercadolivre\.com\.br/[^\s]*(?:matt_|afiliad)|hotmart\.com|"
                      r"go\.hotmart|kiwify\.app|pay\.kiwify|eduzz\.com|monetizze|magalu\.(?:com|me)/[^\s]*(?:afil|parceiro)|"
                      r"divulgador\.magalu|tidd\.ly)")
AD_LABEL = re.compile(r"(?i)(?:#publi\b|#publicidade\b|#ad\b|\bpublicidade\b|\bconte[úu]do patrocinado\b|"
                      r"\bparceria paga\b|\bpatrocinado por\b|\bv[íi]deo patrocinado\b|\blinks? de afiliad[oa]\b|"
                      r"\bcont[ée]m (?:publicidade|links? de afiliad))")
HASHTAG = re.compile(r"(?<![\w&])#([\wÀ-ÿ]+)")
LINK = re.compile(r"https?://\S+|\b(?:wa\.me|www\.)\S+", re.I)


def fold(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def preview(text):
    lines = [l for l in text.strip().splitlines()]
    head = "\n".join(lines[:PREVIEW_LINES])
    return head if len(head) <= PREVIEW else head[:PREVIEW]


def check(text, title="", queries=(), publi=False, tags=""):
    res = []

    def add(level, key, msg):
        res.append({"nivel": level, "item": key, "msg": msg})

    pv = preview(text)
    n = len(text)
    if n > MAX_DESC:
        add("ERRO", "TAMANHO", f"{n} caracteres - o limite da descrição é {MAX_DESC}")
    else:
        add("OK", "TAMANHO", f"{n} de {MAX_DESC} caracteres")
    if re.search(r"[<>]", text):
        add("ERRO", "CARACTERE", "o YouTube não aceita < nem > na descrição")
    if not pv.strip():
        add("ERRO", "ABERTURA", "a descrição começa vazia - as duas primeiras linhas são o que aparece")
    elif LINK.match(pv.strip()):
        add("ATENÇÃO", "ABERTURA", "a descrição abre com um link - diga primeiro o que o vídeo entrega")

    # busca
    queries = [q.strip() for q in queries if q.strip()]
    if queries:
        where = fold(title + " " + pv)
        missing = [q for q in queries if not all(w in where for w in fold(q).split())]
        if missing:
            add("ATENÇÃO", "BUSCA", f"{len(queries) - len(missing)}/{len(queries)} presentes no título ou nas "
                                   f"duas primeiras linhas. Faltando: {', '.join(missing)}")
        else:
            add("OK", "BUSCA", f"os {len(queries)} termos aparecem no título ou nas duas primeiras linhas")

    # publicidade
    strong = publi or bool(AD_STRONG.search(text)) or bool(AD_LINKS.search(text))
    weak = bool(AD_WEAK.search(text))
    if strong or weak:
        if AD_LABEL.search(pv) or AD_LABEL.search(title):
            add("OK", "PUBLICIDADE", "a identificação aparece antes do \"...mais\"")
        elif AD_LABEL.search(text):
            add("ERRO", "PUBLICIDADE", "a identificação só aparece depois do \"...mais\". O guia do CONAR pede "
                                      "identificação visível sem precisar abrir a descrição")
        elif strong:
            add("ERRO", "PUBLICIDADE", "há sinal de patrocínio, permuta ou link de afiliado e nenhuma "
                                      "identificação. Ponha \"#publi\" ou \"Contém links de afiliado\" na primeira linha")
        else:
            add("ATENÇÃO", "PUBLICIDADE", "fala em parceria, cupom ou presente. Se houve acordo ou benefício, é "
                                         "publicidade: identifique na primeira linha (ou rode com --publi)")
        add("ATENÇÃO", "PUBLICIDADE", "se o vídeo mostra ou cita o produto, marque também \"Contém promoção paga\" "
                                     "nos detalhes e diga no próprio vídeo; a descrição sozinha não basta")

    # hashtags
    tags_found = HASHTAG.findall(text)
    if len(tags_found) > MAX_HASH:
        add("ERRO", "HASHTAGS", f"{len(tags_found)} hashtags - acima de {MAX_HASH} o YouTube ignora todas")
    elif len(tags_found) > 15:
        add("ATENÇÃO", "HASHTAGS", f"{len(tags_found)} hashtags - só {SHOWN_HASH} aparecem acima do título; o resto é muro")
    elif tags_found:
        add("OK", "HASHTAGS", f"{len(tags_found)}: " + " ".join("#" + t for t in tags_found[:6]))
    accented = [t for t in tags_found if fold(t) != t.lower()]
    if accented:
        add("ATENÇÃO", "HASHTAGS", "hashtag com acento é diferente da sem acento: "
                                   + ", ".join("#" + t for t in accented[:4]) + ". Escolha a que o público digita")

    # capítulos
    if from_description:
        entries = from_description(text)
        if entries:
            probs = validate(entries)
            if probs:
                add("ERRO", "CAPÍTULOS", "não vão aparecer: " + "; ".join(probs))
            else:
                add("OK", "CAPÍTULOS", f"{len(entries)} capítulos válidos")

    # tags
    if tags:
        tl = [t.strip() for t in tags.split(",") if t.strip()]
        size = len(",".join(tl))
        level = "ERRO" if size > MAX_TAGS else "OK"
        add(level, "TAGS", f"{len(tl)} tags, {size} de {MAX_TAGS} caracteres. Tag pesa pouco: use para grafia, "
                           "sigla e nome de ferramenta, e pare")

    if LINK.search(pv):
        add("OK", "LINK", "tem link antes do \"...mais\"")
    return {"previa": pv, "caracteres": n, "itens": res}


def render(r, out=sys.stdout):
    print("\n  O QUE APARECE ANTES DO \"...MAIS\"  (aproximado)", file=out)
    width = 58
    print("  +" + "-" * (width + 2) + "+", file=out)
    for line in r["previa"].splitlines() or [""]:
        for chunk in textwrap.wrap(line, width) or [""]:
            print(f"  | {chunk:<{width}} |", file=out)
    print("  +" + "-" * (width - 7) + " ...mais +\n", file=out)
    for i in r["itens"]:
        print(f"  {i['nivel']:<8} {i['item']:<12} {i['msg']}", file=out)
    print(file=out)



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
    ap = argparse.ArgumentParser(description="Revisa a descrição de um vídeo do YouTube.")
    ap.add_argument("arquivo", help="a descrição, em texto")
    ap.add_argument("--titulo", default="", help="o título do vídeo, para o teste de busca")
    ap.add_argument("--busca", default="", help="termos de busca separados por vírgula")
    ap.add_argument("--publi", action="store_true", help="o vídeo é patrocinado, permuta ou tem link de afiliado")
    ap.add_argument("--tags", default="", help="as tags, separadas por vírgula")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.arquivo):
        print(f"arquivo não encontrado: {a.arquivo}", file=sys.stderr)
        sys.exit(2)
    with open(a.arquivo, encoding="utf-8") as fh:
        text = fh.read()
    r = check(text, a.titulo, a.busca.split(","), a.publi, a.tags)
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        render(r)
    sys.exit(1 if any(i["nivel"] == "ERRO" for i in r["itens"]) else 0)


if __name__ == "__main__":
    main()
