"""Multicanal na API do YouTube: cada canal tem a própria autorização.

Uma pessoa com três canais autoriza três vezes (na tela do Google ela escolhe
qual canal), e cada token fica na pasta do seu canal. Um nunca lê o do outro.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "skills" / "yt-auditoria"))
sys.path.insert(0, str(RAIZ / "skills" / "yt-canais"))
import canais  # noqa: E402
import youtube_api as api_mod  # noqa: E402

API = RAIZ / "skills" / "yt-auditoria" / "youtube_api.py"
CANAIS = RAIZ / "skills" / "yt-canais" / "canais.py"


@pytest.fixture
def base(tmp_path, monkeypatch):
    b = tmp_path / "yt"
    monkeypatch.setenv("YT_BR_DIR", str(b))
    for v in ("YT_BR_TOKEN", "YT_BR_CANAL"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(api_mod, "_CANAL", None)
    monkeypatch.setattr(api_mod, "TOKEN_ANTIGO", str(tmp_path / "antigo" / "token.json"))
    monkeypatch.setattr(api_mod, "repositorio_de", lambda c: None)
    return b


def criar(*nomes, **kw):
    for n in nomes:
        subprocess.run([sys.executable, str(CANAIS), "criar", n, "--nicho", "games"],
                       check=True, capture_output=True, env=dict(os.environ))


def test_cada_canal_tem_o_proprio_token(base):
    criar("lia", "bia")
    assert api_mod.caminho_token("lia") == os.path.join(canais.pasta("lia"), "token.json")
    assert api_mod.caminho_token("bia") == os.path.join(canais.pasta("bia"), "token.json")
    api_mod.gravar_token({"access_token": "da-lia"}, "lia")
    assert api_mod.ler_token("lia") == {"access_token": "da-lia"}
    assert api_mod.ler_token("bia") is None              # o da lia não vale para a bia


def test_sem_canal_vale_o_ativo_e_o_canal_da_conversa(base, monkeypatch):
    criar("lia", "bia")
    canais._gravar_ativo("bia")
    assert api_mod.caminho_token().endswith(os.path.join("bia", "token.json"))
    monkeypatch.setenv("YT_BR_CANAL", "lia")
    assert api_mod.caminho_token().endswith(os.path.join("lia", "token.json"))


def test_canal_que_nao_existe_e_avisado(base):
    criar("lia")
    with pytest.raises(api_mod.CanalNaoEncontrado):
        api_mod.caminho_token("fantasma")


def test_token_antigo_so_serve_com_um_canal(base):
    os.makedirs(os.path.dirname(api_mod.TOKEN_ANTIGO))
    Path(api_mod.TOKEN_ANTIGO).write_text('{"access_token": "antigo"}')
    criar("lia")
    assert api_mod.caminho_token() == api_mod.TOKEN_ANTIGO          # quem já usava não perde o acesso
    assert api_mod.caminho_token(gravar=True).endswith(os.path.join("lia", "token.json"))
    criar("bia")
    assert api_mod.caminho_token("bia") != api_mod.TOKEN_ANTIGO     # com dois, nunca adivinha


def test_yt_br_token_continua_valendo_mais_que_tudo(base, monkeypatch, tmp_path):
    criar("lia")
    monkeypatch.setenv("YT_BR_TOKEN", str(tmp_path / "fixo.json"))
    assert api_mod.caminho_token("lia") == str(tmp_path / "fixo.json")


def test_registrar_avisa_canal_errado_e_token_repetido(base):
    criar("lia", "bia")
    meta = canais.ler_meta("lia")
    meta["arroba"] = "@liaexplica"
    canais._gravar_meta("lia", meta)
    info = {"id": "UC1", "titulo": "Bia Games", "arroba": "@biagames"}
    avisos = api_mod.registrar_canal("lia", info)
    assert any("@liaexplica" in a for a in avisos)
    assert canais.ler_meta("lia")["youtube_id"] == "UC1"
    avisos = api_mod.registrar_canal("bia", info)                   # o mesmo canal do YouTube de novo
    assert any("mesmo canal do YouTube que 'lia'" in a for a in avisos)
    assert canais.ler_meta("bia")["arroba"] == "@biagames"          # sem @, ganha o da autorização


def test_conectados_mostra_cada_canal(base):
    criar("lia", "bia")
    api_mod.gravar_token({"access_token": "x"}, "bia")
    estado = {c["canal"]: c["conectado"] for c in api_mod.conectados()}
    assert estado == {"lia": False, "bia": True}


def test_auth_com_varios_canais_e_nenhum_ativo_pede_qual(base, tmp_path):
    criar("lia", "bia")
    (base / "ativo").unlink()
    env = dict(os.environ)
    env.pop("YT_BR_CANAL", None)
    r = subprocess.run([sys.executable, str(API), "auth"], capture_output=True, text=True, env=env)
    assert r.returncode == 2 and "--canal" in r.stderr


def test_auth_json_da_a_url_com_retorno_e_state(base, tmp_path):
    criar("lia")
    sec = tmp_path / "s.json"
    sec.write_text('{"installed": {"client_id": "cid", "client_secret": "cs"}}')
    env = dict(os.environ, YT_BR_CLIENT_SECRETS=str(sec))
    r = subprocess.run([sys.executable, str(API), "auth", "--canal", "lia", "--redirect",
                        "https://app.exemplo/volta", "--state", "abc", "--json"],
                       capture_output=True, text=True, env=env)
    d = json.loads(r.stdout)
    assert d["canal"] == "lia" and "state=abc" in d["url"] and "app.exemplo" in d["url"]
