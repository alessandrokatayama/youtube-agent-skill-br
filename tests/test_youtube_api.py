"""youtube_api.py: tudo com mocks, sem rede e sem credencial de verdade."""

import io

import pytest

from conftest import carregar

api_mod = carregar("yt-auditoria/youtube_api.py")


def fake_api(monkeypatch, falhas=None):
    """Api com secrets/token falsos e http_json falso (registra as URLs)."""
    monkeypatch.setattr(api_mod, "ler_secrets",
                        lambda: {"client_id": "id.apps.googleusercontent.com", "client_secret": "segredo"})
    monkeypatch.setattr(api_mod, "ler_token",
                        lambda: {"access_token": "tok", "refresh_token": "ref",
                                 "scope": "youtube.readonly yt-analytics.readonly"})
    monkeypatch.setattr(api_mod, "gravar_token", lambda t, *a, **k: "/tmp/token.json")
    chamadas = []
    estado = {"n": 0}

    def falso(metodo, url, dados=None, cabecalhos=None):
        chamadas.append((metodo, url))
        if falhas:
            return falhas(metodo, url, dados, estado)
        if "channels?" in url:
            return {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU123"}},
                               "snippet": {"title": "Canal"}}]}
        if "playlistItems?" in url:
            return {"items": [{"contentDetails": {"videoId": "aaa11111111"}},
                              {"contentDetails": {"videoId": "bbb22222222"}}]}
        if "videos?" in url:
            return {"items": [
                {"id": "aaa11111111", "snippet": {"title": "V1", "publishedAt": "2026-01-01T00:00:00Z"},
                 "contentDetails": {"duration": "PT10M"}, "statistics": {"viewCount": "1000", "likeCount": "50",
                                                                          "commentCount": "5"}},
                {"id": "bbb22222222", "snippet": {"title": "V2", "publishedAt": "2026-01-02T00:00:00Z"},
                 "contentDetails": {"duration": "PT5M"}, "statistics": {"viewCount": "2000", "likeCount": "10",
                                                                         "commentCount": "0"}}]}
        if "commentThreads?" in url:
            return {"items": [{"snippet": {"topLevelComment": {"snippet": {
                "authorDisplayName": "ana", "textDisplay": "Ótimo vídeo!", "likeCount": 3,
                "publishedAt": "2026-01-03T00:00:00Z"}}}}]}
        if "reports?" in url:
            return {"rows": [["bbb22222222", "2000", "300.5", "62.3"]]}
        if "oauth2.googleapis.com/token" in url:
            return {"access_token": "tok2", "expires_in": 3600}
        raise AssertionError(f"URL não esperada: {url}")

    monkeypatch.setattr(api_mod, "http_json", falso)
    return api_mod.Api(), chamadas


def test_url_de_autorizacao_tem_escopo_de_leitura():
    url = api_mod.url_autorizacao("id.apps.googleusercontent.com", api_mod.LEITURA)
    assert "client_id=id.apps.googleusercontent.com" in url
    assert "youtube.readonly" in url and "yt-analytics.readonly" in url
    assert "localhost" in url and "access_type=offline" in url


def test_videos_do_canal_segue_playlist_de_envios(monkeypatch):
    api, chamadas = fake_api(monkeypatch)
    vs = api.videos_do_canal()
    assert [v["id"] for v in vs] == ["aaa11111111", "bbb22222222"]
    assert vs[0]["views"] == 1000 and vs[0]["likes"] == 50 and vs[1]["comentarios"] == 0
    assert "channels?" in chamadas[0][1] and "playlistItems?" in chamadas[1][1]
    assert "videos?" in chamadas[2][1]


def test_comentarios_e_analytics_parseiam(monkeypatch):
    api, _ = fake_api(monkeypatch)
    cs = api.comentarios("aaa11111111")
    assert cs[0]["autor"] == "ana" and cs[0]["curtidas"] == 3
    an = api.analytics("bbb22222222")
    assert an["views"] == 2000 and an["duracao_media_s"] == 300.5 and an["porcentagem_media"] == 62.3


def test_401_renova_o_token_e_tenta_de_novo(monkeypatch):
    estado = {"n": 0}

    def falhas(metodo, url, dados, estado):
        if "videos?" in url and estado["n"] == 0:
            estado["n"] += 1
            raise api_mod.ApiError(401, "unauthorized")
        return None

    def falso(metodo, url, dados=None, cabecalhos=None):
        r = falhas(metodo, url, dados, estado)
        if r is not None:
            return r
        if "oauth2.googleapis.com/token" in url:
            return {"access_token": "tok2", "expires_in": 3600}
        return {"items": [{"id": "aaa11111111", "snippet": {"title": "V1", "publishedAt": "2026-01-01T00:00:00Z"},
                           "contentDetails": {"duration": "PT1M"},
                           "statistics": {"viewCount": "7", "likeCount": "0", "commentCount": "0"}}]}

    monkeypatch.setattr(api_mod, "ler_secrets",
                        lambda: {"client_id": "id", "client_secret": "segredo"})
    monkeypatch.setattr(api_mod, "ler_token",
                        lambda: {"access_token": "velho", "refresh_token": "ref", "scope": ""})
    monkeypatch.setattr(api_mod, "gravar_token", lambda t, *a, **k: "/tmp/token.json")
    monkeypatch.setattr(api_mod, "http_json", falso)
    api = api_mod.Api()
    vs = api.detalhes_videos(["aaa11111111"])
    assert vs[0]["views"] == 7 and api.tok["access_token"] == "tok2"


