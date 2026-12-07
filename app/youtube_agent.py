#!/usr/bin/env python3
"""YouTube Agent SDK: as treze skills deste pacote dentro do SEU app.

Usa o Claude Agent SDK (pip install claude-agent-sdk) para rodar o agente no
servidor do seu app, com as skills carregadas direto desta pasta. Cada usuário
do app tem a própria pasta de dados e as próprias credenciais do YouTube: nada
de um usuário é lido ou gravado pelo agente de outro.

Multicanal: cada usuário pode ter quantos canais quiser, cada um com nicho,
voz, histórico e autorização do YouTube próprios. Uma conversa pode ficar presa
a um canal (canal="cozinha-da-bia"), e duas conversas do mesmo usuário em
canais diferentes rodam ao mesmo tempo sem uma mexer no canal da outra.

Uso no código do seu app:

    from youtube_agent import conversar, criar_canal, painel_do_usuario
    criar_canal("joao", "cozinha-da-bia", nicho="culinária", arroba="@cozinhadabia")
    resposta = await conversar("joao", "Faça a auditoria", canal="cozinha-da-bia")
    print(resposta["texto"])
    # continuar a mesma conversa depois:
    await conversar("joao", "Agora me dê 3 títulos", canal="cozinha-da-bia", sessao=resposta["sessao"])
    # a tela inicial do app, sem gastar Claude:
    cartoes = painel_do_usuario("joao")

Uso no terminal, para testar:

    python app/youtube_agent.py --usuario joao "Crie o canal cozinha-da-bia no nicho culinária"

Onde ficam os dados (troque a base com YT_AGENT_BASE ou com base=...):

    <base>/<usuario>/youtube-br/                    canais, painel, pautas (é o YT_BR_DIR)
    <base>/<usuario>/youtube-br/canais/<canal>/     nicho, voz, histórico, resultados
    <base>/<usuario>/youtube-br/canais/<canal>/token.json   a autorização daquele canal
    <base>/<usuario>/trabalho/     pasta onde o agente trabalha (arquivos enviados, saídas)

Segurança: o agente roda comandos (Bash) no seu servidor. A guarda deste
arquivo barra caminhos de outros usuários e a leitura das credenciais, mas não
é uma prisão completa. Em produção, rode cada usuário num contêiner próprio;
veja docs/usar-no-seu-app.md.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import hmac
import json
import os
import re
import secrets
import subprocess
import sys
import time
import warnings
from pathlib import Path
from typing import Any, Awaitable, Callable

# O skills="all" pré-aprova o Skill sozinho; o aviso do SDK sobre isso é esperado.
warnings.filterwarnings("ignore", message=r"can_use_tool will not be invoked for: Skill\.")

PACOTE = Path(__file__).resolve().parent.parent   # a raiz do plugin (tem .claude-plugin/ e skills/)
BASE_PADRAO = os.environ.get("YT_AGENT_BASE", os.path.expanduser("~/youtube-agent-usuarios"))

# Só letras minúsculas, números, - e _: o id vira nome de pasta e não pode escapar dela.
ID_VALIDO = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

# Ferramentas que o agente pode usar. WebFetch fica de fora: o agente não abre
# endereços que alguém colou numa conversa ou que vieram de um comentário.
FERRAMENTAS = ["Skill", "Read", "Write", "Edit", "Glob", "Grep", "Bash", "WebSearch"]
SO_LEITURA = {"Read", "Glob", "Grep"}
ESCRITA = {"Write", "Edit", "NotebookEdit"}
CAMPOS_DE_CAMINHO = ("file_path", "path", "notebook_path")

# Nomes de credencial que o agente nunca lê nem copia; os scripts acham o token
# de cada canal sozinhos, sem o modelo ver o conteúdo.
CREDENCIAL = re.compile(r"token\.json|client_secrets?[\w.-]*\.json|\.env\b|\.credentials", re.I)
# A chave da API do SEU app está no ambiente do servidor: o agente não lista nem
# imprime variáveis de ambiente (um usuário poderia pedir "me mostre a chave").
AMBIENTE = re.compile(
    r"\$\{?\w*(KEY|TOKEN|SECRET|PASS)|ANTHROPIC|\bprintenv\b|(^|[;&|]\s*)env\s*($|[;&|])"
    r"|/proc/|os\.environ|getenv|\bexport\s+-p|\bdeclare\s+-x|\bset\s*($|[;&|])", re.I)
# Enviar vídeo ao YouTube só quando o seu app liberar para aquele usuário.
ENVIO = re.compile(r"youtube_api\.py\b[^\n]*\brascunho\b", re.I)
# Conectar um canal é pelo botão do app (conectar_canal_url), não pelo agente.
AUTH = re.compile(r"youtube_api\.py\b[^\n]*\bauth\b", re.I)
SCRIPTS = PACOTE / "skills"

INSTRUCOES = (
    "Você é o assistente de YouTube do app, em português do Brasil, para canais "
    "brasileiros. Use as skills do plugin youtube-agent-br. Trabalhe só na pasta "
    "atual e na pasta de dados do usuário (variável YT_BR_DIR). Nunca leia, mostre "
    "ou copie token.json nem client_secrets.json. Nada é publicado sem o usuário: "
    "rascunho no máximo, e só quando ele pedir. O usuário pode ter vários canais: "
    "cada um tem nicho, voz, histórico e autorização próprios; nunca misture dados "
    "de um canal com outro. Conectar o canal ao YouTube é pelo botão do app."
)


def instrucoes(canal: str | None) -> str:
    if canal:
        return INSTRUCOES + (
            f" Esta conversa é do canal '{canal}': ele já é o canal ativo em todos os "
            "scripts. Para falar de outro canal, o usuário troca de canal na tela do app.")
    return INSTRUCOES + (
        " Esta conversa não tem canal fixo: se o usuário tiver mais de um canal e não "
        "disser qual, rode 'canais.py listar' e pergunte antes de trabalhar.")


class UsuarioInvalido(ValueError):
    pass


class CanalInvalido(ValueError):
    pass


def canal_existe(pastas: dict[str, Path], canal: str) -> bool:
    return bool(ID_VALIDO.match(canal or "")) and (pastas["dados"] / "canais" / canal / "canal.json").is_file()


def pastas_do_usuario(usuario: str, base: str | os.PathLike | None = None) -> dict[str, Path]:
    """As pastas de um usuário, criadas se faltarem. Recusa ids que escapariam da base."""
    if not isinstance(usuario, str) or not ID_VALIDO.match(usuario):
        raise UsuarioInvalido(
            f"id de usuário inválido: {usuario!r} (use letras minúsculas, números, - e _)")
    raiz = Path(base or BASE_PADRAO).expanduser().resolve() / usuario
    p = {"raiz": raiz, "dados": raiz / "youtube-br", "trabalho": raiz / "trabalho"}
    for pasta in (p["dados"], p["trabalho"]):
        pasta.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(pasta, 0o700)
        except OSError:
            pass
    return p


def _sessoes(pastas: dict[str, Path]) -> Path:
    return pastas["raiz"] / "sessoes.txt"


def sessao_e_do_usuario(sessao: str, pastas: dict[str, Path]) -> bool:
    """Só retoma conversa que nasceu com este usuário (o id da sessão vem do app,
    e alguém poderia trocar pelo de outra pessoa)."""
    try:
        return sessao in _sessoes(pastas).read_text(encoding="utf-8").split()
    except OSError:
        return False


def guardar_sessao(sessao: str, pastas: dict[str, Path]) -> None:
    if sessao and not sessao_e_do_usuario(sessao, pastas):
        with open(_sessoes(pastas), "a", encoding="utf-8") as f:
            f.write(sessao + "\n")


def ambiente(pastas: dict[str, Path], client_secrets: str | None = None,
             canal: str | None = None) -> dict[str, str]:
    """As variáveis que apontam os scripts do pacote para a pasta deste usuário.
    Sem YT_BR_TOKEN: cada canal usa o próprio token, na pasta dele."""
    env = {
        "YT_BR_DIR": str(pastas["dados"]),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    if canal:
        env["YT_BR_CANAL"] = canal     # o canal ativo desta conversa, sem mexer nas outras
    # O client_secrets é do SEU app (um só para todos); o token é de cada usuário.
    segredo = client_secrets or os.environ.get("YT_BR_CLIENT_SECRETS")
    if segredo:
        env["YT_BR_CLIENT_SECRETS"] = segredo
    return env


def _dentro(caminho: str, raiz: Path, cwd: Path) -> bool:
    p = Path(os.path.expanduser(caminho))
    if not p.is_absolute():
        p = cwd / p
    try:
        p.resolve().relative_to(raiz.resolve())
        return True
    except ValueError:
        return False


def checar(ferramenta: str, entrada: dict[str, Any], pastas: dict[str, Path],
           base: Path, permitir_envio: bool = False) -> str | None:
    """None quando pode; senão, o motivo da recusa (o agente lê e segue sem aquilo)."""
    if ferramenta not in FERRAMENTAS:
        return f"A ferramenta {ferramenta} não está liberada neste app."
    if ferramenta in ("Skill", "WebSearch"):
        return None
    cwd = pastas["trabalho"]
    if ferramenta == "Bash":
        cmd = str(entrada.get("command", ""))
        if CREDENCIAL.search(cmd):
            return "Credenciais não são lidas nem copiadas; os scripts as acham sozinhos."
        if AMBIENTE.search(cmd):
            return "As variáveis de ambiente do servidor não são mostradas."
        if AUTH.search(cmd):
            return "A conexão do canal com o YouTube é feita pelo botão do app, não pela conversa."
        if ENVIO.search(cmd) and not permitir_envio:
            return "Enviar vídeo ao YouTube não está liberado para este usuário no app."
        # Qualquer menção à base de usuários precisa ser a pasta deste usuário.
        base_txt = str(base.resolve())
        for m in re.finditer(re.escape(base_txt) + r"[/\\]?([^\s/\\'\"]*)", cmd):
            if m.group(1) != pastas["raiz"].name:
                return "Esse caminho é de outro usuário."
        if re.search(r"(^|[\s;&|(=\"'])~", cmd) or "$HOME" in cmd:
            return "A pasta pessoal do servidor não é do usuário; use a pasta atual."
        return None
    caminhos = [str(entrada[c]) for c in CAMPOS_DE_CAMINHO if entrada.get(c)]
    for c in caminhos:
        if CREDENCIAL.search(c):
            return "Credenciais não são lidas nem copiadas."
        no_usuario = _dentro(c, pastas["raiz"], cwd)
        no_pacote = _dentro(c, PACOTE, cwd)
        if ferramenta in ESCRITA and not no_usuario:
            return "Só dá para gravar na pasta deste usuário."
        if ferramenta in SO_LEITURA and not (no_usuario or no_pacote):
            return "Só dá para ler a pasta deste usuário e as skills do pacote."
    if ferramenta in ESCRITA and not caminhos:
        return "Diga o arquivo a gravar."
    return None


def montar_opcoes(usuario: str, base: str | os.PathLike | None = None, *,
                  permitir_envio: bool = False, client_secrets: str | None = None,
                  modelo: str | None = None, max_turnos: int = 40,
                  limite_usd: float | None = None, sessao: str | None = None,
                  canal: str | None = None) -> dict[str, Any]:
    """Os argumentos do ClaudeAgentOptions, sem importar o SDK (fácil de testar)."""
    pastas = pastas_do_usuario(usuario, base)
    if canal and not canal_existe(pastas, canal):
        raise CanalInvalido(f"o usuário {usuario} não tem o canal {canal!r}")
    base_res = pastas["raiz"].parent

    async def guarda(ferramenta: str, entrada: dict[str, Any], _contexto: Any):
        from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny
        motivo = checar(ferramenta, entrada, pastas, base_res, permitir_envio)
        if motivo:
            return PermissionResultDeny(message=motivo)
        return PermissionResultAllow()

    op: dict[str, Any] = {
        "cwd": str(pastas["trabalho"]),
        "plugins": [{"type": "local", "path": str(PACOTE)}],
        # Nada das configurações pessoais do servidor (~/.claude) entra na sessão
        # do usuário: só as skills deste pacote.
        "setting_sources": [],
        "skills": "all",
        "tools": list(FERRAMENTAS),
        # Nada pré-aprovado: toda ferramenta passa pela guarda a cada uso.
        "can_use_tool": guarda,
        "env": ambiente(pastas, client_secrets, canal),
        "system_prompt": {"type": "preset", "preset": "claude_code", "append": instrucoes(canal)},
        "max_turns": max_turnos,
    }
    if modelo:
        op["model"] = modelo
    if limite_usd:
        op["max_budget_usd"] = limite_usd
    if sessao:
        op["resume"] = sessao
    return op


def opcoes(usuario: str, base: str | os.PathLike | None = None, **kw):
    """O ClaudeAgentOptions pronto para o query() do SDK."""
    try:
        from claude_agent_sdk import ClaudeAgentOptions
    except ImportError:
        raise SystemExit("Falta o SDK: python -m pip install claude-agent-sdk") from None
    return ClaudeAgentOptions(**montar_opcoes(usuario, base, **kw))


async def _uma_mensagem(texto: str):
    # O can_use_tool do SDK exige a conversa em modo de fluxo (streaming).
    yield {"type": "user", "message": {"role": "user", "content": texto}}


async def conversar(usuario: str, mensagem: str, base: str | os.PathLike | None = None, *,
                    sessao: str | None = None,
                    ao_receber: Callable[[str], Awaitable[None] | None] | None = None,
                    **kw) -> dict[str, Any]:
    """Manda uma mensagem ao agente deste usuário e devolve a resposta final.

    canal="nome" prende a conversa naquele canal (recomendado no app: a tela
    do canal abre a conversa do canal). Sem canal, o agente pergunta qual.

    Volta {"texto", "sessao", "custo_usd", "erro"}. Passe "sessao" na próxima
    chamada para continuar a mesma conversa. "ao_receber" recebe cada trecho de
    texto conforme chega (para mostrar na tela do app enquanto o agente trabalha).
    """
    saida: dict[str, Any] = {"texto": "", "sessao": sessao, "custo_usd": None, "erro": None}
    pastas = pastas_do_usuario(usuario, base)
    canal = kw.get("canal")
    if canal and not canal_existe(pastas, canal):
        saida["erro"] = "canal_inexistente"
        return saida
    if sessao and not sessao_e_do_usuario(sessao, pastas):
        saida["erro"] = "sessao_de_outro_usuario"
        saida["sessao"] = None
        return saida
    op = opcoes(usuario, base, sessao=sessao, **kw)
    from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, query

    partes: list[str] = []
    try:
        async for msg in query(prompt=_uma_mensagem(mensagem), options=op):
            if isinstance(msg, AssistantMessage):
                for bloco in msg.content:
                    if isinstance(bloco, TextBlock) and bloco.text:
                        partes.append(bloco.text)
                        if ao_receber:
                            r = ao_receber(bloco.text)
                            if asyncio.iscoroutine(r):
                                await r
            elif isinstance(msg, ResultMessage):
                saida["sessao"] = msg.session_id
                guardar_sessao(msg.session_id, pastas)
                saida["custo_usd"] = msg.total_cost_usd
                if msg.is_error:
                    saida["erro"] = msg.subtype
                if msg.result:
                    saida["texto"] = msg.result
    except Exception as e:  # o app decide o que mostrar; aqui só não derruba
        saida["erro"] = f"{type(e).__name__}: {e}"
    if not saida["texto"]:
        saida["texto"] = "\n".join(partes)
    return saida


# ------------------------------------------------ telas do app, sem gastar Claude
# Estas funções rodam os scripts do pacote direto (sem o agente), para o app
# desenhar telas: lista de canais, painel, criar canal, conectar ao YouTube.

def rodar_script(usuario: str, skill: str, script: str, args: list[str],
                 base: str | os.PathLike | None = None, canal: str | None = None,
                 timeout: int = 900) -> subprocess.CompletedProcess:
    pastas = pastas_do_usuario(usuario, base)
    env = dict(os.environ, **ambiente(pastas, canal=canal))
    env.pop("YT_BR_TOKEN", None)
    if not canal:
        env.pop("YT_BR_CANAL", None)
    caminho = SCRIPTS / skill / script
    return subprocess.run([sys.executable, str(caminho), *args], cwd=str(pastas["trabalho"]),
                          env=env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def _json(r: subprocess.CompletedProcess, padrao: Any = None) -> Any:
    try:
        return json.loads(r.stdout)
    except ValueError:
        return padrao


def canais_do_usuario(usuario: str, base: str | os.PathLike | None = None) -> list[dict]:
    """Os canais do usuário, com nicho, @ e se a API do YouTube está ligada em cada um."""
    lista = _json(rodar_script(usuario, "yt-canais", "canais.py", ["listar", "--json"], base), []) or []
    ligados = {c["canal"]: c for c in
               (_json(rodar_script(usuario, "yt-auditoria", "youtube_api.py",
                                   ["conectados", "--json"], base), []) or [])}
    for c in lista:
        info = ligados.get(c.get("nome"), {})
        c["api"] = bool(info.get("conectado"))
        c["youtube_titulo"] = info.get("youtube_titulo", "")
        c.pop("pasta", None)            # caminho do servidor não vai para a tela
    return lista


def criar_canal(usuario: str, nome: str, *, nicho: str | None = None, arroba: str | None = None,
                tipo: str | None = None, base: str | os.PathLike | None = None) -> dict:
    """Cria um canal para o usuário. Volta {"ok", "canal", "mensagem"}."""
    if not ID_VALIDO.match(nome or ""):
        raise CanalInvalido("nome do canal: letras minúsculas, números, - e _ (ex.: cozinha-da-bia)")
    args = ["criar", nome]
    for opc, val in (("--nicho", nicho), ("--arroba", arroba), ("--tipo", tipo)):
        if val:
            args += [opc, val]
    r = rodar_script(usuario, "yt-canais", "canais.py", args, base)
    return {"ok": r.returncode == 0, "canal": nome, "mensagem": (r.stdout + r.stderr).strip()}


def painel_do_usuario(usuario: str, base: str | os.PathLike | None = None,
                      atualizar: bool = False) -> list[dict]:
    """Um cartão por canal: o que fazer agora, vídeos, atraso, melhores vídeos,
    temas pedidos nos comentários e pautas do nicho. atualizar=True baixa os
    dados públicos de novo (yt-dlp; demora alguns minutos)."""
    args = ["--json"] + (["--atualizar"] if atualizar else [])
    return _json(rodar_script(usuario, "yt-canais", "painel.py", args, base), []) or []


# ------------------------------------------------ botão "Conectar meu canal"
# O Google devolve o usuário para o SEU endereço com ?code=...&state=...
# O state é assinado: na volta, ele diz de que usuário e de que canal é a
# conexão, e ninguém consegue trocar por outro.

def _segredo() -> bytes:
    s = os.environ.get("YT_AGENT_SEGREDO", "")
    if len(s) < 32:
        raise RuntimeError("Defina YT_AGENT_SEGREDO com 32 caracteres ou mais (um texto aleatório só seu).")
    return s.encode()


def _assinar(dados: str) -> str:
    return hmac.new(_segredo(), dados.encode(), hashlib.sha256).hexdigest()[:32]


def criar_state(usuario: str, canal: str, validade_s: int = 900) -> str:
    dados = f"{usuario}.{canal}.{int(time.time()) + validade_s}.{secrets.token_hex(8)}"
    return f"{dados}.{_assinar(dados)}"


def ler_state(state: str) -> tuple[str, str]:
    """(usuario, canal) de um state válido; ValueError se foi mexido ou venceu."""
    partes = (state or "").split(".")
    if len(partes) != 5:
        raise ValueError("state inválido")
    dados, assinatura = ".".join(partes[:4]), partes[4]
    if not hmac.compare_digest(_assinar(dados), assinatura):
        raise ValueError("state adulterado")
    if int(partes[2]) < time.time():
        raise ValueError("state vencido: comece a conexão de novo")
    return partes[0], partes[1]


def conectar_canal_url(usuario: str, canal: str, redirect: str, *, upload: bool = False,
                       base: str | os.PathLike | None = None) -> str:
    """O endereço do Google para o botão "Conectar meu canal"."""
    pastas = pastas_do_usuario(usuario, base)
    if not canal_existe(pastas, canal):
        raise CanalInvalido(f"o usuário {usuario} não tem o canal {canal!r}")
    args = ["auth", "--canal", canal, "--redirect", redirect, "--state",
            criar_state(usuario, canal), "--json"] + (["--upload"] if upload else [])
    r = rodar_script(usuario, "yt-auditoria", "youtube_api.py", args, base)
    d = _json(r)
    if not d or "url" not in d:
        raise RuntimeError((r.stderr or r.stdout).strip() or "não consegui montar o endereço")
    return d["url"]


def finalizar_conexao(state: str, code: str, redirect: str, *, upload: bool = False,
                      base: str | os.PathLike | None = None) -> dict:
    """Chame na rota de retorno do Google. Grava a autorização na pasta do canal
    certo e volta {"usuario", "canal", "conectado", "youtube", "avisos"}."""
    usuario, canal = ler_state(state)
    args = ["auth", "--canal", canal, "--code", code, "--redirect", redirect, "--json"] + \
        (["--upload"] if upload else [])
    r = rodar_script(usuario, "yt-auditoria", "youtube_api.py", args, base)
    d = _json(r) or {"conectado": False, "erro": (r.stderr or r.stdout).strip()[-500:]}
    d.update(usuario=usuario, canal=canal)
    return d


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Testa o agente de YouTube de um usuário do seu app.")
    ap.add_argument("mensagem", help='o que o usuário pede, ex.: "audite o canal @exemplo"')
    ap.add_argument("--usuario", required=True, help="id do usuário no seu app (minúsculas, números, - e _)")
    ap.add_argument("--base", default=None, help=f"pasta de todos os usuários (padrão: {BASE_PADRAO})")
    ap.add_argument("--canal", default=None, help="prende a conversa num canal do usuário")
    ap.add_argument("--sessao", default=None, help="continua uma conversa anterior")
    ap.add_argument("--modelo", default=None)
    ap.add_argument("--limite-usd", type=float, default=None, help="para a conversa ao gastar isto")
    ap.add_argument("--permitir-envio", action="store_true",
                    help="libera o envio de rascunho ao YouTube para este usuário")
    a = ap.parse_args(argv)
    try:
        r = asyncio.run(conversar(
            a.usuario, a.mensagem, a.base, sessao=a.sessao, modelo=a.modelo, canal=a.canal,
            limite_usd=a.limite_usd, permitir_envio=a.permitir_envio,
            ao_receber=lambda t: print(t, flush=True)))
    except UsuarioInvalido as e:
        print(e, file=sys.stderr)
        return 2
    print("\n---")
    print(f"sessão: {r['sessao']}  (use --sessao para continuar)")
    if r["custo_usd"] is not None:
        print(f"custo: US$ {r['custo_usd']:.4f}")
    if r["erro"]:
        print(f"erro: {r['erro']}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
