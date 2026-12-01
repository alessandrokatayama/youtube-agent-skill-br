"""Lista de cortes (yt-edicao), capítulos (yt-capitulos) e retenção (yt-retencao)."""

import json

import pytest

from conftest import carregar, rodar

cortes = carregar("yt-edicao/cortes.py")
capitulos = carregar("yt-capitulos/capitulos.py")
retencao = carregar("yt-retencao/retencao.py")


def srt(cues):
    def ts(x):
        h, r = divmod(x, 3600)
        m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")
    return "\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1))


GRAVACAO = [
    (0.0, 4.0, "Hoje a gente vai ver como exportar a retenção do Studio."),
    (4.2, 5.0, "É..."),
    (6.5, 9.0, "Hoje a gente vai ver como exportar a retenção do Studio, de verdade."),
    (9.1, 12.0, "Então, tipo, né."),
    (12.05, 16.0, "Primeiro você abre a análise do vídeo e vai em engajamento."),
]


# ---------- cortes.py ----------

def test_le_srt_vtt_e_whisper(arquivo):
    assert len(cortes.load(str(arquivo(srt(GRAVACAO), "t.srt")))) == 5
    vtt = "WEBVTT\n\n00:00.000 --> 00:02.000\n<v Ana>Olá, tudo bem?\n\n00:02.500 --> 00:04.000\nVamos lá.\n"
    assert cortes.load(str(arquivo(vtt, "t.vtt")))[0][2] == "Olá, tudo bem?"
    whisper = json.dumps({"segments": [{"start": 0, "end": 1.5, "text": " Oi"}]})
    assert cortes.load(str(arquivo(whisper, "t.json"))) == [(0.0, 1.5, "Oi")]


@pytest.mark.parametrize("t", ["É...", "Hã, é.", "Então, tipo, né.", "Na verdade, enfim.", "Deixa eu ver.", "Tá. Beleza."])
def test_enchimento_em_portugues(t):
    assert cortes.is_filler(t)


@pytest.mark.parametrize("t", ["Tipo de câmera que eu uso.", "Então a gente abre o Studio.", "É isso que muda tudo no gancho."])
def test_frase_de_verdade_nao_e_enchimento(t):
    assert not cortes.is_filler(t)


def test_acha_os_tres_tipos_de_corte():
    tipos = [c["tipo"] for c in cortes.find_cuts(GRAVACAO)]
    assert tipos.count("ENCHIMENTO") == 2 and "SILÊNCIO" in tipos and "REPETIÇÃO" in tipos


def test_silencio_cortado_pelo_meio():
    c = [c for c in cortes.find_cuts(GRAVACAO, 0.45) if c["tipo"] == "SILÊNCIO"][0]
    assert c["inicio"] == pytest.approx(5.225) and c["fim"] == pytest.approx(6.275)


def test_recomeco_com_acento_e_reconhecido():
    cues = [(0, 2, "Atenção à iluminação da sala"), (2.1, 2.5, "é..."), (2.6, 5, "Atenção à iluminação da sala, de novo")]
    assert any(c["tipo"] == "REPETIÇÃO" for c in cortes.find_cuts(cues))


def test_cortes_sobrepostos_contam_uma_vez():
    assert cortes.removed_seconds([{"inicio": 0, "fim": 4}, {"inicio": 3, "fim": 5}, {"inicio": 10, "fim": 11}]) == 6


def test_cli_cortes_json(arquivo):
    r = rodar("yt-edicao/cortes.py", arquivo(srt(GRAVACAO), "g.srt"), "--json")
    d = json.loads(r.stdout)
    assert d["final"] == pytest.approx(d["duracao"] - d["removido"]) and d["cortes"]


# ---------- capitulos.py ----------

def palestra():
    temas = ["câmera iluminação microfone enquadramento lente", "roteiro gancho retenção promessa abertura",
             "thumbnail título clique contraste rosto", "descrição busca capítulos tags hashtags"]
    cues, t = [], 0.0
    for tema in temas:
        for _ in range(10):
            cues.append((t, t + 4, f"falando de {tema}"))
            t += 4.2
        t += 2.5
    return cues


