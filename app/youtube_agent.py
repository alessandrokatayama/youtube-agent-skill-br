#!/usr/bin/env python3
"""YouTube Agent SDK: as treze skills deste pacote dentro do SEU app.

Usa o Claude Agent SDK (pip install claude-agent-sdk) para rodar o agente no
servidor do seu app, com as skills carregadas direto desta pasta. Cada usuário
do app tem a própria pasta de dados e as próprias credenciais do YouTube: nada
de um usuário é lido ou gravado pelo agente de outro.

Uso no código do seu app:

    from youtube_agent import conversar
    resposta = await conversar("joao", "Audite o canal @canalexemplo")
    print(resposta["texto"])
    # continuar a mesma conversa depois:
    await conversar("joao", "Agora me dê 3 títulos", sessao=resposta["sessao"])

Uso no terminal, para testar:

    python app/youtube_agent.py --usuario joao "Crie o canal cozinha-da-bia no nicho culinária"

Onde ficam os dados (troque a base com YT_AGENT_BASE ou com base=...):

    <base>/<usuario>/youtube-br/   canais, histórico, painel (é o YT_BR_DIR)
    <base>/<usuario>/youtube-br/token.json   acesso ao canal dele, se ele conectar
    <base>/<usuario>/trabalho/     pasta onde o agente trabalha (arquivos enviados, saídas)

Segurança: o agente roda comandos (Bash) no seu servidor. A guarda deste
arquivo barra caminhos de outros usuários e a leitura das credenciais, mas não
é uma prisão completa. Em produção, rode cada usuário num contêiner próprio;
veja docs/usar-no-seu-app.md.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import re
import sys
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
# sozinhos pela variável YT_BR_TOKEN, sem o modelo ver o conteúdo.
CREDENCIAL = re.compile(r"token\.json|client_secrets?[\w.-]*\.json|\.env\b|\.credentials", re.I)
# A chave da API do SEU app está no ambiente do servidor: o agente não lista nem
# imprime variáveis de ambiente (um usuário poderia pedir "me mostre a chave").
AMBIENTE = re.compile(
    r"\$\{?\w*(KEY|TOKEN|SECRET|PASS)|ANTHROPIC|\bprintenv\b|(^|[;&|]\s*)env\s*($|[;&|])"
    r"|/proc/|os\.environ|getenv|\bexport\s+-p|\bdeclare\s+-x|\bset\s*($|[;&|])", re.I)
# Enviar vídeo ao YouTube só quando o seu app liberar para aquele usuário.
ENVIO = re.compile(r"youtube_api\.py\b[^\n]*\brascunho\b", re.I)

INSTRUCOES = (
    "Você é o assistente de YouTube do app, em português do Brasil, para canais "
    "brasileiros. Use as skills do plugin youtube-agent-br. Trabalhe só na pasta "
    "atual e na pasta de dados do usuário (variável YT_BR_DIR). Nunca leia, mostre "
    "ou copie token.json nem client_secrets.json. Nada é publicado sem o usuário: "
    "rascunho no máximo, e só quando ele pedir."
)


class UsuarioInvalido(ValueError):
    pass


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


def ambiente(pastas: dict[str, Path], client_secrets: str | None = None) -> dict[str, str]:
    """As variáveis que apontam os scripts do pacote para a pasta deste usuário."""
    env = {
        "YT_BR_DIR": str(pastas["dados"]),
        "YT_BR_TOKEN": str(pastas["dados"] / "token.json"),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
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
                  limite_usd: float | None = None, sessao: str | None = None) -> dict[str, Any]:
    """Os argumentos do ClaudeAgentOptions, sem importar o SDK (fácil de testar)."""
    pastas = pastas_do_usuario(usuario, base)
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
        "env": ambiente(pastas, client_secrets),
        "system_prompt": {"type": "preset", "preset": "claude_code", "append": INSTRUCOES},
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

    Volta {"texto", "sessao", "custo_usd", "erro"}. Passe "sessao" na próxima
    chamada para continuar a mesma conversa. "ao_receber" recebe cada trecho de
    texto conforme chega (para mostrar na tela do app enquanto o agente trabalha).
    """
    saida: dict[str, Any] = {"texto": "", "sessao": sessao, "custo_usd": None, "erro": None}
    pastas = pastas_do_usuario(usuario, base)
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Testa o agente de YouTube de um usuário do seu app.")
    ap.add_argument("mensagem", help='o que o usuário pede, ex.: "audite o canal @exemplo"')
    ap.add_argument("--usuario", required=True, help="id do usuário no seu app (minúsculas, números, - e _)")
    ap.add_argument("--base", default=None, help=f"pasta de todos os usuários (padrão: {BASE_PADRAO})")
    ap.add_argument("--sessao", default=None, help="continua uma conversa anterior")
    ap.add_argument("--modelo", default=None)
    ap.add_argument("--limite-usd", type=float, default=None, help="para a conversa ao gastar isto")
    ap.add_argument("--permitir-envio", action="store_true",
                    help="libera o envio de rascunho ao YouTube para este usuário")
    a = ap.parse_args(argv)
    try:
        r = asyncio.run(conversar(
            a.usuario, a.mensagem, a.base, sessao=a.sessao, modelo=a.modelo,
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
