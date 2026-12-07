#!/usr/bin/env python3
"""painel.py - uma página com todos os seus canais: como cada um está indo e o que fazer.

Junta o que as outras ferramentas já sabem de cada canal cadastrado (canais.py) e grava
uma página HTML no seu computador, para abrir no navegador:

  - nicho, tipo, @ e as faixas da nota do gancho que valem para o canal;
  - vídeos, mediana de visualizações (longos e Shorts separados), tendência, alcance ou
    conteúdo, constância e há quantos dias saiu o último vídeo;
  - os melhores e os piores vídeos pelo múltiplo do próprio canal;
  - se a nota acertou (conferir.py), os temas pedidos nos comentários e os cuidados do nicho;
  - uma linha "o que fazer agora" por canal.

Uso
  python3 painel.py                    # usa os dados já baixados de cada canal
  python3 painel.py --atualizar        # baixa os dados públicos de cada canal com @ (yt-dlp) antes
  python3 painel.py --abrir            # abre a página no navegador no fim
  python3 painel.py --saida meu-painel.html

Os dados ficam na pasta de cada canal (canal-publico.json, comentarios.json). Nada é
enviado para lugar nenhum: a página é um arquivo no seu computador.
"""

import argparse
import datetime
import html
import json
import os
import pathlib
import re
import sys
import webbrowser

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "yt-auditoria"))
sys.path.insert(0, os.path.join(HERE, "..", "yt-plano"))
import canais  # noqa: E402

PUBLICO = "canal-publico.json"
COMENTARIOS = "comentarios.json"


def br(x, casas=0):
    if x is None:
        return "-"
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mil(n):
    if n is None:
        return "-"
    if n >= 1_000_000:
        return br(n / 1_000_000, 1) + " mi"
    if n >= 1_000:
        return br(n / 1_000, 1) + " mil"
    return br(n)


# ---------------------------------------------------------------- dados de um canal

def atualizar(nome, meta):
    """Baixa os dados públicos do canal (vídeos e Shorts) para a pasta dele."""
    import resultado
    if not meta.get("arroba"):
        print(f"  {nome}: sem @ no canal.json; pulei (canais.py definir {nome} --arroba @canal)", file=sys.stderr)
        return False
    destino = os.path.join(canais.pasta(nome), PUBLICO)
    try:
        resultado.coletar(meta["arroba"], 60, destino)
        return True
    except SystemExit:
        print(f"  {nome}: o yt-dlp não conseguiu ler {meta['arroba']}", file=sys.stderr)
        return False


def voz_preenchida(pasta):
    """O voz.md que o canais.py criar copia é um modelo: só conta como preenchido se mudou."""
    try:
        with open(os.path.join(pasta, "voz.md"), encoding="utf-8") as fh, \
                open(os.path.join(HERE, "voz.md"), encoding="utf-8") as modelo:
            return fh.read().strip() != modelo.read().strip()
    except OSError:
        return False