def test_capitulos_seguem_as_regras():
    res, dur = capitulos.chapters(palestra(), 4)
    assert res[0]["rotulo"] == "0:00" and len(res) == 4
    assert not capitulos.validate([(c["inicio"], c["titulo_rascunho"]) for c in res], dur)


def test_titulo_rascunho_mantem_acento():
    res, _ = capitulos.chapters(palestra(), 4)
    texto = " ".join(c["titulo_rascunho"] for c in res).lower()
    assert "câmera" in texto or "iluminação" in texto or "retenção" in texto
    assert "mera" not in texto.split()


@pytest.mark.parametrize("bloco,ok", [
    ("0:00 Abertura\n1:00 Meio\n2:00 Fim", True),
    ("0:05 Abertura\n1:00 Meio\n2:00 Fim", False),
    ("0:00 Abertura\n1:00 Meio", False),
    ("0:00 Abertura\n0:05 Curto\n2:00 Fim", False),
    ("0:00 Abertura\n2:00 Meio\n1:00 Fora de ordem", False),
    ("00:00 - Abertura\n01:10 - Meio\n1:02:10 - Fim", True),
])
def test_validar_bloco_pronto(bloco, ok):
    assert (not capitulos.validate(capitulos.from_description(bloco))) == ok


def test_cli_validar(arquivo):
    r = rodar("yt-capitulos/capitulos.py", "--validar", arquivo("0:05 Abertura\n1:00 Meio\n2:00 Fim"))
    assert r.returncode == 1 and "0:00" in r.stdout


# ---------- retencao.py ----------

def csv_pt(drop_at=40):
    linhas, y = ["Posição no vídeo (%);Retenção absoluta do público (%)"], 100.0
    for x in range(0, 101):
        y -= 8 if x in (1, 2) else (6 if x == drop_at else 0.25)
        linhas.append(f"{x};{y:.1f}".replace(".", ","))
    return "\n".join(linhas)


def test_le_csv_em_portugues_com_virgula_decimal(arquivo):
    rows, eixo = retencao.load_csv(str(arquivo(csv_pt(), "r.csv")))
    assert len(rows) == 101 and eixo == "porcentagem"
    assert rows[1][1] == pytest.approx(91.75, abs=0.1)


def test_le_csv_em_ingles_e_proporcao(arquivo):
    en = "Video position (%),Absolute audience retention (%)\n" + "\n".join(f"{x/100},{1 - x/250:.3f}" for x in range(101))
    rows, eixo = retencao.load_csv(str(arquivo(en, "en.csv")))
    assert eixo == "porcentagem" and rows[-1][0] == pytest.approx(100) and rows[0][1] == pytest.approx(100)


def test_acha_o_penhasco_e_o_segundo(arquivo):
    rows, eixo = retencao.load_csv(str(arquivo(csv_pt(), "r.csv")))
    out = retencao.analyse(rows, 600, eixo)
    assert any(c["segundo"] == pytest.approx(234) and c["perdeu"] == pytest.approx(6) for c in out["penhascos"])


def test_vazamento_do_gancho():
    rows = [(x, 100 - (30 if x >= 5 else 0) - x * 0.1) for x in range(0, 101)]
    out = retencao.analyse(rows, 600, "porcentagem")
    assert out["vazamento_gancho"] >= 30 and retencao.verdict(out["vazamento_gancho"]) == "vazando"


def test_cli_cruza_queda_com_a_fala(arquivo):
    fala = srt([(0, 5, "Oi"), (238, 244, "uma palavra do patrocinador de hoje")])
    r = rodar("yt-retencao/retencao.py", arquivo(csv_pt(), "r.csv"), "--duracao", "10:00",
              "--transcricao", arquivo(fala, "v.srt"))
    assert r.returncode == 0 and "patrocinador" in r.stdout


def test_cli_ordem_dos_argumentos_nao_importa(arquivo):
    r = rodar("yt-retencao/retencao.py", "--duracao", "600", arquivo(csv_pt(), "r.csv"), "--json")
    assert r.returncode == 0 and json.loads(r.stdout)["pontos"] == 101
