#!/usr/bin/env python3
"""verificar.py - confere se o computador está pronto para usar o pacote, e diz o que falta.

Uso (na pasta do pacote)
  python3 verificar.py          (no Windows: python verificar.py)

Confere o Python, o yt-dlp (coleta de canais e calibragem), o Pillow (thumbnails), a
pasta dos canais, o canal ativo e o nicho dele, se as regras estão dentro da data de
revisão e se a pasta está ligada ao GitHub (para atualizar com git pull). No Windows,
lembra da armadilha do @ no PowerShell.

Nada aqui instala ou muda coisa alguma: só lê e avisa.
"""

import os
import platform
import shutil
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

AQUI = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(AQUI, "skills")
PY = "python" if os.name == "nt" else "python3"
VERSAO_MIN = (3, 8)


# Rodando dentro do instalar.bat: sem dicas de terminal, e o instalador mostra o próximo passo.
INSTALADOR = os.environ.get("YT_BR_INSTALADOR") == "1"
PRIMEIRO_CANAL = ("no Claude, peça: \"Cria o meu canal bolo-da-bia, sobre receitas de bolo\" "
                  "(ou no terminal: yt canal criar bolo-da-bia --nicho \"receitas de bolo\")")


def linha(estado, o_que, detalhe=""):
    print(f"  {estado:<8} {o_que}" + (f"\n           {detalhe}" if detalhe else ""))
    return estado


def importar(pasta, modulo):
    sys.path.insert(0, os.path.join(SKILLS, pasta))
    try:
        return __import__(modulo)
    finally:
        sys.path.pop(0)


def checar_python():
    v = sys.version_info
    if v[:2] < VERSAO_MIN:
        return linha("ERRO", f"Python {v.major}.{v.minor}", f"o pacote precisa do {VERSAO_MIN[0]}.{VERSAO_MIN[1]} ou mais novo: "
                     "baixe em python.org")
    return linha("OK", f"Python {v.major}.{v.minor}.{v.micro}")


def checar_ytdlp():
    try:
        cmd = importar("yt-roteiro", "calibrar").ytdlp()
    except (Exception, SystemExit):                    # o calibrar.py encerra quando não acha o yt-dlp
        cmd = ["yt-dlp"] if shutil.which("yt-dlp") else [sys.executable, "-m", "yt_dlp"]
    try:
        r = subprocess.run(cmd + ["--version"], capture_output=True, text=True, timeout=60)
        if r.returncode == 0 and r.stdout.strip():
            return linha("OK", f"yt-dlp {r.stdout.strip()}",
                         f"se a coleta falhar, atualize: {PY} -m pip install -U yt-dlp")
    except (OSError, subprocess.SubprocessError):
        pass
    return linha("FALTA", "yt-dlp (para auditar canal público e calibrar a nota do gancho)",
                 f"instale com: {PY} -m pip install yt-dlp")


def checar_pillow():
    try:
        import PIL
        return linha("OK", f"Pillow {PIL.__version__} (thumbnails)")
    except ImportError:
        return linha("FALTA", "Pillow (só para o thumb.py, a análise de thumbnail)",
                     f"instale com: {PY} -m pip install pillow")


def checar_canais():
    try:
        canais = importar("yt-canais", "canais")
    except Exception as e:                                               # pragma: no cover
        return [linha("ERRO", "não abriu o canais.py", str(e))]
    estados = []
    base = canais.base_dir()
    if not os.path.isdir(base):
        # primeira vez: não é problema, é o próximo passo
        estados.append(linha("INFO", "nenhum canal ainda (normal na primeira vez)", PRIMEIRO_CANAL))
        return estados
    try:
        teste = os.path.join(base, ".verificar")
        with open(teste, "w", encoding="utf-8") as fh:
            fh.write("ok")
        os.remove(teste)
        estados.append(linha("OK", f"pasta dos canais: {base}"))
    except OSError as e:
        estados.append(linha("ERRO", f"não consigo gravar em {base}", str(e)))
    todos = canais.todos()
    ativo = canais.ativo()
    if not todos:
        estados.append(linha("INFO", "nenhum canal ainda (normal na primeira vez)", PRIMEIRO_CANAL))
    elif not ativo:
        estados.append(linha("AVISO", f"{len(todos)} canal(is), nenhum ativo",
                             f"yt canal usar {todos[0]}"))
    else:
        m = canais.ler_meta(ativo)
        if m.get("nicho"):
            estados.append(linha("OK", f"canal ativo: {ativo}, nicho {m['nicho']}"))
        else:
            estados.append(linha("AVISO", f"canal ativo: {ativo}, sem nicho",
                                 f"yt canal definir {ativo} --nicho \"assunto do canal\""))
        f = canais.faixas_gancho(canal=ativo)
        estados.append(linha("OK", f"faixas do gancho: OK {f['ok']}, FORTE {f['forte']}", f["origem"]))
    return estados