def dados_canal(nome, hoje):
    import resultado
    meta = canais.ler_meta(nome)
    pasta = canais.pasta(nome)
    chave, nicho = canais.nicho_do_canal(nome)
    d = {"nome": nome, "meta": meta, "nicho": chave, "nicho_nome": nicho.get("nome", chave),
         "cuidados": nicho.get("cuidados", []), "faixas": canais.faixas_gancho(canal=nome),
         "tem_voz": voz_preenchida(pasta), "analise": None, "conferencia": None,
         "temas": [], "historico": 0, "pautas": [],
         "api": os.path.exists(os.path.join(pasta, "token.json"))}
    hist = os.path.join(pasta, "historico.md")
    if os.path.exists(hist):
        with open(hist, encoding="utf-8", errors="replace") as fh:
            d["historico"] = sum(1 for l in fh if l.lstrip().startswith("- 2"))
    pub = os.path.join(pasta, PUBLICO)
    if os.path.exists(pub):
        try:
            videos = resultado.ler_exportacao(pub)
            d["analise"] = resultado.analisar(videos, resultado.ler_historico(hist), hoje)
            d["videos_brutos"] = videos
            d["atualizado"] = datetime.date.fromtimestamp(os.path.getmtime(pub)).isoformat()
            if d["historico"]:
                import conferir
                linhas = conferir.cruzar(videos, resultado.ler_historico(hist), hoje)
                d["conferencia"] = conferir.conferir(linhas, d["faixas"])
        except Exception as e:                                           # um canal com erro não derruba o painel
            d["erro"] = f"não consegui ler {PUBLICO}: {e}"
    com = os.path.join(pasta, COMENTARIOS)
    if os.path.exists(com):
        try:
            import comentarios
            canal_c, cs = comentarios.ler(com)
            d["temas"] = [t for t in comentarios.analisar(canal_c, cs)["temas"] if not t["ja_feito"]][:5]
        except Exception:
            pass
    pautas = os.path.join(canais.base_dir(), "pautas", f"{chave}.json")
    if os.path.exists(pautas):
        try:
            with open(pautas, encoding="utf-8") as fh:
                p = json.load(fh)
            if (hoje - datetime.date.fromisoformat(p["data"])).days <= 14:       # pauta velha não é pauta
                d["pautas"] = p.get("videos", [])[:5]
                d["pautas_data"] = p["data"]
        except (OSError, ValueError, KeyError):
            pass
    # estudo do nicho e melhor horário (nicho.py), se feitos nos últimos 60 dias
    arq = re.sub(r"[^a-z0-9]+", "-", canais._dobrar(meta.get("assunto") if chave == "outro" and meta.get("assunto")
                                                     else chave)).strip("-")[:60]
    for chave_d, sufixo in (("estudo", ""), ("horarios", "-horarios")):
        caminho = os.path.join(canais.base_dir(), "estudos", f"{arq}{sufixo}.json")
        try:
            with open(caminho, encoding="utf-8") as fh:
                x = json.load(fh)
            idade = (hoje - datetime.date.fromtimestamp(os.path.getmtime(caminho))).days
            if idade <= 60:
                d[chave_d] = x
        except (OSError, ValueError):
            pass
    d["acao"] = o_que_fazer(d, hoje)
    return d


def o_que_fazer(d, hoje):
    """Uma linha: a coisa mais importante a fazer neste canal agora."""
    a = d["analise"]
    if not d["meta"].get("nicho"):
        return f"Defina o nicho: canais.py definir {d['nome']} --nicho \"assunto\""
    if not d["tem_voz"]:
        return "Preencha o voz.md do canal (ou mande três vídeos e peça para escrever)."
    if not a:
        return ("Publique o primeiro vídeo e rode painel.py --atualizar." if d["meta"].get("arroba")
                else f"Grave o @ do canal: canais.py definir {d['nome']} --arroba @canal")
    if a["videos"] < 6:
        return f"São {a['videos']} vídeo(s): mantenha o ritmo; conclusão só a partir de 6."
    c = a.get("constancia") or {}
    if c.get("atrasado"):
        return f"Atrasado: o último vídeo saiu há {c['dias_desde_o_ultimo']} dias. Publique antes de mexer em mais nada."
    alc = (a.get("alcance") or {}).get("longo") or (a.get("alcance") or {}).get("short")
    ten = (a.get("tendencia") or {}).get("longo") or (a.get("tendencia") or {}).get("short")
    if ten and ten["leitura"] == "CAINDO" and alc and alc["leitura"] == "ALCANCE":
        return "Caindo, e quem chega gosta: troque a embalagem (título e thumbnail). Ver /yt-titulo e thumb.py."
    if ten and ten["leitura"] == "CAINDO":
        return "Caindo: rode a auditoria (/yt-auditoria) antes do próximo vídeo."
    if d["temas"]:
        return f"O público pede {d['temas'][0]['tema']}: considere para o próximo vídeo."
    return "Siga o plano da semana (/yt-plano) e confira a nota aos 7 e 28 dias (conferir.py)."


# ---------------------------------------------------------------- HTML

