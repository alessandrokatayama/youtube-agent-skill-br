#!/usr/bin/env python3
"""responder.py - separa os comentários de um vídeo nas cinco pilhas do /yt-resposta.

O /yt-resposta manda separar antes de escrever qualquer coisa; este script faz
a separação de verdade, com as mesmas regras do comentarios.py (que já separa
temas, perguntas, correções e golpes), mais elogio e isca/ataque, que são
heurísticas de palavras — e o script diz isso.

As cinco pilhas, na ordem em que um comentário cai (a primeira que bate ganha):

  1. PERGUNTAS   pergunta ou pedido ("faz sobre X"): responda; são a pauta do próximo vídeo.
  2. CORREÇÕES   "na verdade foi em 1755": se a pessoa está certa, diga isso e agradeça.
  3. ELOGIOS     "adorei", "parabéns": responda alguns, curto, com algo específico.
  4. ISCA/ATAQUE "me segue", "clica no link", ofensa: não responda.
  5. GOLPE/SPAM  link de prêmio, WhatsApp, perfil que se passa pelo canal: remova e denuncie.

O que não cai em nenhuma pilha vai para OUTROS e é contado à parte, sem fingir
que foi classificado. Comentário do próprio canal e resposta a outro comentário
não entram nas pilhas (o comentarios.py já faz isso).

Uso
  python3 responder.py comentarios.txt [--canal lia] [--json]
  python3 responder.py comentarios.json --canal lia     # o .json do yt-dlp, como o comentarios.py lê

Saída: quantos há em cada pilha, os mais curtidos de cada uma e qual UM comentário
fixar (a pergunta que mais gente também tem). Nada aqui publica: a saída é um
bloco para copiar.
"""

import argparse
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-plano"))
import comentarios  # noqa: E402

PILHAS = ("perguntas", "correcoes", "elogios", "isca_ataque", "golpes")
ROTULOS = {"perguntas": "PERGUNTAS", "correcoes": "CORREÇÕES", "elogios": "ELOGIOS",
           "isca_ataque": "ISCA E ATAQUE", "golpes": "GOLPE E SPAM", "outros": "OUTROS"}

ELOGIO = re.compile(r"\b(?:adorei|amei|parab[ée]ns|incr[íi]vel|maravilhoso|maravilhosa|"
                    r"[óo]timo|[óo]tima|perfeito|perfeita|sensacional|excelente|lindo|linda|"
                    r"arrasou|arrasaram|show|muito bom|muito boa|gostei muito|melhor canal|"
                    r"obrigad[oa]|valeu demais|que aula|que v[íi]deo)\b", re.I)
ISCA = re.compile(r"\b(?:me segue|segue l[áa]|se inscreve no meu|inscreva-se no meu|"
                  r"clica no link|clique aqui|ganhe dinheiro|renda extra|trabalhe em casa|"
                  r"idiota|burro|imbecil|lixo de (?:v[íi]deo|canal)|horr[íi]vel|vergonha|"
                  r"rid[íi]culo|odeio|pior canal|voc[êe] [ée] um lixo|cala a boca)\b", re.I)


def classificar(c, canal=""):
    """A pilha de um comentário (dict do comentarios.ler). Devolve (pilha, motivo)."""
    texto = c["texto"]
    if comentarios.GOLPE.search(texto) or comentarios.se_passa_pelo_canal(c, canal):
        return "golpes", "golpe ou perfil que se passa pelo canal"
    if comentarios.CORRECAO.search(texto):
        return "correcoes", "correção de fato"
    if comentarios.PERGUNTA.search(texto) or comentarios.PEDIDO.search(texto):
        return "perguntas", "pergunta" if comentarios.PERGUNTA.search(texto) else "pedido de tema"
    if ELOGIO.search(texto):
        return "elogios", "elogio"
    if ISCA.search(texto):
        return "isca_ataque", "isca ou ataque"
    return "outros", "não caiu em nenhuma pilha"


