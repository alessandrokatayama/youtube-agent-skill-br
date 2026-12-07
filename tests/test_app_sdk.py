"""app/youtube_agent.py: o pacote dentro do app de outra pessoa, pelo Claude Agent SDK.

O que importa aqui é que um usuário do app nunca alcança os dados, as
credenciais ou a conversa de outro, nem a chave da API do servidor.
"""
import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
import youtube_agent as ya  # noqa: E402


@pytest.fixture
def base(tmp_path):
    return tmp_path / "usuarios"


@pytest.fixture
def joao(base):
    return ya.pastas_do_usuario("joao", base)


def checar(ferr, entrada, pastas, base, **kw):
    return ya.checar(ferr, entrada, pastas, Path(base).resolve(), **kw)


# --- pastas e ambiente -------------------------------------------------------

@pytest.mark.parametrize("ruim", ["../maria", "Joao", "", "a/b", "joao maria", ".", "x" * 65, None])
def test_id_de_usuario_que_escaparia_da_pasta_e_recusado(base, ruim):
    with pytest.raises(ya.UsuarioInvalido):
        ya.pastas_do_usuario(ruim, base)


def test_cada_usuario_tem_a_propria_pasta(base):
    a = ya.pastas_do_usuario("joao", base)
    b = ya.pastas_do_usuario("maria-2", base)
    assert a["dados"].is_dir() and a["trabalho"].is_dir()
    assert a["raiz"] != b["raiz"] and a["raiz"].parent == b["raiz"].parent


def test_ambiente_aponta_os_scripts_para_a_pasta_do_usuario(joao):
    env = ya.ambiente(joao, client_secrets="/srv/app/client_secrets.json")
    assert env["YT_BR_DIR"] == str(joao["dados"])
    assert "YT_BR_TOKEN" not in env              # um token por canal, na pasta de cada canal
    assert "YT_BR_CANAL" not in env
    assert env["YT_BR_CLIENT_SECRETS"] == "/srv/app/client_secrets.json"
    assert ya.ambiente(joao, canal="bolo")["YT_BR_CANAL"] == "bolo"


def test_opcoes_carregam_o_pacote_como_plugin_e_isolam_o_servidor(base):
    op = ya.montar_opcoes("joao", base, limite_usd=0.5, sessao=None)
    assert op["plugins"] == [{"type": "local", "path": str(RAIZ)}]
    assert (RAIZ / ".claude-plugin" / "plugin.json").is_file()
    assert op["setting_sources"] == []          # nada do ~/.claude do servidor
    assert op["skills"] == "all"
    assert not op.get("allowed_tools")          # tudo passa pela guarda
    assert "WebFetch" not in op["tools"]
    assert op["cwd"].endswith(str(Path("joao") / "trabalho"))
    assert op["max_budget_usd"] == 0.5
    assert callable(op["can_use_tool"])


# --- a guarda ----------------------------------------------------------------

def test_le_e_grava_na_propria_pasta(joao, base):
    assert checar("Write", {"file_path": str(joao["trabalho"] / "roteiro.md")}, joao, base) is None
    assert checar("Write", {"file_path": "roteiro.md"}, joao, base) is None   # relativo = pasta de trabalho
    assert checar("Read", {"file_path": str(joao["dados"] / "canais" / "x" / "voz.md")}, joao, base) is None


def test_le_as_skills_do_pacote_mas_nao_grava_nelas(joao, base):
    skill = str(RAIZ / "skills" / "yt-roteiro" / "SKILL.md")
    assert checar("Read", {"file_path": skill}, joao, base) is None
    assert checar("Edit", {"file_path": skill}, joao, base)


def test_nao_alcanca_outro_usuario(joao, base):
    ya.pastas_do_usuario("maria", base)
    outro = str(Path(base).resolve() / "maria" / "youtube-br" / "canais")
    assert checar("Read", {"file_path": outro + "/a/voz.md"}, joao, base)
    assert checar("Glob", {"path": outro, "pattern": "**"}, joao, base)
    assert checar("Write", {"file_path": str(joao["trabalho"] / ".." / ".." / "maria" / "x")}, joao, base)
    assert checar("Bash", {"command": f"ls {outro}"}, joao, base)
    assert checar("Bash", {"command": f"ls {Path(base).resolve()}"}, joao, base)
    assert checar("Bash", {"command": f"ls {joao['dados']}"}, joao, base) is None