def checar_regras():
    try:
        canais = importar("yt-canais", "canais")
        av = canais.revisao()
    except Exception:
        return linha("AVISO", "não consegui ler a data de revisão das regras")
    if av:
        for a in av:
            linha("AVISO", a.replace("ATENÇÃO  ", ""))
        return "AVISO"
    return linha("OK", "regras e nichos dentro da data de revisão")


def checar_credenciais():
    """API do YouTube (opcional): a credencial de cada pessoa fica só no computador dela,
    fora de repositório e legível só pelo dono."""
    caminhos = [("token", os.environ.get("YT_BR_TOKEN", os.path.expanduser("~/.claude/youtube-br/token.json"))),
                ("client_secrets", os.environ.get("YT_BR_CLIENT_SECRETS",
                                                  os.path.expanduser("~/.claude/youtube-br/client_secrets.json")))]
    # um token por canal (multicanal): canais/<canal>/token.json
    base = os.path.expanduser(os.environ.get("YT_BR_DIR", "~/.claude/youtube-br"))
    pasta_canais = os.path.join(base, "canais")
    if os.path.isdir(pasta_canais):
        for canal in sorted(os.listdir(pasta_canais)):
            c = os.path.join(pasta_canais, canal, "token.json")
            if os.path.isfile(c):
                caminhos.append((f"token do canal {canal}", c))
    existentes = [(n, c) for n, c in caminhos if os.path.isfile(c)]
    if not existentes:
        return None                                   # a API é opcional: sem credencial, nada a conferir
    estado = "OK"
    for nome, c in existentes:
        d = os.path.dirname(os.path.abspath(c))
        while not os.path.exists(os.path.join(d, ".git")) and os.path.dirname(d) != d:
            d = os.path.dirname(d)
        if os.path.exists(os.path.join(d, ".git")):
            estado = linha("ERRO", f"{nome} dentro de um repositório git ({c})",
                           "mova para ~/.claude/youtube-br/: um commit levaria o acesso ao canal junto")
            continue
        if os.name != "nt" and os.stat(c).st_mode & 0o077:
            estado = linha("AVISO", f"{nome} pode ser lido por outros usuários deste computador ({c})",
                           f"rode: chmod 600 \"{c}\"")
            continue
        linha("OK", f"{nome} da API do YouTube protegido ({c})")
    return estado


def checar_git():
    if os.path.isdir(os.path.join(AQUI, ".git")):
        return linha("OK", "pasta ligada ao GitHub: para atualizar, " + ("rode o instalar.bat de novo" if os.name == "nt" else "git pull"))
    return linha("AVISO", "a pasta não está ligada ao GitHub (veio de um .zip)",
                 "para atualizar com git pull, rode nesta pasta: git init; git remote add origin "
                 "https://github.com/alessandrokatayama/youtube-agent-skill-br.git; git fetch origin; "
                 "git reset --hard origin/main; git branch --set-upstream-to=origin/main")


def checar_yt():
    """O comando yt no PATH (o instalar.bat/instalar.sh põe)."""
    if shutil.which("yt"):
        return linha("OK", "comando yt disponível em qualquer pasta")
    inst = "instalar.bat" if os.name == "nt" else "./instalar.sh"
    return linha("AVISO", "comando yt ainda não está no PATH",
                 f"rode o {inst} uma vez e abra um terminal novo (ou use {PY} yt.py nesta pasta)")


def checar_terminal():
    if os.name != "nt" or INSTALADOR:
        return None
    if os.environ.get("PSModulePath"):
        linha("DICA", "PowerShell: no comando yt, escreva o canal sem @ (yt auditar meucanal)",
              "o PowerShell apaga uma palavra que começa com @; com os scripts diretos, use aspas: \"@canal\"")
    linha("DICA", "Windows: para gravar a saída num arquivo, use a opção --saida das ferramentas",
          "o > do PowerShell grava em UTF-16; as ferramentas leem, mas outros programas podem não ler")
    return "DICA"


def main():
    print(f"\n  VERIFICAÇÃO  ·  {platform.system()} {platform.release()}  ·  {AQUI}\n")
    estados = [checar_python(), checar_ytdlp(), checar_pillow()]
    estados += checar_canais()
    estados += [checar_regras(), checar_credenciais(), checar_git(), checar_yt()]
    checar_terminal()
    erros = estados.count("ERRO")
    faltas = estados.count("FALTA")
    print()
    if erros:
        print(f"  {erros} erro(s): resolva antes de usar o pacote.")
    else:
        avisos = estados.count("AVISO")
        extra = f" {avisos} aviso(s) acima, que não impedem o uso." if avisos else ""
        if faltas:
            print(f"  Pronto para o básico. {faltas} item(ns) opcional(is) faltando (veja FALTA acima).{extra}")
        else:
            print("  Tudo pronto." + extra)
        if INSTALADOR:
            pass                                       # o instalador mostra o que fazer agora
        elif "INFO" in estados:
            print("  Próximo passo: crie o primeiro canal. " + PRIMEIRO_CANAL)
        else:
            print("  Próximo passo: yt painel --atualizar --abrir   (yt ajuda lista tudo)")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
