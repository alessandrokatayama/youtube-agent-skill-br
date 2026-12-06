"""Endurecimento (1.7.0): id de vídeo validado no thumb.py, YT_BR_DIR validado
no canais.py, e o painel.py escapando todo dado de canal no HTML."""

import io
import os
from contextlib import contextmanager

from conftest import carregar

thumb = carregar("yt-titulo/thumb.py")
canais = carregar("yt-canais/canais.py")
painel = carregar("yt-canais/painel.py")


# ---------- thumb.py: só baixa id válido ----------

@contextmanager
def urlopen_falso(monkeypatch):
    """urlopen que registra as URLs e devolve bytes falsos, sem rede."""
    chamadas = []

    class Resposta(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def falso(url, timeout=20):
        chamadas.append(url)
        return Resposta(b"fake-jpg")

    monkeypatch.setattr(thumb.urllib.request, "urlopen", falso)
    yield chamadas


def test_baixar_so_id_valido(tmp_path, monkeypatch):
    videos = [("abc12345678", "t", 0), ("../etc/passwd", "t", 0), ("curto", "t", 0),
              ("id com espaco", "t", 0), ("a" * 21, "t", 0), ("dQw4w9WgXcQ", "t", 0)]
    with urlopen_falso(monkeypatch) as chamadas:
        feitos = thumb.baixar(videos, tmp_path)
    assert feitos == 2
    assert len(chamadas) == 2 and all("abc12345678" in u or "dQw4w9WgXcQ" in u for u in chamadas)
    assert (tmp_path / "abc12345678.jpg").exists() and (tmp_path / "dQw4w9WgXcQ.jpg").exists()
    assert len(list(tmp_path.glob("*.jpg"))) == 2
    assert not (tmp_path / "passwd").exists()


def test_baixar_avisa_do_id_invalido(tmp_path, monkeypatch, capsys):
    with urlopen_falso(monkeypatch):
        thumb.baixar([("../x", "t", 0)], tmp_path)
    assert "id inválido" in capsys.readouterr().err


# ---------- canais.py: YT_BR_DIR precisa ser absoluto ----------

def test_base_dir_relativo_volta_o_padrao(monkeypatch, capsys):
    monkeypatch.setenv("YT_BR_DIR", "relativo")
    assert canais.base_dir() == os.path.expanduser("~/.claude/youtube-br")
    assert "inválido" in capsys.readouterr().err


def test_base_dir_vazio_volta_o_padrao(monkeypatch):
    monkeypatch.setenv("YT_BR_DIR", "")
    assert canais.base_dir() == os.path.expanduser("~/.claude/youtube-br")


def test_base_dir_absoluto_vale(tmp_path, monkeypatch):
    monkeypatch.setenv("YT_BR_DIR", str(tmp_path))
    assert canais.base_dir() == str(tmp_path)


# ---------- painel.py: dado de canal nunca entra cru no HTML ----------

def test_painel_escapa_titulo_e_nome_maliciosos():
    d = {"nome": "<script>alert(1)</script>", "meta": {"arroba": "@x\"><img src=x onerror=alert(2)>",
         "tipo": "pessoal", "nicho": "culinaria"}, "nicho": "culinaria", "nicho_nome": "<b>oi</b>",
         "cuidados": ["<script>rouba</script>"], "faixas": {"ok": 30, "forte": 40, "origem": "x"},
         "tem_voz": True, "analise": None, "conferencia": None, "temas": [{"tema": "<img src=x>", "pedidos": 2}],
         "historico": 0, "acao": "Faça <a href=\"http://x\">isso</a>", "atualizado": None}
    html = painel.bloco(d)
    assert "<script>" not in html and "<img" not in html and "<a href" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "&lt;img src=x&gt;" in html
