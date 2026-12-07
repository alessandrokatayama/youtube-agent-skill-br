#!/usr/bin/env python3
"""yt - um comando só para todas as ferramentas do youtube-agent-skill-br.

Em vez de lembrar o caminho de cada script, use os verbos:

  yt verificar                       confere a instalação e diz o que falta
  yt canal criar bia --nicho "receitas de bolo" --arroba bolodabia
  yt canal listar | usar | nicho | definir ...
  yt nichos                          os 25 nichos
  yt painel [--atualizar] [--abrir]  todos os seus canais numa página
  yt auditar canalminutosfinais      auditoria pública completa (números, thumbnails, comentários)
  yt pautas culinaria                o que explodiu no nicho nos últimos 30 dias
  yt gancho ganchos.txt --canal bia  e os outros: titulo, thumb, texto-thumb, roteiro, cortes,
                                     capitulos, retencao, shorts, descricao, humanizar, detectar,
                                     comentarios, responder, plano, resultado, conferir,
                                     calibrar, swipe, api
  yt rotina instalar                 roda tudo sozinho toda semana (e: rodar, remover, status)

No Windows, use yt.bat (ou "yt", depois do instalar.bat). O @ do canal é opcional:
"yt auditar canalminutosfinais" funciona igual, e evita a armadilha do @ no PowerShell.
"""

import datetime
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

AQUI = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(AQUI, "skills")
MARCA = "youtube-agent-br"

FERRAMENTAS = {
    "verificar": (os.path.join(AQUI, "verificar.py"), "confere a instalação"),
    "canal": (os.path.join(S, "yt-canais", "canais.py"), "cria, lista, troca e configura canais"),
    "painel": (os.path.join(S, "yt-canais", "painel.py"), "todos os seus canais numa página"),
    "pautas": (os.path.join(S, "yt-viral", "pautas.py"), "o que explodiu no nicho"),
    "nicho": (os.path.join(S, "yt-viral", "nicho.py"), "concorrência, sub-nichos e melhor dia e hora de publicar"),
    "swipe": (os.path.join(S, "yt-viral", "swipe.py"), "ranking de vídeos de canais escolhidos"),
    "gancho": (os.path.join(S, "yt-roteiro", "gancho.py"), "nota do gancho"),
    "roteiro": (os.path.join(S, "yt-roteiro", "batidas.py"), "mapa de batidas do roteiro"),
    "calibrar": (os.path.join(S, "yt-roteiro", "calibrar.py"), "calibra a nota do gancho no nicho"),
    "titulo": (os.path.join(S, "yt-titulo", "titulo.py"), "revisa título e thumbnail como um par"),
    "thumb": (os.path.join(S, "yt-titulo", "thumb.py"), "thumbnails no tamanho do feed e as repetidas"),
    "texto-thumb": (os.path.join(S, "yt-titulo", "thumb_imagem.py"), "legibilidade do texto da thumbnail"),
    "cortes": (os.path.join(S, "yt-edicao", "cortes.py"), "lista de cortes da gravação"),
    "capitulos": (os.path.join(S, "yt-capitulos", "capitulos.py"), "capítulos a partir da legenda"),
    "retencao": (os.path.join(S, "yt-retencao", "retencao.py"), "lê o gráfico de retenção"),
    "shorts": (os.path.join(S, "yt-shorts", "trechos.py"), "trechos que viram Shorts"),
    "descricao": (os.path.join(S, "yt-seo", "descricao.py"), "revisa a descrição"),
    "humanizar": (os.path.join(S, "yt-humano", "humanizar.py"), "tira o jeito de texto de IA"),
    "detectar": (os.path.join(S, "yt-humano", "detectar.py"), "mede o jeito de texto de IA"),
    "comentarios": (os.path.join(S, "yt-plano", "comentarios.py"), "pedidos, perguntas e golpes nos comentários"),
    "plano": (os.path.join(S, "yt-plano", "plano.py"), "confere o plano da semana"),
    "responder": (os.path.join(S, "yt-resposta", "responder.py"), "comentários que pedem resposta"),
    "resultado": (os.path.join(S, "yt-auditoria", "resultado.py"), "o que funciona no canal"),
    "conferir": (os.path.join(S, "yt-auditoria", "conferir.py"), "a nota de antes contra o resultado"),
    "api": (os.path.join(S, "yt-auditoria", "youtube_api.py"), "API do YouTube (opcional)"),
}
APELIDOS = {"canais": "canal", "título": "titulo", "capítulos": "capitulos", "retenção": "retencao",
            "descrição": "descricao", "comentários": "comentarios", "batidas": "roteiro", "trechos": "shorts"}


