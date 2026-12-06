"""Calibragem automática por nicho: busca, filtro de português, coleta, medição, resumo e embutir.
O yt-dlp é trocado por um script falso; nenhum canal real é consultado."""

import json
import sys

import pytest
from conftest import SKILLS, carregar

cal = carregar("yt-roteiro/calibrar.py", "calibrar")
canais = carregar("yt-canais/canais.py")

FALSO = r'''
import json, os, sys
args = sys.argv[1:]
FORTES = ["Você está batendo o bolo do jeito errado, e é o motivo de ele solar no meio.",
          "Testei treinar 20 minutos por dia durante 30 dias e não pisei numa academia.",
          "73% dos brasileiros terminam o mês sem sobrar nada, e os outros fazem uma coisa.",
          "Por que o seu arroz gruda na panela se você usa a mesma medida de água?"]
FRACOS = ["Fala galera, beleza? Hoje eu vou falar sobre um assunto.", "Oi pessoal, sejam bem-vindos ao canal.",
          "E aí, tudo certo com vocês? Vamos começar o vídeo de hoje.", "Antes de começar, se inscreve no canal."]
busca = next((a for a in args if a.startswith("ytsearch")), None)
if busca:
    ents = []
    for c in range(5):
        for k in range(3):
            ents.append({"channel": f"Canal {c}", "channel_url": f"https://www.youtube.com/@c{c}", "duration": 600,
                         "view_count": 1000 * (c + 1), "title": f"Como fazer a receita número {k} do canal {c}"})
    ents.append({"channel": "Canal ES", "channel_url": "https://www.youtube.com/@es", "duration": 600, "view_count": 9,
                 "title": "Cómo hacer el mejor pan y muy fácil"})
    ents.append({"channel": "Shorts", "channel_url": "https://www.youtube.com/@sh", "duration": 30, "view_count": 9,
                 "title": "Como fazer em 30 segundos"})
    print(json.dumps({"entries": ents}))
elif "--flat-playlist" in args:
    url = args[-1].rstrip("/").rsplit("/", 1)[0]
    c = url.rsplit("@", 1)[-1]
    titulo = "Cómo hacer el pan" if c == "es" else "Como fazer o bolo da vovó"
    print(json.dumps({"channel": f"Canal {c}", "entries": [
        {"id": f"{c}v{i:02d}", "view_count": 100000 - i * 1000, "title": f"{titulo} {i}"} for i in range(30)]}))
elif "--write-auto-subs" in args:
    modelo = args[args.index("-o") + 1]
    for u in [a for a in args if "watch?v=" in a]:
        vid = u.split("v=")[1]
        n = int(vid[-2:])
        frase = (FORTES if n < 15 else FRACOS)[n % 4]
        with open(modelo.replace("%(id)s", vid).replace("%(ext)s", "pt.vtt"), "w", encoding="utf-8") as fh:
            fh.write(f"WEBVTT\n\n00:00:00.000 --> 00:00:08.000\n{frase}\n")
'''


@pytest.fixture
def ytdlp_falso(tmp_path, monkeypatch):
    f = tmp_path / "ytdlp_falso.py"
    f.write_text(FALSO, encoding="utf-8")
    return [sys.executable, str(f)]


@pytest.mark.parametrize("titulos,lingua", [
    (["Como fazer bolo de cenoura fofinho", "O erro que todo mundo comete na massa"], "pt"),
    (["Cómo hacer pan casero", "El mejor pastel y muy fácil"], "es"),
    (["How to bake bread at home", "The best cake in the world"], "en"),
    (["Bolo"], "?"),
])
def test_idioma_dos_titulos(titulos, lingua):
    assert cal.idioma(titulos) == lingua


def test_todo_nicho_tem_termos_de_busca():
    for chave, n in canais.nichos().items():
        if chave != "outro":
            assert len(n.get("busca", [])) >= 2, chave


