"""Versão 1.4: thumb.py, verificar.py, títulos de série no resultado.py e aviso de regras vencidas.
Imagens geradas no próprio teste; nenhuma é de canal real."""

import datetime
import json
import os
import subprocess
import sys

import pytest
from conftest import RAIZ, carregar, rodar

canais = carregar("yt-canais/canais.py")
resultado = carregar("yt-auditoria/resultado.py")

PIL = pytest.importorskip("PIL", reason="o thumb.py precisa do Pillow")
from PIL import Image, ImageDraw  # noqa: E402

thumb = carregar("yt-titulo/thumb.py")


# ---------- imagens de teste ----------

def onda(caminho, deslocar=0, cor=(30, 90, 160)):
    """Céu claro em cima, mar azul com uma crista branca: a 'onda gigante'."""
    im = Image.new("RGB", (320, 180), (200, 210, 225))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 90, 320, 180), fill=cor)
    d.ellipse((40 + deslocar, 40, 260 + deslocar, 140), fill=(240, 245, 250))
    d.rectangle((0, 150, 320, 180), fill=(20, 30, 40))
    im.save(caminho)
    return caminho


def vulcao(caminho):
    im = Image.new("RGB", (320, 180), (40, 20, 15))
    d = ImageDraw.Draw(im)
    d.polygon([(60, 180), (160, 50), (260, 180)], fill=(90, 60, 40))
    d.ellipse((120, 10, 200, 70), fill=(250, 120, 20))
    im.save(caminho)
    return caminho


def xadrez(caminho):
    im = Image.new("RGB", (320, 180), (255, 255, 255))
    d = ImageDraw.Draw(im)
    for x in range(0, 320, 8):
        for y in range(0, 180, 8):
            if (x + y) // 8 % 2:
                d.rectangle((x, y, x + 7, y + 7), fill=(0, 0, 0))
    im.save(caminho)
    return caminho


@pytest.fixture
def pasta(tmp_path):
    p = tmp_path / "thumbs"
    p.mkdir()
    onda(p / "a-onda.jpg")
    onda(p / "b-onda-de-novo.jpg", deslocar=10)
    vulcao(p / "c-vulcao.png")
    Image.new("RGB", (320, 180), (12, 12, 18)).save(p / "d-noite.jpg")
    xadrez(p / "e-xadrez.png")
    return p


def test_mede_no_tamanho_do_feed(pasta):
    m = thumb.medir(str(pasta / "a-onda.jpg"))
    assert m["_img"].size == thumb.FEED
    assert 0 <= m["brilho"] <= 100 and 0 <= m["contraste"] <= 100


def test_escura_e_sem_contraste_avisam(pasta):
    an = thumb.analisar(thumb.arquivos([str(pasta)]))
    noite = next(m for m in an["medidas"] if m["rotulo"] == "d-noite")
    assert any("escura" in a for a in noite["alertas"])
    assert any("contraste" in a for a in noite["alertas"])
    vul = next(m for m in an["medidas"] if m["rotulo"] == "c-vulcao")
    assert not any("escura" in a for a in vul["alertas"]) or vul["brilho"] < thumb.ESCURA


def test_as_duas_ondas_sao_o_par_mais_parecido(pasta):
    an = thumb.analisar(thumb.arquivos([str(pasta)]))
    ms = an["medidas"]
    i, j, _ = an["pares"][0]
    assert {ms[i]["rotulo"], ms[j]["rotulo"]} == {"a-onda", "b-onda-de-novo"}
    assert thumb.parecenca(ms[i], ms[j]) > thumb.parecenca(ms[0], ms[2])        # onda ~ onda > onda ~ vulcão


def test_imagem_igual_tem_parecenca_um(pasta):
    a = thumb.medir(str(pasta / "a-onda.jpg"))
    assert thumb.parecenca(a, a) == pytest.approx(1.0)


def test_tira_as_tarjas_pretas_da_hqdefault(tmp_path):
    im = Image.new("RGB", (480, 360), (0, 0, 0))
    im.paste(Image.new("RGB", (480, 270), (200, 50, 50)), (0, 45))
    cortada = thumb.tirar_tarjas(im)
    assert cortada.size[1] < 300


def test_folha_tem_todas_no_tamanho_do_feed(pasta, tmp_path):
    an = thumb.analisar(thumb.arquivos([str(pasta)]))
    f = thumb.folha(an["medidas"], str(tmp_path / "folha.png"))
    fol = Image.open(f)
    assert fol.size[0] >= 5 * thumb.FEED[0]