CSS = """
:root{--bg:#f6f5f2;--card:#fff;--tx:#1d1d1f;--mut:#6b6b70;--lin:#e4e2dd;--ac:#c4302b;--ok:#2f7d4a;--av:#b26b00}
@media (prefers-color-scheme:dark){:root{--bg:#141415;--card:#1e1e20;--tx:#eceae6;--mut:#9a9aa0;--lin:#2d2d30;--ac:#ff5a4f;--ok:#5cc184;--av:#f0a64a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1100px;margin:0 auto;padding:24px 16px 48px}h1{font-size:26px;margin:0 0 4px}.mut{color:var(--mut)}
.grade{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:14px 0}
.card{background:var(--card);border:1px solid var(--lin);border-radius:14px;padding:18px;margin:18px 0}
.topo{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:baseline}.topo h2{margin:0;font-size:21px}
.tag{font-size:12px;border:1px solid var(--lin);border-radius:99px;padding:2px 9px;color:var(--mut)}
.kpi{border:1px solid var(--lin);border-radius:10px;padding:10px 12px}.kpi b{display:block;font-size:20px}
.kpi>span{font-size:12px;color:var(--mut)}.acao{border-left:4px solid var(--ac);padding:8px 12px;margin:12px 0;background:color-mix(in srgb,var(--ac) 8%,transparent);border-radius:6px}
.bom{color:var(--ok)}.ruim{color:var(--ac)}.aviso{color:var(--av)}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:5px 6px;border-bottom:1px solid var(--lin);text-align:left;vertical-align:top}
th{font-weight:600;color:var(--mut);font-size:12px}td.n{text-align:right;white-space:nowrap}
details{margin-top:10px}summary{cursor:pointer;color:var(--mut)}svg{display:block;width:100%;height:60px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media (max-width:720px){.cols{grid-template-columns:1fr}}
"""


def e(t):
    """Escapa todo dado de canal antes de ir para o HTML: nome, @, título de
    vídeo, tema, cuidado e ação passam por aqui — nada que veio de um canal
    (ou de um título dele) entra cru na página. É o que impede um título com
    <script> de virar código no painel."""
    return html.escape(str(t if t is not None else ""))


def leitura_cls(x):
    return {"ALCANCE": "aviso", "CONTEÚDO": "ruim", "CAINDO": "ruim", "SUBINDO": "bom", "ESTÁVEL": "",
            "AJUDA": "bom", "NÃO AJUDA": "ruim", "AJUDA POUCO": "aviso"}.get(x, "")


def faisca(videos):
    """Barras de visualizações por data (longos), em SVG puro."""
    vs = sorted((v for v in videos if v.get("data") and v.get("formato") == "longo"), key=lambda v: v["data"])[-30:]
    if len(vs) < 2:
        return ""
    m = max(v["views"] for v in vs) or 1
    w = 100 / len(vs)
    barras = "".join(f'<rect x="{i * w + w * 0.1:.2f}" y="{60 - 58 * v["views"] / m:.2f}" width="{w * 0.8:.2f}" '
                     f'height="{58 * v["views"] / m:.2f}" rx="1" fill="currentColor"><title>{e(v["titulo"])}: '
                     f'{mil(v["views"])}</title></rect>' for i, v in enumerate(vs))
    return f'<svg viewBox="0 0 100 60" preserveAspectRatio="none" class="mut" aria-label="views por vídeo">{barras}</svg>'