def rodar(script, args, simular=False):
    cmd = [sys.executable, script] + list(args)
    if simular:
        print("  [simulação] " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
        return 0
    return subprocess.run(cmd).returncode


def ajuda():
    print(__doc__.split("\n\n", 1)[1].split("No Windows")[0].rstrip())
    print("\n  Todas as ferramentas:")
    for nome, (_, o_que) in FERRAMENTAS.items():
        print(f"    yt {nome:<12} {o_que}")
    print("    yt auditar     auditoria pública completa de um canal")
    print("    yt nichos      os nichos conhecidos")
    print("    yt rotina      rodar | instalar | remover | status")
    print("\n  Ajuda de cada uma: yt <ferramenta> --help")
    return 0


def slug(t):
    return re.sub(r"[^a-z0-9-]+", "-", t.lower().lstrip("@")).strip("-") or "canal"


# ---------------------------------------------------------------- auditar

def auditar(args):
    """Números públicos, thumbnails e comentários de um canal, numa pasta só."""
    simular = "--simular" in args
    args = [a for a in args if a != "--simular"]
    if not args or args[0].startswith("-"):
        print('uso: yt auditar CANAL [--pasta auditorias]   (com ou sem @; no PowerShell, sem @ ou entre aspas)')
        return 2
    canal = args[0] if args[0].startswith(("http", "@")) else "@" + args[0]
    base = args[args.index("--pasta") + 1] if "--pasta" in args else "auditorias"
    pasta = os.path.abspath(os.path.join(base, slug(canal)))
    if not simular:
        os.makedirs(pasta, exist_ok=True)
    pub, com = os.path.join(pasta, "canal-publico.json"), os.path.join(pasta, "comentarios.json")
    print(f"\n  AUDITORIA PÚBLICA de {canal}  ·  arquivos em {pasta}\n")
    passos = [
        ("números", FERRAMENTAS["resultado"][0], ["--coletar", canal, "--saida", pub]),
        ("thumbnails", FERRAMENTAS["thumb"][0], ["--json", pub, "--baixar", "--pasta", os.path.join(pasta, "thumbs"),
                                                 "--folha", os.path.join(pasta, "folha-thumbs.png")]),
        ("comentários", FERRAMENTAS["comentarios"][0], ["--coletar", canal, "--videos", "10", "--saida", com]),
    ]
    falhas = 0
    for nome, script, a in passos:
        print(f"\n  ===== {nome} =====")
        rc = rodar(script, a, simular)
        if rc and nome == "números":
            print("  Sem os números, o resto não roda. Confira o nome do canal e o yt-dlp (yt verificar).")
            return rc
        falhas += bool(rc)
    print(f"\n  Pronto. Abra {os.path.join(pasta, 'folha-thumbs.png')} e peça ao Claude a /yt-auditoria "
          "com estes arquivos.")
    return 1 if falhas else 0


# ---------------------------------------------------------------- rotina semanal

DIAS = {"seg": ("MON", 1), "ter": ("TUE", 2), "qua": ("WED", 3), "qui": ("THU", 4), "sex": ("FRI", 5),
        "sab": ("SAT", 6), "sáb": ("SAT", 6), "dom": ("SUN", 0)}


def _canais():
    sys.path.insert(0, os.path.join(S, "yt-canais"))
    import canais                                                        # noqa: E402
    return canais


def passos_rotina():
    """O que a rotina faz, na ordem: dados de cada canal, comentários, conferência, pautas, painel."""
    canais = _canais()
    passos = [("dados públicos dos canais", FERRAMENTAS["painel"][0], ["--atualizar"])]
    nichos = []
    for nome in canais.todos():
        m = canais.ler_meta(nome)
        pasta = canais.pasta(nome)
        if m.get("arroba"):
            passos.append((f"comentários de {nome}", FERRAMENTAS["comentarios"][0],
                           ["--coletar", m["arroba"], "--videos", "10", "--canal", nome,
                            "--saida", os.path.join(pasta, "comentarios.json")]))
            if os.path.exists(os.path.join(pasta, "historico.md")):
                passos.append((f"conferência de {nome}", FERRAMENTAS["conferir"][0],
                               [os.path.join(pasta, "canal-publico.json"), "--canal", nome]))
        chave = canais.nicho_do_canal(nome)[0]
        if chave != "outro" and chave not in nichos:
            nichos.append(chave)
            passos.append((f"pautas de {chave}", FERRAMENTAS["pautas"][0], [chave, "--canal", nome]))
    passos.append(("painel", FERRAMENTAS["painel"][0], []))
    return passos


def rotina_rodar(simular=False):
    canais = _canais()
    log = os.path.join(canais.base_dir(), "rotina.log")
    if not canais.todos():
        print("Nenhum canal cadastrado: crie com yt canal criar NOME --nicho \"assunto\" --arroba CANAL")
        return 2
    linhas = [f"\n== rotina de {datetime.datetime.now():%d/%m/%Y %H:%M} =="]
    erros = 0
    for nome, script, a in passos_rotina():
        print(f"\n  ===== {nome} =====")
        rc = rodar(script, a, simular)
        erros += bool(rc) and "conferência" not in nome          # conferir sai 1 quando falta dado: não é erro
        linhas.append(f"{'OK  ' if rc == 0 else f'rc={rc}'} {nome}")
    linhas.append(f"painel: {os.path.join(canais.base_dir(), 'painel.html')}")
    if not simular:
        os.makedirs(canais.base_dir(), exist_ok=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("\n".join(linhas) + "\n")
    print("\n" + "\n".join(linhas[1:]))
    return 1 if erros else 0


def comando_agendado():
    return [sys.executable, os.path.abspath(__file__), "rotina", "rodar"]


def schtasks_criar(dia="seg", hora="08:00"):
    d = DIAS[dia][0]
    tr = " ".join(f'"{c}"' if " " in c or "\\" in c else c for c in comando_agendado())
    return ["schtasks", "/Create", "/F", "/SC", "WEEKLY", "/D", d, "/ST", hora, "/TN", MARCA, "/TR", tr]


def linha_cron(dia="seg", hora="08:00"):
    h, m = hora.split(":")
    cmd = " ".join(f'"{c}"' for c in comando_agendado())
    return f"{int(m)} {int(h)} * * {DIAS[dia][1]} {cmd} >/dev/null 2>&1  # {MARCA}"


def ler_cron():
    r = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def gravar_cron(texto):
    return subprocess.run(["crontab", "-"], input=texto, text=True).returncode


def rotina_instalar(args):
    dia = args[args.index("--dia") + 1].lower() if "--dia" in args else "seg"
    hora = args[args.index("--hora") + 1] if "--hora" in args else "08:00"
    if dia not in DIAS or not re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", hora):
        print("uso: yt rotina instalar [--dia seg|ter|qua|qui|sex|sab|dom] [--hora 08:00]")
        return 2
    if os.name == "nt":
        rc = subprocess.run(schtasks_criar(dia, hora)).returncode
        if rc == 0:
            print(f"Rotina agendada no Agendador de Tarefas do Windows: toda {dia} às {hora}, tarefa \"{MARCA}\".\n"
                  "O computador precisa estar ligado nesse horário. Para tirar: yt rotina remover")
        return rc
    atual = "\n".join(l for l in ler_cron().splitlines() if MARCA not in l)
    rc = gravar_cron((atual + "\n" if atual else "") + linha_cron(dia, hora) + "\n")
    if rc == 0:
        print(f"Rotina agendada no cron: toda {dia} às {hora}. O computador precisa estar ligado.\n"
              "Para tirar: yt rotina remover")
    return rc


def rotina_remover():
    if os.name == "nt":
        return subprocess.run(["schtasks", "/Delete", "/F", "/TN", MARCA]).returncode
    atual = ler_cron()
    if MARCA not in atual:
        print("Nenhuma rotina agendada.")
        return 0
    rc = gravar_cron("\n".join(l for l in atual.splitlines() if MARCA not in l) + "\n")
    if rc == 0:
        print("Rotina removida do cron.")
    return rc


def rotina_status():
    canais = _canais()
    if os.name == "nt":
        r = subprocess.run(["schtasks", "/Query", "/TN", MARCA], capture_output=True, text=True)
        print("Agendada no Windows." if r.returncode == 0 else "Não agendada.")
    else:
        print("Agendada: " + next((l for l in ler_cron().splitlines() if MARCA in l), "não"))
    log = os.path.join(canais.base_dir(), "rotina.log")
    if os.path.exists(log):
        with open(log, encoding="utf-8") as fh:
            print("Última execução:\n" + "".join(fh.readlines()[-12:]))
    return 0


def rotina(args):
    sub = args[0] if args else "status"
    if sub == "rodar":
        return rotina_rodar("--simular" in args)
    if sub == "instalar":
        return rotina_instalar(args[1:])
    if sub == "remover":
        return rotina_remover()
    if sub == "status":
        return rotina_status()
    print("uso: yt rotina rodar | instalar [--dia seg --hora 08:00] | remover | status")
    return 2


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("ajuda", "-h", "--help", "help"):
        return ajuda()
    cmd, resto = argv[0].lower(), argv[1:]
    cmd = APELIDOS.get(cmd, cmd)
    if cmd == "auditar":
        return auditar(resto)
    if cmd == "rotina":
        return rotina(resto)
    if cmd == "nichos":
        return rodar(FERRAMENTAS["canal"][0], ["nichos"] + resto)
    if cmd in FERRAMENTAS:
        return rodar(FERRAMENTAS[cmd][0], resto)
    print(f"não conheço \"{argv[0]}\". Veja: yt ajuda")
    return 2


if __name__ == "__main__":
    sys.exit(main())