def test_descobrir_acha_canais_br_e_ignora_espanhol_e_shorts(ytdlp_falso):
    achados = cal.descobrir(ytdlp_falso, "culinaria", n_canais=6)
    urls = [c["url"] for c in achados]
    assert len(urls) == 5 and not any("@es" in u or "@sh" in u for u in urls)
    assert urls[0].endswith("@c4")                       # mesmo número de aparições: mais views primeiro


def test_coletar_pula_canal_que_nao_e_portugues(ytdlp_falso, tmp_path, capsys):
    linhas = cal.coletar_canais(ytdlp_falso, ["https://www.youtube.com/@es", "https://www.youtube.com/@c1"],
                                str(tmp_path / "a"), extremos=8)
    assert {l["canal"] for l in linhas} == {"Canal c1"}
    assert "não parecem português" in capsys.readouterr().err


def test_calibrar_nicho_mede_grava_e_resume(ytdlp_falso, tmp_path, base_canais):
    r = cal.calibrar_nicho(ytdlp_falso, "culinaria", str(tmp_path / "acervo"), n_canais=5)
    assert r["videos"] == 80 and r["canais"] == 5 and r["auc_bom_contra_ruim"] > 0.9
    assert r["gravado"] and (base_canais / "calibragem" / "culinaria.json").exists()
    assert json.loads((tmp_path / "acervo" / "culinaria" / "resumo.json").read_text(encoding="utf-8"))["nicho"] == "culinaria"
    assert "itens" not in r                              # o resumo não leva o texto dos ganchos


def test_todos_continua_de_onde_parou(ytdlp_falso, tmp_path, base_canais, monkeypatch):
    monkeypatch.setattr(cal, "ytdlp", lambda: ytdlp_falso)
    args = type("A", (), {"pasta": str(tmp_path / "acervo"), "nichos": "culinaria,games", "refazer": False,
                          "canais_por_nicho": 5})()
    cal.cmd_todos(args)
    d = json.loads((tmp_path / "acervo" / "calibragem-todos.json").read_text(encoding="utf-8"))
    assert {r["nicho"] for r in d["nichos"]} == {"culinaria", "games"}
    chamado = []
    monkeypatch.setattr(cal, "calibrar_nicho", lambda *a, **k: chamado.append(a) or {})
    cal.cmd_todos(args)
    assert not chamado                                   # os dois já medidos são pulados


def test_embutir_so_o_que_passa_no_criterio(tmp_path, monkeypatch):
    nichos_json = tmp_path / "yt-canais" / "nichos.json"
    nichos_json.parent.mkdir()
    nichos_json.write_text((SKILLS / "yt-canais" / "nichos.json").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "yt-roteiro").mkdir()
    monkeypatch.setattr(cal, "HERE", str(tmp_path / "yt-roteiro"))
    arq = tmp_path / "todos.json"
    arq.write_text(json.dumps({"nichos": [
        {"nicho": "culinaria", "videos": 80, "canais": 5, "auc_real_contra_ruim": 0.9, "data": "2026-12-06",
         "faixas_sugeridas": {"ok": 28, "forte": 41}},
        {"nicho": "games", "videos": 40, "canais": 3, "auc_real_contra_ruim": 0.95,
         "faixas_sugeridas": {"ok": 20, "forte": 30}},
        {"nicho": "financas", "erro": "nada"}]}), encoding="utf-8")
    cal.cmd_embutir(type("A", (), {"arquivo": str(arq)})())
    d = json.loads(nichos_json.read_text(encoding="utf-8"))["nichos"]
    assert d["culinaria"]["faixas"]["ok"] == 28 and "faixas" not in d["games"]


def test_faixas_do_nicho_embutidas_valem_antes_das_gerais(base_canais, monkeypatch):
    original = canais.nichos

    def com_faixas():
        n = original()
        n["culinaria"] = dict(n["culinaria"], faixas={"ok": 22, "forte": 33, "videos": 80, "medido_em": "2026-12-06"})
        return n
    monkeypatch.setattr(canais, "nichos", com_faixas)
    f = canais.faixas_gancho(nicho="culinaria")
    assert (f["ok"], f["forte"]) == (22, 33) and "medição do pacote para culinaria" in f["origem"]
