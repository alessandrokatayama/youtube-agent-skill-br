#!/usr/bin/env python3
"""
canais.py - gerencia os canais do YouTube do pacote: uma pasta por canal, com
voz, swipe file, histórico e plano separados, e um canal ativo.

Estrutura (a base pode ser trocada com a variável YT_BR_DIR):

    ~/.claude/youtube-br/
        ativo                     nome do canal em uso
        canais/
            lia/
                canal.json        @, tipo, nicho, skill de persona, fuso, ppm
                voz.md            como este canal fala na câmera
                swipe.md          escrito pelo /yt-viral
                historico.md      escrito pelo /yt-roteiro, /yt-titulo, /yt-resposta...
                plano.md          escrito pelo /yt-plano
            cozinha-da-bia/
                ...

Nenhum arquivo é apagado por este script. "remover" não existe de propósito:
para tirar um canal, apague a pasta você mesmo.

Uso
  python3 canais.py listar
  python3 canais.py criar lia --arroba @liaexplica --tipo persona --persona lia-persona --nicho tecnologia
  python3 canais.py criar cozinha-da-bia --nicho "receitas de bolo"   # acha o nicho pelo assunto
  python3 canais.py definir lia --nicho educacao      # muda o nicho (ou --ppm, --fuso, --persona, --tipo)
  python3 canais.py nichos                 # os nichos conhecidos
  python3 canais.py nicho                  # os cuidados do nicho do canal ativo (ou: nicho lia)
  python3 canais.py usar lia
  python3 canais.py ativo                  # nome e pasta do canal em uso
  python3 canais.py pasta cozinha-da-bia   # só a pasta, para usar em outro comando
  python3 canais.py importar lia           # copia o voice.md do pacote original em inglês
  python3 canais.py listar --json
"""

import argparse
import json
import os
import re
import shutil
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "voz.md")
FILES = ("voz.md", "swipe.md", "historico.md", "plano.md")
NICHOS = os.path.join(HERE, "nichos.json")
TIPOS = ("pessoal", "marca", "tematico", "persona")
TIPO_ANTIGO = {"nicho": "tematico"}       # nome usado até a versão 1.1
ORIGINAL_VOICE = os.path.join("~", ".claude", "youtube", "voice.md")


def base_dir():
    """A pasta dos canais. YT_BR_DIR precisa ser um caminho absoluto: um valor
    relativo (ou vazio) cairia num lugar que depende de onde o comando rodou,
    então volta o padrão com aviso em vez de escrever no lugar errado."""
    v = os.environ.get("YT_BR_DIR", "~/.claude/youtube-br")
    base = os.path.expanduser(v)
    if not base or not os.path.isabs(base):
        print(f"YT_BR_DIR inválido ({v!r}): precisa ser um caminho absoluto. Usando o padrão.",
              file=sys.stderr)
        return os.path.expanduser("~/.claude/youtube-br")
    return base


def canais_dir():
    return os.path.join(base_dir(), "canais")