def separar(canal, coms):
    """Separa os comentários nas cinco pilhas. Devolve {pilha: [comentário com motivo]}."""
    raiz = [c for c in coms if not c["do_canal"]]
    pilhas = {p: [] for p in PILHAS + ("outros",)}
    for c in raiz:
        if c["resposta"]:
            continue
        p, motivo = classificar(c, canal)
        pilhas[p].append(dict(c, pilha=p, motivo=motivo))
    return {"canal": canal, "total": len(coms), "do_canal": len(coms) - len(raiz),
            "pilhas": pilhas}


def fixar(a):
    """Qual UM comentário fixar: a pergunta que mais gente também tem.

    Agrupa as perguntas pelas palavras em comum (o mesmo agrupar do
    comentarios.py): o grupo com mais repetições ganha; dentro dele, o mais
    curtido. Sem pergunta, não há o que fixar."""
    grupos = comentarios.agrupar([dict(c, texto=c["texto"]) for c in a["pilhas"]["perguntas"]])
    if not grupos:
        return None
    g = grupos[0]
    return {"texto": g["exemplo"], "vezes": g["vezes"], "curtidas": g["curtidas"]}


def para_json(a):
    fx = fixar(a)
    return {"canal": a["canal"], "total": a["total"], "do_canal": a["do_canal"],
            "contagem": {p: len(a["pilhas"][p]) for p in PILHAS + ("outros",)},
            "fixar": fx,
            "pilhas": {p: [{"texto": c["texto"], "autor": c["autor"], "curtidas": c["curtidas"],
                            "video": c["video"], "motivo": c["motivo"]}
                       for c in sorted(a["pilhas"][p], key=lambda c: -c["curtidas"])[:10]]
                       for p in PILHAS + ("outros",)}}


def render(a, out=sys.stdout):
    print(f"\n  COMENTÁRIOS SEPARADOS  ·  {a['total']} lido(s)"
          + (f"  ·  canal {a['canal']}" if a["canal"] else ""), file=out)
    for p in PILHAS + ("outros",):
        itens = sorted(a["pilhas"][p], key=lambda c: -c["curtidas"])
        print(f"\n  {ROTULOS[p]}  ·  {len(itens)}", file=out)
        acao = {"perguntas": "responda", "correcoes": "confira e, se estiver certa, agradeça",
                "elogios": "responda alguns, curto", "isca_ataque": "não responda",
                "golpes": "remova e denuncie", "outros": "sem pilha: leia antes de responder"}[p]
        print(f"    ({acao})", file=out)
        for c in itens[:5]:
            print(f"    [{c['curtidas']}] {c['texto'][:110]}"
                  + (f"  — {c['autor']}" if c["autor"] else ""), file=out)
    fx = fixar(a)
    if fx:
        print(f"\n  FIXAR  ·  {fx['vezes']} vez(es), {fx['curtidas']} curtida(s): {fx['texto'][:120]}", file=out)
        print("    (a pergunta que mais gente também tem, não a mais simpática)", file=out)
    else:
        print("\n  FIXAR  ·  nenhuma pergunta para fixar.", file=out)
    print("\n  Nada aqui publica: copie o bloco, responda na voz do canal e termine com "
          "\"publica assim, ou muda?\"", file=out)


def main():
    ap = argparse.ArgumentParser(description="Separa os comentários nas cinco pilhas do /yt-resposta.")
    ap.add_argument("arquivo", help="comentários: .txt (um por linha), .csv ou .json do yt-dlp")
    ap.add_argument("--canal", default="", help="nome do canal (para achar perfil que se passa por ele)")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    a = ap.parse_args()
    canal, coms = comentarios.ler(a.arquivo)
    if a.canal:
        canal = a.canal
    if not coms:
        ap.error("nenhum comentário lido.")
    r = separar(canal, coms)
    if a.json:
        print(json.dumps(para_json(r), ensure_ascii=False, indent=1))
    else:
        render(r)


if __name__ == "__main__":
    main()
