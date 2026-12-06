#!/usr/bin/env python3
"""conferir.py - a nota que o pacote deu antes de publicar contra o resultado depois.

O /yt-roteiro e o /yt-titulo dão nota ao gancho e ao título antes da gravação. Esta
ferramenta fecha o ciclo: aos 7 e aos 28 dias de cada vídeo, cruza a nota gravada no
historico.md com as visualizações (exportação do Studio ou dados públicos) e diz se a
nota acertou NESTE canal. Com vídeos suficientes, grava faixas de gancho próprias do
canal, que passam a valer no gancho.py --canal e no batidas.py --canal.

Uso
  python3 conferir.py "Dados da tabela.csv" --canal lia             # ou o .zip, ou canal-publico.json
  python3 conferir.py canal-publico.json --canal lia --gravar-faixas
  python3 conferir.py exportacao.csv --historico historico.md         # sem canal cadastrado

O historico.md precisa ter, em cada linha, a nota do gancho e (se houver) a do título:
  - 2026-12-01 | gancho: o-erro | nota_gancho: 48 | título: ... | nota_titulo: 76 | id: abc123XYZ_0

Como ler
  ACERTOU      gancho FORTE ou OK e vídeo acima da mediana do canal, ou FRACO e abaixo
  ERROU        o contrário
  AGUARDE      menos de 7 dias: ainda subindo, fica de fora
  CORRELAÇÃO   de -1 a 1 (Spearman): quanto a ordem das notas segue a ordem dos resultados.
               Acima de 0,3 a nota ajuda a escolher neste canal; perto de 0, não ajuda.
               Com menos de 8 vídeos é só um indício.

Vídeo mais novo tem menos views só por ser novo. A conferência usa só vídeos com 7 dias
ou mais e compara cada um com a mediana do canal: um vídeo de 8 dias perto de um de 300
ainda sai em desvantagem. A conferência dos 28 dias é a que vale.
"""

import argparse
import datetime
import json
import os
import statistics
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "yt-canais"))
sys.path.insert(0, os.path.join(HERE, "..", "yt-roteiro"))
import resultado  # noqa: E402
import canais  # noqa: E402
from calibrar import auc  # noqa: E402

PRIMEIRA, FINAL = 7, 28
MIN_INDICIO, MIN_FAIXAS = 8, 12