@pytest.mark.parametrize("cmd", [
    "cat token.json", "type client_secrets.json", "cp ../client_secret_123.json .",
    "echo $ANTHROPIC_API_KEY", "printenv", "env", "ls; env", "cat /proc/self/environ",
    "python3 -c 'import os; print(os.environ)'", "echo ${YT_BR_TOKEN}", "set",
    "cat ~/.claude/.credentials.json", "ls ~", "cat $HOME/.bashrc",
])
def test_credenciais_e_chave_do_servidor_nunca_aparecem(joao, base, cmd):
    assert checar("Bash", {"command": cmd}, joao, base)


def test_credencial_tambem_nao_e_lida_pelo_read(joao, base):
    assert checar("Read", {"file_path": str(joao["dados"] / "token.json")}, joao, base)


@pytest.mark.parametrize("cmd", [
    "python3 resultado.py --coletar @canalexemplo --json",
    f"cd {RAIZ / 'skills' / 'yt-canais'} && python3 canais.py listar",
    "python3 painel.py --atualizar",
    "env YT_BR_HOJE=2026-12-01 python3 canais.py listar",
])
def test_os_scripts_do_pacote_rodam(joao, base, cmd):
    assert checar("Bash", {"command": cmd}, joao, base) is None


def test_envio_ao_youtube_so_quando_o_app_libera(joao, base):
    cmd = "python3 youtube_api.py rascunho video.mp4 --feito-para-criancas nao --confirmo"
    assert checar("Bash", {"command": cmd}, joao, base)
    assert checar("Bash", {"command": cmd}, joao, base, permitir_envio=True) is None


def test_ferramenta_fora_da_lista_e_recusada(joao, base):
    assert checar("WebFetch", {"url": "https://exemplo.com"}, joao, base)
    assert checar("Skill", {"skill": "youtube-agent-br:yt-roteiro"}, joao, base) is None


# --- conversas ---------------------------------------------------------------

def test_conversa_de_outro_usuario_nao_e_retomada(base):
    maria = ya.pastas_do_usuario("maria", base)
    ya.guardar_sessao("sessao-da-maria", maria)
    r = asyncio.run(ya.conversar("joao", "oi", base, sessao="sessao-da-maria"))
    assert r["erro"] == "sessao_de_outro_usuario" and r["sessao"] is None
    assert ya.sessao_e_do_usuario("sessao-da-maria", maria)


def test_guardar_sessao_nao_repete(joao):
    ya.guardar_sessao("s1", joao)
    ya.guardar_sessao("s1", joao)
    assert (joao["raiz"] / "sessoes.txt").read_text().split() == ["s1"]


@pytest.mark.skipif(importlib.util.find_spec("claude_agent_sdk") is None,
                    reason="claude-agent-sdk não instalado")
def test_opcoes_aceitas_pelo_sdk_e_guarda_responde(base):
    from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny
    op = ya.opcoes("joao", base)
    guarda = op.can_use_tool
    assert isinstance(asyncio.run(guarda("Bash", {"command": "printenv"}, None)), PermissionResultDeny)
    assert isinstance(asyncio.run(guarda("Skill", {}, None)), PermissionResultAllow)


# --- multicanal --------------------------------------------------------------

@pytest.fixture
def dois_canais(base, monkeypatch):
    monkeypatch.delenv("YT_BR_CANAL", raising=False)
    monkeypatch.delenv("YT_BR_TOKEN", raising=False)
    assert ya.criar_canal("joao", "bolo-da-bia", nicho="culinária", arroba="@bolodabia", base=base)["ok"]
    assert ya.criar_canal("joao", "joao-games", nicho="games", base=base)["ok"]
    return base