def test_cli_com_json_do_canal_usa_titulo_e_views(pasta, tmp_path):
    for n in ("a-onda.jpg", "b-onda-de-novo.jpg", "c-vulcao.png"):
        os.replace(pasta / n, pasta / (n.split(".")[0] + ".jpg"))
    dados = {"entries": [{"id": "a-onda", "title": "A onda de Lisboa", "view_count": 1500, "duration": 1400},
                         {"id": "b-onda-de-novo", "title": "A onda do Japão", "view_count": 21000, "duration": 1500},
                         {"id": "c-vulcao", "title": "O vulcão", "view_count": 900000, "duration": 1600}]}
    j = tmp_path / "canal-publico.json"
    j.write_text(json.dumps(dados), encoding="utf-8")
    saida = tmp_path / "a.json"
    r = rodar("yt-titulo/thumb.py", "--json", j, "--pasta", pasta, "--folha", tmp_path / "f.png", "--saida-json", saida)
    assert r.returncode == 0, r.stderr
    assert "A onda de Lisboa" in r.stdout and "1.500 views" in r.stdout and "OS PARES MAIS PARECIDOS" in r.stdout
    d = json.loads(saida.read_text(encoding="utf-8"))
    assert d["folha"] and len(d["thumbnails"]) == 3


def test_legenda_de_serie_mostra_a_promessa():
    assert thumb.curto("A TRAGÉDIA DE POMPEIA: A cidade que foi engolida") == "A cidade que foi engolida"
    assert thumb.curto("Um título sem série") == "Um título sem série"


def test_legenda_cabe_na_largura_da_thumbnail():
    fnt, _ = thumb.fonte()
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    texto = thumb.legenda("A TRAGÉDIA DE X: " + "uma promessa muito comprida " * 5, 150, fnt, d)
    assert d.textlength(texto, font=fnt) <= 150 and texto.endswith("…")


def test_sem_fonte_do_sistema_tira_os_acentos():
    assert thumb.sem_acento("TRAGÉDIA na AMAZÔNIA: Últimos") == "TRAGEDIA na AMAZONIA: Ultimos"


def test_cli_sem_imagem_explica(tmp_path):
    r = rodar("yt-titulo/thumb.py", tmp_path)
    assert r.returncode != 0 and "nenhuma imagem" in r.stderr


# ---------- títulos de série e traços do título ----------

def vids(titulos_views):
    return [{"id": str(i), "titulo": t, "views": v, "duracao": 1500, "ctr": None, "pct": None, "publicado": ""}
            for i, (t, v) in enumerate(titulos_views)]


def test_titulo_de_serie_e_classificado_pela_promessa():
    a = resultado.analisar(vids([("A TRAGÉDIA DE X: Por que a cidade sumiu numa noite?", 1000)] +
                                [(f"A TRAGÉDIA DE Y{i}: Uma história qualquer", 1000) for i in range(6)]), hoje=datetime.date(2026, 12, 5))
    assert any(g["formula_id"] == "a-pergunta" for g in a["titulos"])
    assert any("prefixo de série" in av for av in a["avisos"])


def test_tracos_do_titulo_comparam_com_e_sem():
    lista = [(f"Destruída em {n} minutos", 1000) for n in range(2, 6)] + [(f"A cidade esquecida {c}", 50000) for c in "abcd"]
    a = resultado.analisar(vids(lista), hoje=datetime.date(2026, 12, 5))
    t = {x["traco"]: x for x in a["tracos"]}
    assert t["tempo curto"]["leitura"] == "SEM é melhor" and t["tempo curto"]["com"] == 4
    assert "## Traços do título" in resultado.para_markdown(a)


def test_traco_com_poucos_videos_nao_aparece():
    a = resultado.analisar(vids([("Um título?", 10), ("Outro", 20), ("Mais um", 30), ("E outro", 40),
                                 ("Quinto", 50), ("Sexto", 60)]),
                           hoje=datetime.date(2026, 12, 5))
    assert not any(x["traco"] == "pergunta" for x in a["tracos"])


# ---------- regras vencidas ----------

def test_regras_em_dia_nao_avisam():
    assert canais.revisao(datetime.date(2026, 12, 6)) == []


def test_regras_vencidas_avisam_as_duas():
    av = canais.revisao(datetime.date(2027, 9, 1))
    assert len(av) == 2 and "regras.json" in av[0] and "nichos.json" in av[1]


def test_ferramenta_avisa_no_stderr_sem_sujar_o_json(monkeypatch):
    monkeypatch.setenv("YT_BR_HOJE", "2027-09-01")
    r = rodar("yt-roteiro/gancho.py", "--json", "--gancho", "Você está salgando a carne na hora errada.")
    assert "regras.json" in r.stderr
    json.loads(r.stdout)                                                       # o stdout continua JSON puro