def numero(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def spearman(xs, ys):
    """Correlação de postos (empates com posto médio). None com menos de 3 pares."""
    if len(xs) < 3:
        return None

    def postos(v):
        ordem = sorted(range(len(v)), key=lambda i: v[i])
        p = [0.0] * len(v)
        i = 0
        while i < len(ordem):
            j = i
            while j + 1 < len(ordem) and v[ordem[j + 1]] == v[ordem[i]]:
                j += 1
            for k in range(i, j + 1):
                p[ordem[k]] = (i + j) / 2 + 1
            i = j + 1
        return p

    px, py = postos(xs), postos(ys)
    mx, my = statistics.fmean(px), statistics.fmean(py)
    num = sum((a - mx) * (b - my) for a, b in zip(px, py))
    den = (sum((a - mx) ** 2 for a in px) * sum((b - my) ** 2 for b in py)) ** 0.5
    return round(num / den, 2) if den else None


def formato(v):
    d = v.get("duracao")
    return "short" if d is not None and d <= resultado.SHORT_MAX else "longo"


def faixa(nota, f):
    return "FORTE" if nota >= f["forte"] else "OK" if nota >= f["ok"] else "FRACO"


def cruzar(videos, historico, hoje):
    """Junta cada linha do histórico ao vídeo (pelo id, senão pelo título) e calcula idade e múltiplo."""
    por_titulo, por_id = historico
    for v in videos:
        v["data_pub"] = resultado.data(v.get("publicado"))
    maduros = [v for v in videos if v["data_pub"] and (hoje - v["data_pub"]).days >= PRIMEIRA]
    mediana = {}
    for v in maduros:
        mediana.setdefault(formato(v), []).append(v["views"])
    mediana = {k: statistics.median(x) for k, x in mediana.items() if x}
    linhas, vistos = [], set()
    regs = list(por_id.values()) + [r for r in por_titulo.values() if not r.get("id")]
    for reg in regs:
        chave = reg.get("id") or reg.get("titulo")
        if chave in vistos:
            continue
        vistos.add(chave)
        v = None
        if reg.get("id"):
            v = next((x for x in videos if x.get("id") == reg["id"]), None)
        if v is None and reg.get("titulo"):
            v = next((x for x in videos if resultado.fold(x["titulo"]) == resultado.fold(reg["titulo"])), None)
        d = (v or {}).get("data_pub") or resultado.data(reg.get("data"))
        idade = (hoje - d).days if d else None
        fmt = formato(v) if v else None
        mult = round(v["views"] / mediana[fmt], 2) if v and idade is not None and idade >= PRIMEIRA and mediana.get(fmt) else None
        linhas.append({"titulo": (v or {}).get("titulo") or reg.get("titulo") or reg.get("primeira", "?"),
                       "id": reg.get("id"), "achado": v is not None, "idade": idade,
                       "etapa": (None if idade is None else "aguarde" if idade < PRIMEIRA
                                 else "7 dias" if idade < FINAL else "28 dias"),
                       "views": (v or {}).get("views"), "multiplo": mult,
                       "nota_gancho": numero(reg.get("nota_gancho")), "nota_titulo": numero(reg.get("nota_titulo")),
                       "gancho": reg.get("gancho")})
    return linhas


def conferir(linhas, f):
    for l in linhas:
        l["faixa"] = faixa(l["nota_gancho"], f) if l["nota_gancho"] is not None else None
        l["acertou"] = (None if l["faixa"] is None or l["multiplo"] is None
                        else (l["faixa"] != "FRACO") == (l["multiplo"] >= 1))
    out = {}
    for chave in ("nota_gancho", "nota_titulo"):
        par = [(l[chave], l["multiplo"]) for l in linhas if l[chave] is not None and l["multiplo"] is not None]
        rho = spearman([p[0] for p in par], [p[1] for p in par])
        out[chave] = {"videos": len(par), "correlacao": rho,
                      "leitura": (None if rho is None else "AJUDA" if rho >= 0.3 else "NÃO AJUDA" if rho <= 0.1
                                  else "AJUDA POUCO"),
                      "so_indicio": len(par) < MIN_INDICIO}
    conferidos = [l for l in linhas if l["acertou"] is not None]
    out["acertos"] = sum(l["acertou"] for l in conferidos)
    out["conferidos"] = len(conferidos)
    return out


def faixas_proprias(linhas):
    """OK = o corte que melhor separa vídeo acima de vídeo abaixo da mediana (Youden);
    FORTE = a mediana da nota no terço de cima. Só com 12 vídeos e AUC de 0,6 ou mais."""
    par = [(l["nota_gancho"], l["multiplo"]) for l in linhas if l["nota_gancho"] is not None and l["multiplo"] is not None]
    if len(par) < MIN_FAIXAS:
        return None, f"são {len(par)} vídeo(s) com nota e resultado; precisa de {MIN_FAIXAS}"
    acima = [n for n, m in par if m >= 1]
    abaixo = [n for n, m in par if m < 1]
    if not acima or not abaixo:
        return None, "todos ficaram do mesmo lado da mediana"
    a = auc(acima, abaixo)
    if a < 0.6:
        return None, f"a nota quase não separa os vídeos bons dos fracos neste canal (AUC {a:.2f}); não gravei"

    def youden(c):
        return sum(n >= c for n in acima) / len(acima) - sum(n >= c for n in abaixo) / len(abaixo)

    ok = max(range(0, 101), key=lambda c: (youden(c), -c))
    topo = sorted(par, key=lambda p: -p[1])[:max(3, len(par) // 3)]
    forte = max(ok + 5, round(statistics.median(n for n, _ in topo)))
    return {"ok": ok, "forte": forte, "videos": len(par), "auc": round(a, 3),
            "medido_em": datetime.date.today().isoformat()}, None


def arquivo_faixas(nome):
    return os.path.join(canais.pasta(nome), "faixas.json")


def br(x, casas=2):
    return "-" if x is None else f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render(linhas, r, f, out=sys.stdout):
    print(f"\n  CONFERÊNCIA  ·  faixas OK {f['ok']}, FORTE {f['forte']} ({f['origem']})", file=out)
    print(f"\n    {'idade':>5}  {'etapa':<8} {'gancho':>6} {'faixa':<6} {'título':>6} {'múltiplo':>8}  resultado   vídeo",
          file=out)
    for l in sorted(linhas, key=lambda l: (l["idade"] is None, -(l["idade"] or 0))):
        res = ("ACERTOU" if l["acertou"] else "ERROU") if l["acertou"] is not None else (
            "AGUARDE" if l["etapa"] == "aguarde" else "sem nota" if l["nota_gancho"] is None and l["multiplo"] is not None
            else "não achei" if not l["achado"] else "-")
        idade = "-" if l["idade"] is None else f"{l['idade']}d"
        print(f"    {idade:>5}  {(l['etapa'] or '-'):<8} {br(l['nota_gancho'], 0):>6} {(l['faixa'] or '-'):<6} "
              f"{br(l['nota_titulo'], 0):>6} {br(l['multiplo']):>8}  {res:<10}  {l['titulo'][:50]}", file=out)
    print(file=out)
    if r["conferidos"]:
        print(f"    A faixa do gancho acertou {r['acertos']} de {r['conferidos']} vídeo(s) conferidos.", file=out)
    for chave, nome in (("nota_gancho", "nota do gancho"), ("nota_titulo", "nota do título")):
        x = r[chave]
        if x["correlacao"] is None:
            continue
        aviso = f"  (só {x['videos']} vídeo(s): é indício, não conclusão)" if x["so_indicio"] else ""
        print(f"    {nome}: correlação {br(x['correlacao'])} com o resultado em {x['videos']} vídeo(s) -> "
              f"{x['leitura']}{aviso}", file=out)
    sem_nota = sum(1 for l in linhas if l["nota_gancho"] is None)
    sem_id = sum(1 for l in linhas if not l["id"])
    nao_achados = sum(1 for l in linhas if not l["achado"])
    if sem_nota:
        print(f"    {sem_nota} linha(s) do histórico sem nota_gancho: grave a nota no \"publica\" (ver /yt-roteiro).",
              file=out)
    if sem_id:
        print(f"    {sem_id} linha(s) sem id: com o id, o cruzamento não depende do título ficar igual.", file=out)
    if nao_achados:
        print(f"    {nao_achados} linha(s) do histórico não estão nos dados: exporte um período maior.", file=out)


def main():
    ap = argparse.ArgumentParser(description="A nota de antes contra o resultado de depois.")
    ap.add_argument("dados", help="exportação do Studio (.csv ou .zip) ou o JSON do resultado.py --coletar")
    ap.add_argument("--canal", help="canal cadastrado: lê o historico.md e as faixas dele")
    ap.add_argument("--historico", help="historico.md, se não usar --canal")
    ap.add_argument("--gravar-faixas", action="store_true",
                    help=f"com --canal e {MIN_FAIXAS}+ vídeos conferidos, grava faixas de gancho próprias do canal")
    ap.add_argument("--hoje", help=argparse.SUPPRESS)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    hoje = datetime.date.fromisoformat(a.hoje) if a.hoje else canais.hoje()
    nome = None
    hist = a.historico
    if a.canal:
        nome = canais.resolver(a.canal)
        if not nome:
            sys.exit(f"canal {a.canal} não encontrado. Existentes: {', '.join(canais.todos()) or 'nenhum'}")
        hist = hist or os.path.join(canais.pasta(nome), "historico.md")
    if not hist or not os.path.exists(hist):
        sys.exit("sem historico.md: use --canal ou --historico")
    try:
        videos = resultado.ler_exportacao(a.dados)
    except (OSError, ValueError) as e:
        sys.exit(f"não consegui ler {a.dados}: {e}")
    f = canais.faixas_gancho(canal=nome) if nome else canais.faixas_gancho()
    linhas = cruzar(videos, resultado.ler_historico(hist), hoje)
    r = conferir(linhas, f)
    if a.json:
        print(json.dumps({"faixas": f, "videos": linhas, "resumo": r}, ensure_ascii=False, indent=1, default=str))
    else:
        render(linhas, r, f)
    if a.gravar_faixas:
        if not nome:
            sys.exit("--gravar-faixas precisa do --canal")
        novas, motivo = faixas_proprias(linhas)
        if not novas:
            print(f"\n  não gravei as faixas: {motivo}.", file=sys.stderr)
            sys.exit(1)
        with open(arquivo_faixas(nome), "w", encoding="utf-8") as fh:
            json.dump(novas, fh, ensure_ascii=False, indent=1)
        print(f"\n  faixas do canal gravadas: OK {novas['ok']}, FORTE {novas['forte']} ({novas['videos']} vídeos, "
              f"AUC {novas['auc']}). O gancho.py --canal {nome} passa a usar.", file=sys.stderr)


if __name__ == "__main__":
    main()
