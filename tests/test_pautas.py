"""pautas.py: os vídeos que explodiram no nicho. O yt-dlp é trocado por um script falso."""

import datetime
import json
import sys

import pytest
from conftest import carregar, rodar

pautas = carregar("yt-viral/pautas.py")

FALSO = r'''
import json, sys
args = sys.argv[1:]
alvo = args[-1]
if alvo.startswith("ytsearchdate"):
    print(json.dumps({"entries": [
        {"id": "estouro0001", "title": "Fiz o bolo da vovó em 10 minutos", "channel": "Pequeno", "view_count": 300000,
         "duration": 600, "channel_url": "https://www.youtube.com/@pequeno"},
        {"id": "normal00001", "title": "Bolo de cenoura simples", "channel": "Grande", "view_count": 900000,
         "duration": 600, "channel_url": "https://www.youtube.com/@grande"},
        {"id": "antigo00001", "title": "Por que o seu bolo sola?", "channel": "Medio", "view_count": 80000,
         "duration": 700, "channel_url": "https://www.youtube.com/@medio"},
        {"id": "espanhol001", "title": "Cómo hacer el pastel", "channel": "Es", "view_count": 500000,
         "duration": 600, "channel_url": "https://www.youtube.com/@es"},
        {"id": "short000001", "title": "Bolo em 30 segundos", "channel": "Pequeno", "view_count": 999999,
         "duration": 40, "channel_url": "https://www.youtube.com/@pequeno"}]}))
elif "--flat-playlist" in args:
    c = alvo.split("@")[1].split("/")[0]
    base = {"pequeno": 5000, "grande": 1000000, "medio": 10000, "es": 5000}[c]
    tit = "Cómo hacer el pan casero" if c == "es" else "Como fazer o bolo de domingo"
    print(json.dumps({"channel": c.capitalize(), "entries": [
        {"id": f"{c}{i}", "title": f"{tit} {i}", "view_count": base} for i in range(12)]}))
else:
    vid = alvo.split("v=")[1]
    print(json.dumps({"upload_date": {"estouro0001": "20261201", "antigo00001": "20260601"}.get(vid, "20261130")}))
'''


@pytest.fixture
def exe(tmp_path):
    f = tmp_path / "falso.py"
    f.write_text(FALSO, encoding="utf-8")
    return [sys.executable, str(f)]


def test_acha_o_estouro_e_deixa_de_fora_o_resto(exe):
    res, pulados = pautas.cacar(exe, ["bolo"], hoje=datetime.date(2026, 12, 6))
    ids = [r["id"] for r in res]
    assert ids == ["estouro0001"]                       # 300 mil num canal de 5 mil = 60x
    r = res[0]
    assert r["multiplo"] == 60.0 and r["mediana_canal"] == 5000 and r["idade_dias"] == 5
    assert pulados["lingua"] == 1                       # o canal em espanhol ficou de fora


def test_sem_limite_de_dias_entra_o_antigo(exe):
    res, _ = pautas.cacar(exe, ["bolo"], dias=0, hoje=datetime.date(2026, 12, 6))
    assert {r["id"] for r in res} == {"estouro0001", "antigo00001"}


def test_shorts_separados(exe):
    res, _ = pautas.cacar(exe, ["bolo"], fmt="short", hoje=datetime.date(2026, 12, 6))
    assert [r["id"] for r in res] == ["short000001"]


def test_formula_e_tracos_em_comum(exe):
    res, _ = pautas.cacar(exe, ["bolo"], dias=0, hoje=datetime.date(2026, 12, 6))
    comum = pautas.em_comum(res)
    assert dict(comum["tracos"]).get("número") == 1 and dict(comum["tracos"]).get("pergunta") == 1
    assert any(r["formula"] == "a-pergunta" for r in res)


def test_titulo_de_serie_classificado_pela_promessa():
    assert pautas.promessa("A TRAGÉDIA DE X: Por que a cidade sumiu?") == "Por que a cidade sumiu?"


def test_cli_grava_no_canal_e_na_pasta_de_pautas(exe, base_canais, monkeypatch, capsys):
    rodar("yt-canais/canais.py", "criar", "bia", "--nicho", "culinaria")
    monkeypatch.setattr(pautas, "ytdlp", lambda: exe)
    monkeypatch.setattr(sys, "argv", ["pautas.py", "culinaria", "--canal", "bia", "--so-termos", "--termos", "bolo"])
    monkeypatch.setenv("YT_BR_HOJE", "2026-12-06")
    pautas.main()
    out = capsys.readouterr().out
    assert "PAUTAS DO NICHO culinaria" in out and "60,0x" in out
    assert "Fiz o bolo da vovó" in (base_canais / "canais" / "bia" / "pautas.md").read_text(encoding="utf-8")
    d = json.loads((base_canais / "pautas" / "culinaria.json").read_text(encoding="utf-8"))
    assert d["videos"][0]["id"] == "estouro0001"


def test_nicho_desconhecido():
    r = rodar("yt-viral/pautas.py", "nao-existe")
    assert r.returncode != 0 and "nicho desconhecido" in r.stderr