def bloco(d):
    m, a = d["meta"], d["analise"]
    out = [f'<section class="card"><div class="topo"><h2>{e(d["nome"])}</h2>',
           f'<span class="mut">{e(m.get("arroba", ""))}</span><span class="tag">{e(d["nicho_nome"])}</span>'
           + ('<span class="tag">API ligada</span>' if d.get("api") else ""),
           f'<span class="tag">{e(m.get("tipo", ""))}</span>']
    if d.get("atualizado"):
        out.append(f'<span class="mut" style="margin-left:auto;font-size:12px">dados de {e(d["atualizado"])}</span>')
    out.append(f'</div><div class="acao"><b>O que fazer agora:</b> {e(d["acao"])}</div>')
    if d.get("erro"):
        out.append(f'<p class="ruim">{e(d["erro"])}</p>')
    if a:
        c = a.get("constancia") or {}
        fmts = a.get("formatos", {})
        kpis = [("vídeos", br(a["videos"])),
                ("mediana longos", mil((fmts.get("longo") or {}).get("mediana_views"))),
                ("mediana Shorts", mil((fmts.get("short") or {}).get("mediana_views"))),
                ("último vídeo", f"há {c['dias_desde_o_ultimo']} d" if c else "-"),
                ("ritmo", f"1 a cada {br(c.get('intervalo_tipico'))} d" if c else "-")]
        for chave, rot in (("tendencia", "tendência"), ("alcance", "alcance ou conteúdo")):
            x = (a.get(chave) or {}).get("longo") or (a.get(chave) or {}).get("short")
            kpis.append((rot, f'<span class="{leitura_cls(x["leitura"])}">{e(x["leitura"])}</span>' if x else "-"))
        cf = d.get("conferencia")
        if cf and cf["nota_gancho"]["correlacao"] is not None:
            kpis.append(("a nota ajuda?", f'<span class="{leitura_cls(cf["nota_gancho"]["leitura"])}">'
                                          f'{e(cf["nota_gancho"]["leitura"])}</span>'))
        out.append('<div class="grade">' + "".join(f'<div class="kpi"><b>{v}</b><span>{e(k)}</span></div>'
                                                    for k, v in kpis) + "</div>")
        out.append(faisca(d.get("videos_brutos", [])))
        rk = a.get("ranking", [])
        if rk:
            def tab(titulo, vs):
                linhas = "".join(f'<tr><td>{e(v["titulo"])}</td><td class="n">{mil(v["views"])}</td>'
                                 f'<td class="n">{br(v["multiplo"], 2)}x</td></tr>' for v in vs)
                return f'<div><h3>{titulo}</h3><table><tr><th>vídeo</th><th>views</th><th>múltiplo</th></tr>{linhas}</table></div>'
            out.append('<div class="cols">' + tab("Melhores", rk[:3]) + tab("Piores", rk[-3:][::-1]) + "</div>")
        if a.get("avisos"):
            out.append("".join(f'<p class="aviso">{e(x)}</p>' for x in a["avisos"]))
    else:
        out.append('<p class="mut">Ainda sem dados. Com o @ gravado, rode <code>painel.py --atualizar</code>.</p>')
    if d.get("pautas"):
        out.append(f'<h3>Explodiram no nicho <span class="mut" style="font-weight:400">'
                   f'(pautas.py, {e(d.get("pautas_data"))})</span></h3><table><tr><th>vídeo</th><th>canal</th>'
                   '<th>múltiplo</th></tr>' + "".join(
                       f'<tr><td>{e(p["titulo"])}</td><td>{e(p["canal"])}</td><td class="n">{br(p["multiplo"], 1)}x</td></tr>'
                       for p in d["pautas"]) + "</table>")
    est = (d.get("estudo") or {}).get("principal")
    if est:
        subs = [m for m in d["estudo"].get("subnichos", [])][:3]
        out.append(f'<h3>Nicho <span class="mut" style="font-weight:400">(nicho.py estudo, {e(d["estudo"].get("data"))})</span></h3>'
                   f'<p>Demanda {e(est.get("demanda_nivel"))}, concorrência {e(est.get("concorrencia"))}. {e(est.get("veredito", ""))}.</p>'
                   + ("<p class=\"mut\">Melhores sub-nichos agora: " + e("; ".join(
                       f'{m["nome"]} (demanda {m.get("demanda_nivel")}, concorrência {m.get("concorrencia")})' for m in subs)) + "</p>"
                      if subs else ""))
    hor = (d.get("horarios") or {}).get("sugestao")
    if hor:
        out.append(f'<p><b>Publicar:</b> {e(hor["dia"])}, perto das {e(hor["hora"])} (horário de Brasília)'
                   + (f'; com menos disputa: {e(hor["dia_com_menos_disputa"])}' if hor.get("dia_com_menos_disputa") else "")
                   + ' <span class="mut">(nicho.py horarios)</span></p>')
    if d["temas"]:
        out.append("<h3>Temas pedidos nos comentários</h3><ul>" + "".join(
            f'<li>{e(t["tema"])} <span class="mut">({t["pedidos"]} pedido(s))</span></li>' for t in d["temas"]) + "</ul>")
    f = d["faixas"]
    out.append(f'<p class="mut">Nota do gancho: OK a partir de {f["ok"]}, FORTE a partir de {f["forte"]} ({e(f["origem"])}).'
               f' Histórico: {d["historico"]} vídeo(s) registrado(s).</p>')
    if d["cuidados"]:
        out.append("<details><summary>Cuidados do nicho</summary><ul>" +
                   "".join(f"<li>{e(c)}</li>" for c in d["cuidados"]) + "</ul></details>")
    out.append("</section>")
    return "".join(out)