# ---------- verificar.py ----------

def verificar(env):
    e = dict(os.environ, PYTHONIOENCODING="utf-8", **env)
    return subprocess.run([sys.executable, str(RAIZ / "verificar.py")], capture_output=True, text=True,
                          encoding="utf-8", env=e)


def test_verificar_sem_canal_aponta_o_proximo_passo(tmp_path):
    r = verificar({"YT_BR_DIR": str(tmp_path / "nada")})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Python" in r.stdout and "yt canal criar" in r.stdout
    # sem canal é a primeira vez, não um problema: INFO e o próximo passo, nunca AVISO
    assert "INFO" in r.stdout and "Próximo passo: crie o primeiro canal" in r.stdout
    assert "nenhum canal" not in "".join(l for l in r.stdout.splitlines() if "AVISO" in l)


def test_verificar_com_canal_sem_nicho_avisa(tmp_path):
    env = {"YT_BR_DIR": str(tmp_path)}
    rodar("yt-canais/canais.py", "criar", "x", env=env)
    r = verificar(env)
    assert "sem nicho" in r.stdout and "definir x --nicho" in r.stdout


def test_verificar_com_canal_e_nicho_mostra_as_faixas(tmp_path):
    env = {"YT_BR_DIR": str(tmp_path)}
    rodar("yt-canais/canais.py", "criar", "bia", "--nicho", "culinaria", env=env)
    r = verificar(env)
    assert "nicho culinaria" in r.stdout and "faixas do gancho" in r.stdout


def test_verificar_sem_ytdlp_diz_falta_e_segue(tmp_path, monkeypatch):
    """Máquina sem yt-dlp: o calibrar.ytdlp() encerra o programa; o verificar tem de seguir."""
    import types
    verif = carregar_raiz("verificar.py")
    monkeypatch.setitem(sys.modules, "calibrar", types.SimpleNamespace(ytdlp=lambda: sys.exit(2)))
    monkeypatch.setattr(verif, "importar", lambda pasta, mod: sys.modules[mod])
    monkeypatch.setattr(verif.shutil, "which", lambda nome: None)
    monkeypatch.setattr(verif.sys, "executable", str(tmp_path / "python-que-nao-existe"))
    assert verif.checar_ytdlp() == "FALTA"


def carregar_raiz(nome):
    import importlib.util
    spec = importlib.util.spec_from_file_location("t_" + nome[:-3], RAIZ / nome)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_verificar_avisa_regras_vencidas(tmp_path):
    r = verificar({"YT_BR_DIR": str(tmp_path), "YT_BR_HOJE": "2027-09-01"})
    assert "atrasado" in r.stdout


def test_verificar_aponta_token_aberto_e_token_em_repositorio(tmp_path):
    import os as _os
    if _os.name == "nt":
        pytest.skip("permissão de arquivo do Unix")
    tok = tmp_path / "fora" / "token.json"
    tok.parent.mkdir()
    tok.write_text("{}", encoding="utf-8")
    _os.chmod(tok, 0o644)
    r = verificar({"YT_BR_DIR": str(tmp_path / "b"), "YT_BR_TOKEN": str(tok)})
    if "dentro de um repositório" not in r.stdout:                     # tmp_path fora de repo
        assert "outros usuários" in r.stdout and "chmod 600" in r.stdout
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    dentro = tmp_path / "repo" / "token.json"
    dentro.write_text("{}", encoding="utf-8")
    r = verificar({"YT_BR_DIR": str(tmp_path / "b"), "YT_BR_TOKEN": str(dentro)})
    assert "dentro de um repositório" in r.stdout


def test_verificar_primeira_vez_nao_e_aviso(tmp_path):
    import subprocess
    import sys
    from pathlib import Path
    raiz = Path(__file__).resolve().parent.parent
    env = dict(__import__("os").environ, YT_BR_DIR=str(tmp_path / "novo"), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, str(raiz / "verificar.py")], capture_output=True, text=True,
                       encoding="utf-8", env=env)
    assert "nenhum canal ainda" in r.stdout and "INFO" in r.stdout
    assert "Próximo passo: crie o primeiro canal" in r.stdout
    env["YT_BR_INSTALADOR"] = "1"
    r = subprocess.run([sys.executable, str(raiz / "verificar.py")], capture_output=True, text=True,
                       encoding="utf-8", env=env)
    assert "Próximo passo" not in r.stdout and "DICA" not in r.stdout