def test_canais_e_painel_do_usuario_sem_gastar_claude(dois_canais):
    lista = ya.canais_do_usuario("joao", dois_canais)
    assert sorted(c["nome"] for c in lista) == ["bolo-da-bia", "joao-games"]
    assert all(c["api"] is False and "pasta" not in c for c in lista)
    cartoes = {c["canal"]: c for c in ya.painel_do_usuario("joao", dois_canais)}
    assert cartoes["bolo-da-bia"]["nicho"] == "culinaria"
    assert cartoes["joao-games"]["nicho"] == "games"
    assert cartoes["bolo-da-bia"]["arroba"] == "@bolodabia" and cartoes["bolo-da-bia"]["acao"]
    # outro usuário não vê os canais do joão
    assert ya.canais_do_usuario("maria", dois_canais) == []


def test_criar_canal_recusa_nome_que_vira_caminho(base):
    with pytest.raises(ya.CanalInvalido):
        ya.criar_canal("joao", "../maria", base=base)


def test_conversa_presa_num_canal(dois_canais):
    op = ya.montar_opcoes("joao", dois_canais, canal="joao-games")
    assert op["env"]["YT_BR_CANAL"] == "joao-games"
    assert "joao-games" in op["system_prompt"]["append"]
    with pytest.raises(ya.CanalInvalido):
        ya.montar_opcoes("joao", dois_canais, canal="canal-da-maria")
    r = asyncio.run(ya.conversar("joao", "oi", dois_canais, canal="nao-existe"))
    assert r["erro"] == "canal_inexistente"


def test_canal_fixo_da_conversa_vale_mais_que_o_ativo(dois_canais):
    r = ya.rodar_script("joao", "yt-canais", "canais.py", ["usar", "bolo-da-bia"], dois_canais)
    assert r.returncode == 0
    r = ya.rodar_script("joao", "yt-canais", "canais.py", ["ativo"], dois_canais, canal="joao-games")
    assert r.stdout.startswith("joao-games")
    # a conversa presa num canal não troca o ativo das outras
    r = ya.rodar_script("joao", "yt-canais", "canais.py", ["usar", "bolo-da-bia"], dois_canais, canal="joao-games")
    assert r.returncode == 1
    r = ya.rodar_script("joao", "yt-canais", "canais.py", ["ativo"], dois_canais)
    assert r.stdout.startswith("bolo-da-bia")


def test_agente_nao_conecta_canal_pela_conversa(joao, base):
    assert checar("Bash", {"command": "python3 youtube_api.py auth --canal x --code 4/abc"}, joao, base)
    assert checar("Bash", {"command": "python3 youtube_api.py videos --canal x --json"}, joao, base) is None


# --- botão "Conectar meu canal" ----------------------------------------------

@pytest.fixture
def segredo(monkeypatch):
    monkeypatch.setenv("YT_AGENT_SEGREDO", "s" * 40)


def test_state_diz_usuario_e_canal_e_nao_aceita_troca(segredo):
    st = ya.criar_state("joao", "bolo-da-bia")
    assert ya.ler_state(st) == ("joao", "bolo-da-bia")
    adulterado = st.replace("joao", "maria", 1)
    with pytest.raises(ValueError):
        ya.ler_state(adulterado)
    with pytest.raises(ValueError):
        ya.ler_state("lixo")
    vencido = ya.criar_state("joao", "bolo-da-bia", validade_s=-1)
    with pytest.raises(ValueError):
        ya.ler_state(vencido)


def test_sem_segredo_o_app_nao_cria_state(monkeypatch):
    monkeypatch.setenv("YT_AGENT_SEGREDO", "curto")
    with pytest.raises(RuntimeError):
        ya.criar_state("joao", "x")


def test_url_de_conexao_leva_o_retorno_do_app_e_o_state(dois_canais, segredo, tmp_path, monkeypatch):
    sec = tmp_path / "fora" / "client_secrets.json"
    sec.parent.mkdir()
    sec.write_text('{"web": {"client_id": "cid", "client_secret": "cs"}}')
    monkeypatch.setenv("YT_BR_CLIENT_SECRETS", str(sec))
    url = ya.conectar_canal_url("joao", "bolo-da-bia", "https://meuapp.com/volta", base=dois_canais)
    assert "redirect_uri=https%3A%2F%2Fmeuapp.com%2Fvolta" in url and "state=joao.bolo-da-bia." in url
    with pytest.raises(ya.CanalInvalido):
        ya.conectar_canal_url("joao", "canal-de-outro", "https://meuapp.com/volta", base=dois_canais)