def pagina(dados, hoje):
    corpo = "".join(bloco(d) for d in dados) or '<p>Nenhum canal cadastrado. Crie com <code>canais.py criar</code>.</p>'
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>Painel dos canais</title>'
            f'<style>{CSS}</style></head><body><main><h1>Painel dos canais</h1>'
            f'<p class="mut">{len(dados)} canal(is) · gerado em {hoje.strftime("%d/%m/%Y")} pelo youtube-agent-skill-br</p>'
            f'{corpo}</main></body></html>')


def resumo_json(d):
    """O que um app precisa para desenhar o cartão do canal (o painel.html sem o HTML)."""
    a = d["analise"] or {}
    const = a.get("constancia") or {}
    topo = [{"titulo": v.get("titulo"), "multiplo": v.get("multiplo"), "formato": v.get("formato")}
            for v in (a.get("ranking") or [])[:3]]
    return {"canal": d["nome"], "arroba": d["meta"].get("arroba", ""), "tipo": d["meta"].get("tipo", ""),
            "nicho": d["nicho"], "nicho_nome": d["nicho_nome"], "acao": d["acao"],
            "api": d.get("api", False), "voz_preenchida": d["tem_voz"], "historico": d["historico"],
            "atualizado": d.get("atualizado"), "videos": a.get("videos"),
            "dias_desde_o_ultimo": const.get("dias_desde_o_ultimo"), "atrasado": const.get("atrasado"),
            "melhores": topo, "temas_pedidos": [t.get("tema") for t in d["temas"]],
            "pautas": [p.get("titulo") for p in d["pautas"]],
            "concorrencia": ((d.get("estudo") or {}).get("principal") or {}).get("concorrencia"),
            "demanda": ((d.get("estudo") or {}).get("principal") or {}).get("demanda_nivel"),
            "subnichos": [{"nome": m["nome"], "demanda": m.get("demanda_nivel"), "concorrencia": m.get("concorrencia"),
                           "veredito": m.get("veredito")} for m in (d.get("estudo") or {}).get("subnichos", [])],
            "publicar": (d.get("horarios") or {}).get("sugestao"), "erro": d.get("erro")}


def main():
    ap = argparse.ArgumentParser(description="Uma página com todos os seus canais.")
    ap.add_argument("--atualizar", action="store_true", help="baixa os dados públicos de cada canal antes (yt-dlp)")
    ap.add_argument("--abrir", action="store_true", help="abre a página no navegador no fim")
    ap.add_argument("--saida", help="onde gravar (padrão: painel.html na pasta dos canais)")
    ap.add_argument("--json", action="store_true", help="imprime o resumo em JSON em vez de gravar a página")
    a = ap.parse_args()
    canais.avisar_revisao()
    hoje = canais.hoje()
    nomes = canais.todos()
    if a.atualizar:
        for n in nomes:
            atualizar(n, canais.ler_meta(n))
    dados = [dados_canal(n, hoje) for n in nomes]
    if a.json:
        print(json.dumps([resumo_json(d) for d in dados], ensure_ascii=False, indent=1))
        return
    saida = a.saida or os.path.join(canais.base_dir(), "painel.html")
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, "w", encoding="utf-8") as fh:
        fh.write(pagina(dados, hoje))
    for d in dados:
        print(f"  {d['nome']:<20} {d['nicho']:<22} {d['acao']}")
    print(f"\n  painel gravado em {saida}")
    if a.abrir:
        webbrowser.open(pathlib.Path(saida).resolve().as_uri())        # file:///C:/... certo também no Windows


if __name__ == "__main__":
    main()
