"""Swipe file (yt-viral/swipe.py) e canais (yt-canais/canais.py)."""

import json

import pytest

from conftest import carregar, rodar

swipe = carregar("yt-viral/swipe.py")


# ---------- swipe.py ----------

@pytest.mark.parametrize("v,n", [("412 mil", 412000), ("1,2 mi", 1200000), ("412K", 412000), ("1.5k", 1500),
                                 ("48.000", 48000), ("3 mi de visualizações", 3000000), (1234, 1234),
                                 ("12 mil visualizações", 12000), ("", 0)])
def test_numeros_como_o_youtube_mostra(v, n):
    assert swipe.to_int(v) == n


def canal(nome, views, dur=600, prefixo="v"):
    return [{"canal": nome, "titulo": f"{prefixo} {i}", "views": v, "url": f"https://youtu.be/{nome}{i}",
             "duracao": dur} for i, v in enumerate(views)]


def test_multiplo_sobre_a_mediana_do_proprio_canal():
    vids = swipe.from_rows(canal("Grande", [400000, 380000, 420000, 410000]) +
                           canal("Pequeno", [30000, 28000, 31000, 400000]))
    res = swipe.analyse(vids, 2)
    assert len(res["outliers"]) == 1 and res["outliers"][0]["canal"] == "Pequeno"


def test_canal_com_poucos_videos_e_pulado():
    res = swipe.analyse(swipe.from_rows(canal("Raso", [1000, 90000])), 1)
    assert res["canais_pulados"] and not res["outliers"]


def test_shorts_e_longos_tem_medianas_separadas():
    longos = canal("Misto", [20000, 22000, 21000, 19000])
    shorts = canal("Misto", [300000, 280000, 310000, 290000], dur=40, prefixo="s")
    res = swipe.analyse(swipe.from_rows(longos + shorts), 2)
    assert not res["outliers"], "com mediana misturada, todo Short viraria destaque"


def test_short_pelo_link():
    assert swipe.is_short({"url": "https://www.youtube.com/shorts/abc", "duration": None})
    assert not swipe.is_short({"url": "https://youtu.be/abc", "duration": 600})


def test_le_json_do_ytdlp(arquivo):
    d = {"channel": "Canal X", "entries": [{"title": f"Por que seus vídeos morrem? {i}", "view_count": v,
                                            "url": f"https://www.youtube.com/watch?v={i}", "duration": 500}
                                           for i, v in enumerate([1000, 1100, 900, 9000])]}
    vids = swipe.read_file(str(arquivo(json.dumps(d), "x.json")))
    assert len(vids) == 4 and vids[0]["channel"] == "Canal X"
    top = swipe.analyse(vids, 2)["outliers"][0]
    assert top["formula_id"] == "a-pergunta"


def test_le_tsv_com_cabecalho_em_portugues(arquivo):
    tsv = "canal\ttítulo\tvisualizações\turl\tduração\n" + "\n".join(
        f"Bia\tReceita {i}\t{v} mil\thttps://youtu.be/{i}\t10:00" for i, v in enumerate([10, 11, 9, 50]))
    vids = swipe.read_file(str(arquivo(tsv, "c.tsv")))
    assert vids[3]["views"] == 50000 and vids[3]["duration"] == 600


def test_cli_grava_no_swipe_do_canal(arquivo, base_canais):
    rodar("yt-canais/canais.py", "criar", "bia", "--arroba", "@cozinhadabia", env={"YT_BR_DIR": str(base_canais)})
    linhas = canal("Bia", [10000, 11000, 9000, 50000])
    r = rodar("yt-viral/swipe.py", arquivo(json.dumps(linhas), "c.json"), "--canal", "@cozinhadabia",
              env={"YT_BR_DIR": str(base_canais)})
    assert r.returncode == 0, r.stderr
    assert (base_canais / "canais" / "bia" / "swipe.md").read_text(encoding="utf-8").startswith("# Swipe file")


# ---------- canais.py ----------

def cli(base, *args):
    return rodar("yt-canais/canais.py", *args, env={"YT_BR_DIR": str(base)})


def test_criar_listar_usar(base_canais):
    assert cli(base_canais, "criar", "Cozinha da Bia", "--arroba", "cozinhadabia", "--tipo", "marca").returncode == 0
    assert cli(base_canais, "criar", "lia", "--tipo", "persona", "--persona", "lia-persona").returncode == 0
    meta = json.loads((base_canais / "canais" / "cozinha-da-bia" / "canal.json").read_text(encoding="utf-8"))
    assert meta["arroba"] == "@cozinhadabia" and meta["ppm"] == 150 and meta["fuso"] == "America/Sao_Paulo"
    assert (base_canais / "canais" / "lia" / "voz.md").exists()
    assert cli(base_canais, "ativo").stdout.startswith("cozinha-da-bia")    # o primeiro continua ativo
    assert cli(base_canais, "usar", "@cozinhadabia").returncode == 0
    assert cli(base_canais, "usar", "lia").returncode == 0
    assert cli(base_canais, "ativo").stdout.startswith("lia")
    assert "persona: lia-persona" in cli(base_canais, "listar").stdout


def test_criar_de_novo_nao_sobrescreve(base_canais):
    cli(base_canais, "criar", "lia")
    voz = base_canais / "canais" / "lia" / "voz.md"
    voz.write_text("minha voz", encoding="utf-8")
    assert cli(base_canais, "criar", "lia").returncode == 1
    assert voz.read_text(encoding="utf-8") == "minha voz"


def test_varios_canais_sem_ativo_pede_para_perguntar(base_canais):
    (base_canais / "canais" / "a").mkdir(parents=True)
    (base_canais / "canais" / "b").mkdir(parents=True)
    r = cli(base_canais, "ativo")
    assert r.returncode == 1 and "Pergunte" in r.stdout


def test_importar_voice_do_original_copia_sem_mexer(base_canais, tmp_path):
    original = tmp_path / "voice.md"
    original.write_text("# voice.md\nHow I talk", encoding="utf-8")
    cli(base_canais, "criar", "lia")
    r = cli(base_canais, "importar", "lia", "--de", original)
    assert r.returncode == 0 and original.exists()
    assert (base_canais / "canais" / "lia" / "voz-original-en.md").read_text(encoding="utf-8").endswith("How I talk")
    assert cli(base_canais, "importar", "lia", "--de", original).returncode == 1     # não sobrescreve