def test_upload_sem_confirmo_recusa_e_nao_chama_a_rede(monkeypatch, tmp_path):
    api, chamadas = fake_api(monkeypatch)
    video = tmp_path / "v.mp4"
    video.write_bytes(b"fake")
    assert api_mod.upload_rascunho(api, str(video), "T") == 2
    assert chamadas == []


def test_upload_public_e_recusado(monkeypatch, tmp_path):
    api, chamadas = fake_api(monkeypatch)
    video = tmp_path / "v.mp4"
    video.write_bytes(b"fake")
    assert api_mod.upload_rascunho(api, str(video), "T", privacidade="public", confirmar=True) == 2
    assert chamadas == []


def test_upload_confirmado_envia_como_privado(monkeypatch, tmp_path):
    api, chamadas = fake_api(monkeypatch)
    monkeypatch.setattr(api_mod, "ler_token",
                        lambda: {"access_token": "tok", "refresh_token": "ref",
                                 "scope": "youtube.readonly youtube.upload"})
    api = api_mod.Api()

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def falso_urlopen(req, timeout=600):
        assert req.get_method() == "POST"
        assert "uploadType=multipart" in req.full_url
        assert b'"privacyStatus": "private"' in req.data
        return Resp(b'{"id": "novo12345678"}')

    monkeypatch.setattr(api_mod.urllib.request, "urlopen", falso_urlopen)
    video = tmp_path / "v.mp4"
    video.write_bytes(b"fake")
    assert api_mod.upload_rascunho(api, str(video), "T", confirmar=True) == 2          # falta "feito para crianças"
    assert api_mod.upload_rascunho(api, str(video), "T", confirmar=True, para_criancas=False) == 0


def test_sem_credencial_explica_e_sai_2(monkeypatch):
    monkeypatch.setattr(api_mod, "ler_secrets", lambda: None)
    monkeypatch.setattr(api_mod, "ler_token", lambda: None)
    with pytest.raises(SystemExit) as e:
        api_mod.Api()
    assert e.value.code == 2


def test_token_gravado_so_para_o_dono(tmp_path, monkeypatch):
    monkeypatch.setattr(api_mod, "repositorio_de", lambda c: None)       # tmp_path pode estar dentro de um repo
    import os
    import stat
    monkeypatch.setenv("YT_BR_TOKEN", str(tmp_path / "t" / "token.json"))
    caminho = api_mod.gravar_token({"access_token": "x"})
    if os.name != "nt":
        assert stat.S_IMODE(os.stat(caminho).st_mode) == 0o600


def test_upload_marca_feito_para_criancas_quando_pedido(monkeypatch, tmp_path):
    monkeypatch.setattr(api_mod, "ler_secrets", lambda: {"client_id": "c", "client_secret": "s"})
    monkeypatch.setattr(api_mod, "ler_token",
                        lambda: {"access_token": "tok", "refresh_token": "ref", "scope": "youtube.upload"})
    api = api_mod.Api()

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def falso(req, timeout=600):
        assert b'"selfDeclaredMadeForKids": true' in req.data
        return Resp(b'{"id": "novo12345678"}')
    monkeypatch.setattr(api_mod.urllib.request, "urlopen", falso)
    video = tmp_path / "v.mp4"
    video.write_bytes(b"fake")
    assert api_mod.upload_rascunho(api, str(video), "T", confirmar=True, para_criancas=True) == 0


def test_nao_grava_token_dentro_de_repositorio(tmp_path, monkeypatch):
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    monkeypatch.setenv("YT_BR_TOKEN", str(tmp_path / "repo" / "sub" / "token.json"))
    with pytest.raises(SystemExit) as e:
        api_mod.gravar_token({"access_token": "x"})
    assert e.value.code == 2 and not (tmp_path / "repo" / "sub" / "token.json").exists()


def test_gitignore_bloqueia_credenciais_e_dados():
    from conftest import RAIZ
    g = (RAIZ / ".gitignore").read_text(encoding="utf-8")
    for padrao in ("token.json", "client_secrets.json", "canal-publico.json", "comentarios.json", "acervo/"):
        assert padrao in g, padrao