def slug(name):
    """'Cozinha da Bia' -> 'cozinha-da-bia'. '@liaexplica' -> 'liaexplica'."""
    s = unicodedata.normalize("NFD", (name or "").strip().lstrip("@"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def pasta(nome):
    return os.path.join(canais_dir(), slug(nome))


def ler_meta(nome):
    try:
        with open(os.path.join(pasta(nome), "canal.json"), encoding="utf-8") as fh:
            m = json.load(fh)
    except (OSError, ValueError):
        return {"nome": slug(nome)}
    m["tipo"] = TIPO_ANTIGO.get(m.get("tipo"), m.get("tipo", ""))
    return m


def _gravar_meta(nome, meta):
    with open(os.path.join(pasta(nome), "canal.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------- revisão das regras

def hoje():
    """A data de hoje; YT_BR_HOJE=AAAA-MM-DD simula outra (para testar o aviso)."""
    import datetime
    v = os.environ.get("YT_BR_HOJE", "")
    try:
        return datetime.date.fromisoformat(v) if v else datetime.date.today()
    except ValueError:
        return datetime.date.today()


def revisao(dia=None):
    """Avisos de regras vencidas: regras.json e nichos.json têm revisado_em e revisar_a_cada_dias.

    Política do YouTube e régua de monetização mudam; depois do prazo, os números podem estar velhos."""
    import datetime
    dia = dia or hoje()
    avisos = []
    for nome in ("regras.json", "nichos.json"):
        try:
            with open(os.path.join(HERE, nome), encoding="utf-8") as fh:
                d = json.load(fh)
            feito = datetime.date.fromisoformat(d["revisado_em"])
            prazo = int(d.get("revisar_a_cada_dias", 183))
        except (OSError, ValueError, KeyError, TypeError):
            continue
        atraso = (dia - feito).days - prazo
        if atraso > 0:
            avisos.append(f"ATENÇÃO  {nome} foi revisado em {feito.strftime('%d/%m/%Y')} e devia ser revisto a cada "
                          f"{prazo} dias (está {atraso} dia(s) atrasado). Regras e números do YouTube podem ter "
                          "mudado: confira no Studio e na Central de Ajuda antes de confiar neles, ou atualize o pacote.")
    return avisos


def avisar_revisao(saida=None):
    """Imprime os avisos de revisão (no stderr, para não sujar saída em JSON). Devolve quantos."""
    av = revisao()
    for a in av:
        print(a, file=saida or sys.stderr)
    return len(av)


# ---------------------------------------------------------------- nichos

def nichos():
    """O nichos.json inteiro: {chave: {nome, sinonimos, cuidados, provas, formatos, ganchos}}."""
    try:
        with open(NICHOS, encoding="utf-8") as fh:
            return json.load(fh).get("nichos", {})
    except (OSError, ValueError):
        return {}


def _dobrar(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def achar_nicho(texto):
    """'receitas de bolo' -> 'culinaria'. Devolve a chave do nicho, ou None se nada bate.

    Vale a chave, o nome ou um sinônimo dentro do texto; o termo mais comprido ganha
    ("educação financeira" é finanças, não educação)."""
    alvo = " " + re.sub(r"[^a-z0-9]+", " ", _dobrar(texto)).strip() + " "
    if not alvo.strip():
        return None
    melhor, tam = None, 0
    for chave, n in nichos().items():
        termos = [chave, chave.replace("-", " "), n.get("nome", "")] + n.get("sinonimos", [])
        for t in termos:
            t = re.sub(r"[^a-z0-9]+", " ", _dobrar(t)).strip()
            if t and (" " + t + " ") in alvo and len(t) > tam:
                melhor, tam = chave, len(t)
    return melhor


def nicho_do_canal(nome):
    """(chave, dados) do nicho gravado no canal. Canal sem nicho conhecido cai em 'outro'."""
    m = ler_meta(nome)
    todos_n = nichos()
    chave = m.get("nicho") or "outro"
    if chave not in todos_n:
        chave = achar_nicho(m.get("assunto", "") or chave) or "outro"
    return chave, todos_n.get(chave, {})


def _calibragem_dir():
    return os.path.join(base_dir(), "calibragem")


def arquivo_calibragem(nicho):
    return os.path.join(_calibragem_dir(), slug(nicho) + ".json")


def faixas_gancho(canal=None, nicho=None):
    """As faixas FORTE/OK do gancho para um canal ou nicho.

    Ordem: as faixas medidas no próprio canal (faixas.json na pasta dele, gravado pelo
    conferir.py --gravar-faixas), a calibragem do nicho feita pelo usuário
    (calibragem/<nicho>.json, gravada pelo calibrar.py --nicho), e a medição do pacote."""
    if canal and not nicho:
        nome = resolver(canal)
        if nome:
            try:
                with open(os.path.join(pasta(nome), "faixas.json"), encoding="utf-8") as fh:
                    g = json.load(fh)
                return {"forte": int(g["forte"]), "ok": int(g["ok"]), "nicho": nicho_do_canal(nome)[0],
                        "origem": f"medidas no próprio canal ({g.get('videos', '?')} vídeos, {g.get('medido_em', '?')})"}
            except (OSError, ValueError, KeyError, TypeError):
                pass
        nicho = nicho_do_canal(nome)[0] if nome else None
    if nicho:
        try:
            with open(arquivo_calibragem(nicho), encoding="utf-8") as fh:
                g = json.load(fh)
            return {"forte": int(g["forte"]), "ok": int(g["ok"]), "nicho": nicho,
                    "origem": f"calibragem do nicho {nicho} ({g.get('videos', '?')} vídeos, {g.get('medido_em', '?')})"}
        except (OSError, ValueError, KeyError, TypeError):
            pass
        g = nichos().get(nicho, {}).get("faixas")
        if g:
            return {"forte": int(g["forte"]), "ok": int(g["ok"]), "nicho": nicho,
                    "origem": f"medição do pacote para {nicho} ({g.get('videos', '?')} vídeos, {g.get('medido_em', '?')})"}
    try:
        with open(os.path.join(HERE, "regras.json"), encoding="utf-8") as fh:
            g = json.load(fh).get("gancho", {})
        # Sem o arquivo ou sem as chaves, volta o padrão brasileiro medido em
        # 1º de dezembro de 2026 (61 vídeos, 5 canais: FORTE 40, OK 30).
        f = {"forte": int(g.get("forte", 40)), "ok": int(g.get("ok", 30))}
    except (OSError, ValueError, TypeError):
        f = {"forte": 40, "ok": 30}
    f.update(nicho=nicho, origem="medição geral do pacote" + (f" (o nicho {nicho} ainda não foi calibrado)" if nicho else ""))
    return f


def todos():
    d = canais_dir()
    if not os.path.isdir(d):
        return []
    return sorted(n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n)))


def _arquivo_ativo():
    try:
        with open(os.path.join(base_dir(), "ativo"), encoding="utf-8") as fh:
            nome = fh.read().strip()
        return nome if nome in todos() else None
    except OSError:
        return None


def canal_fixo():
    """O canal fixado pela variável YT_BR_CANAL (um app com várias conversas ao
    mesmo tempo, cada uma num canal), se ele existe."""
    v = os.environ.get("YT_BR_CANAL", "").strip()
    return resolver(v) if v else None


def ativo():
    """O canal ativo, se ele existe. YT_BR_CANAL vale mais que o arquivo
    'ativo'; com um canal só, ele é o ativo."""
    fixo = canal_fixo()
    if fixo:
        return fixo
    nome = _arquivo_ativo()
    if nome:
        return nome
    lista = todos()
    return lista[0] if len(lista) == 1 else None


def resolver(nome):
    """Aceita o nome, o slug ou o @ de um canal já criado."""
    if not nome:
        return None
    alvo = slug(nome)
    if alvo in todos():
        return alvo
    for n in todos():
        if slug(ler_meta(n).get("arroba", "")) == alvo:
            return n
    return None


def _gravar_ativo(nome):
    os.makedirs(base_dir(), exist_ok=True)
    with open(os.path.join(base_dir(), "ativo"), "w", encoding="utf-8") as fh:
        fh.write(nome + "\n")


def cmd_listar(args):
    lista, atual = todos(), ativo()
    if args.json:
        print(json.dumps([dict(ler_meta(n), nome=n, pasta=pasta(n), ativo=(n == atual),
                               arquivos=[f for f in FILES if os.path.exists(os.path.join(pasta(n), f))])
                          for n in lista], indent=2, ensure_ascii=False))
        return 0
    if not lista:
        print("Nenhum canal criado. Use: canais.py criar <nome> --arroba @canal")
        return 1
    print("CANAIS")
    for n in lista:
        m = ler_meta(n)
        tem = [f.replace(".md", "") for f in FILES if os.path.exists(os.path.join(pasta(n), f))]
        mark = "*" if n == atual else " "
        extra = f"  persona: {m['persona']}" if m.get("persona") else ""
        print(f" {mark} {n:<18} {m.get('arroba', ''):<20} {m.get('tipo', ''):<9} {m.get('nicho') or '-':<18} "
              f"[{', '.join(tem)}]{extra}")
    print(f"\nCanal ativo: {atual}" if atual else "\nNenhum canal ativo. Use: canais.py usar <nome>")
    return 0


def cmd_criar(args):
    nome = slug(args.nome)
    if not nome:
        print("nome inválido", file=sys.stderr)
        return 2
    p = pasta(nome)
    anterior = ativo()
    if os.path.exists(os.path.join(p, "canal.json")):
        print(f"O canal {nome} já existe em {p}. Nada foi alterado.", file=sys.stderr)
        return 1
    os.makedirs(p, exist_ok=True)
    arroba = args.arroba or ""
    if arroba and not arroba.startswith("@"):
        arroba = "@" + arroba
    chave, assunto = _resolver_nicho(args.nicho)
    meta = {"nome": nome, "arroba": arroba, "tipo": TIPO_ANTIGO.get(args.tipo, args.tipo), "nicho": chave,
            "assunto": assunto, "persona": args.persona or "", "fuso": args.fuso, "ppm": args.ppm}
    _gravar_meta(nome, meta)
    voz = os.path.join(p, "voz.md")
    if not os.path.exists(voz) and os.path.exists(TEMPLATE):
        shutil.copyfile(TEMPLATE, voz)
    if args.usar:
        _gravar_ativo(nome)
    elif not _arquivo_ativo():
        _gravar_ativo(anterior or nome)        # o canal em uso continua em uso
    print(f"Canal {nome} criado em {p}")
    _avisar_nicho(chave, assunto)
    print("Próximo passo: preencher o voz.md dessa pasta, ou mandar três vídeos do canal e pedir para escrever.")
    return 0


def _resolver_nicho(texto):
    """Texto do usuário -> (chave, assunto). A chave é um nicho do nichos.json ou 'outro'."""
    if not texto:
        return "", ""
    texto = texto.strip()
    if texto in nichos():
        return texto, ""
    return (achar_nicho(texto) or "outro"), texto


def _avisar_nicho(chave, assunto):
    if not chave:
        print("Sem nicho. Diga o assunto do canal com: canais.py definir <canal> --nicho \"assunto\"")
    elif chave == "outro":
        print(f"Nicho: \"{assunto}\" não bate com nenhum conhecido; ficou como outro, com os cuidados gerais.")
    else:
        print(f"Nicho: {chave} ({nichos()[chave]['nome']})" + (f", a partir de \"{assunto}\"" if assunto else ""))


def cmd_definir(args):
    nome = resolver(args.nome)
    if not nome:
        print(f"Canal \"{args.nome}\" não encontrado. Existentes: {', '.join(todos()) or 'nenhum'}",
              file=sys.stderr)
        return 1
    m = ler_meta(nome)
    mudou = []
    if args.nicho is not None:
        m["nicho"], m["assunto"] = _resolver_nicho(args.nicho)
        mudou.append("nicho")
    for campo in ("tipo", "persona", "fuso", "ppm", "arroba"):
        v = getattr(args, campo)
        if v is not None:
            if campo == "arroba" and v and not v.startswith("@"):
                v = "@" + v
            m[campo] = v
            mudou.append(campo)
    if not mudou:
        print("Nada para mudar. Use --nicho, --tipo, --persona, --fuso, --ppm ou --arroba.", file=sys.stderr)
        return 2
    _gravar_meta(nome, m)
    print(f"Canal {nome}: {', '.join(mudou)} atualizado.")
    if "nicho" in mudou:
        _avisar_nicho(m["nicho"], m["assunto"])
    return 0


def cmd_nichos(args):
    todos_n = nichos()
    if args.json:
        print(json.dumps(todos_n, indent=2, ensure_ascii=False))
        return 0
    print("NICHOS CONHECIDOS (use a chave no --nicho, ou escreva o assunto com suas palavras)")
    for chave, n in todos_n.items():
        print(f"  {chave:<20} {n['nome']}")
    return 0


def cmd_nicho(args):
    """O que um canal precisa saber do próprio nicho: cuidados, provas, formatos, ganchos e faixas."""
    avisar_revisao()
    nome = resolver(args.nome) if args.nome else ativo()
    if not nome:
        print("canal não encontrado ou nenhum ativo", file=sys.stderr)
        return 1
    chave, n = nicho_do_canal(nome)
    m = ler_meta(nome)
    f = faixas_gancho(nicho=chave)
    if args.json:
        print(json.dumps(dict(n, canal=nome, nicho=chave, assunto=m.get("assunto", ""), faixas_gancho=f),
                         indent=2, ensure_ascii=False))
        return 0
    print(f"Canal: {nome}   Nicho: {chave} ({n.get('nome', '')})" +
          (f"   Assunto: {m['assunto']}" if m.get("assunto") else ""))
    if not m.get("nicho"):
        print("  (o canal não tem nicho gravado: use canais.py definir --nicho)")
    print("\nCUIDADOS DESTE NICHO (somam-se às regras gerais do regras.md)")
    for c in n.get("cuidados", []):
        print(f"  - {c}")
    if n.get("provas"):
        print(f"\nO QUE CONTA COMO PROVA\n  {n['provas']}")
    if n.get("formatos"):
        print("\nFORMATOS QUE COSTUMAM CABER (sugestão, não medição)\n  " + "; ".join(n["formatos"]))
    if n.get("ganchos"):
        print("\nFÓRMULAS DE GANCHO QUE COSTUMAM COMBINAR (sugestão)\n  " + ", ".join(n["ganchos"]))
    print(f"\nFAIXAS DO GANCHO: OK a partir de {f['ok']}, FORTE a partir de {f['forte']} - {f['origem']}")
    return 0


def cmd_usar(args):
    nome = resolver(args.nome)
    if not nome:
        print(f"Canal \"{args.nome}\" não encontrado. Existentes: {', '.join(todos()) or 'nenhum'}",
              file=sys.stderr)
        return 1
    fixo = canal_fixo()
    if fixo and fixo != nome:
        print(f"Esta conversa está fixada no canal {fixo} (YT_BR_CANAL). Para trabalhar em {nome},\n"
              f"passe --canal {nome} em cada comando ou troque o canal na tela do app.", file=sys.stderr)
        return 1
    _gravar_ativo(nome)
    print(f"Canal ativo: {nome}  ({pasta(nome)})")
    return 0


def cmd_ativo(args):
    nome = ativo()
    if not nome:
        lista = todos()
        msg = ("nenhum canal criado" if not lista else
               f"vários canais e nenhum ativo: {', '.join(lista)}. Pergunte ao usuário qual usar.")
        print(json.dumps({"ativo": None, "canais": lista, "mensagem": msg}, ensure_ascii=False)
              if args.json else msg)
        return 1
    m = ler_meta(nome)
    if args.json:
        print(json.dumps(dict(m, nome=nome, pasta=pasta(nome)), ensure_ascii=False))
    else:
        print(f"{nome}\t{pasta(nome)}")
    return 0


def cmd_pasta(args):
    nome = resolver(args.nome) if args.nome else ativo()
    if not nome:
        print("canal não encontrado ou nenhum ativo", file=sys.stderr)
        return 1
    print(pasta(nome))
    return 0


def cmd_importar(args):
    """Copia (não move) o voice.md do pacote original em inglês para um canal, sem sobrescrever."""
    origem = os.path.expanduser(args.de or ORIGINAL_VOICE)
    if not os.path.isfile(origem):
        print(f"Não achei {origem}. Nada para importar.")
        return 1
    nome = resolver(args.nome) or slug(args.nome)
    p = pasta(nome)
    if not os.path.exists(os.path.join(p, "canal.json")):
        print(f"O canal {nome} não existe. Crie antes com: canais.py criar {nome}", file=sys.stderr)
        return 1
    destino = os.path.join(p, "voz-original-en.md")
    if os.path.exists(destino):
        print(f"{destino} já existe. Nada foi alterado.", file=sys.stderr)
        return 1
    shutil.copyfile(origem, destino)
    print(f"Copiado para {destino}. O original continua onde estava.")
    print("Peça ao Claude para passar o que serve para o voz.md do canal, em português.")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Gerencia os canais do YouTube do pacote.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("listar", help="mostra os canais")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_listar)

    s = sub.add_parser("criar", help="cria a pasta de um canal")
    s.add_argument("nome")
    s.add_argument("--arroba", help="o @ do canal")
    s.add_argument("--tipo", choices=TIPOS + tuple(TIPO_ANTIGO), default="pessoal",
                   help="pessoal, marca, tematico (canal temático ou de fã) ou persona (personagem feito com IA)")
    s.add_argument("--nicho", help="o assunto do canal: uma chave de 'canais.py nichos' ou suas palavras")
    s.add_argument("--persona", help="nome da skill de persona que deve ser lida junto")
    s.add_argument("--fuso", default="America/Sao_Paulo", help="fuso do público (padrão America/Sao_Paulo)")
    s.add_argument("--ppm", type=int, default=150, help="palavras por minuto de quem fala (padrão 150)")
    s.add_argument("--usar", action="store_true", help="já deixa este canal ativo")
    s.set_defaults(fn=cmd_criar)

    s = sub.add_parser("definir", help="muda o nicho, o tipo, a persona, o fuso, o ppm ou o @ de um canal")
    s.add_argument("nome")
    s.add_argument("--nicho")
    s.add_argument("--tipo", choices=TIPOS + tuple(TIPO_ANTIGO))
    s.add_argument("--persona")
    s.add_argument("--fuso")
    s.add_argument("--ppm", type=int)
    s.add_argument("--arroba")
    s.set_defaults(fn=cmd_definir)

    s = sub.add_parser("nichos", help="lista os nichos conhecidos")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_nichos)

    s = sub.add_parser("nicho", help="cuidados, provas, formatos e faixas do nicho de um canal (ou do ativo)")
    s.add_argument("nome", nargs="?")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_nicho)

    s = sub.add_parser("usar", help="troca o canal ativo")
    s.add_argument("nome")
    s.set_defaults(fn=cmd_usar)

    s = sub.add_parser("ativo", help="mostra o canal ativo")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_ativo)

    s = sub.add_parser("pasta", help="imprime a pasta de um canal (ou do ativo)")
    s.add_argument("nome", nargs="?")
    s.set_defaults(fn=cmd_pasta)

    s = sub.add_parser("importar", help="copia o voice.md do pacote original para um canal")
    s.add_argument("nome")
    s.add_argument("--de", help="caminho do voice.md (padrão ~/.claude/youtube/voice.md)")
    s.set_defaults(fn=cmd_importar)

    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
