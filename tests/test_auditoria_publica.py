"""Versão 1.3: auditoria de canal público, fórmula A Cena, prefixo de série no título e
alcance, tendência e constância no resultado.py. Todos os dados são fictícios."""

import datetime
import json
import sys
import types

import pytest
from conftest import carregar, rodar

gancho = carregar("yt-roteiro/gancho.py")
titulo = carregar("yt-titulo/titulo.py")
resultado = carregar("yt-auditoria/resultado.py")

HOJE = datetime.date(2026, 12, 5)


# ---------- A Cena ----------

@pytest.mark.parametrize("texto", [
    "É uma manhã comum. Você está comprando pão. E você tem menos de 3 horas de vida.",
    "Março de 1980. Você está no carro com o rádio ligado e ainda não sabe que a estrada vai sumir.",
    "Ela ainda não sabe que vai passar os próximos minutos fazendo o último trabalho da vida dela.",
    "O que você não pode saber é que o barco não vai chegar.",
])
def test_abertura_imersiva_e_a_cena(texto):
    assert gancho.classify(texto)[0] == "a-cena"


def test_a_cena_esta_nas_sugestoes_dos_nichos_de_narrativa():
    nichos = carregar("yt-canais/canais.py").nichos()
    for chave in ("ciencia", "entretenimento", "noticias-politica", "esporte"):
        assert "a-cena" in nichos[chave]["ganchos"], chave


# ---------- prefixo de série no título ----------

def tipos(r):
    return {p["tipo"] for p in r["problemas"]}


def test_maiusculas_do_prefixo_de_serie_nao_sao_grito():
    r = titulo.check("A TRAGÉDIA DO MONTE SANTA HELENA: O Dia Em Que A Montanha Destruiu Tudo")
    assert "grito" not in tipos(r)
    assert any("prefixo de série" in m for m in r["ok"])


def test_maiusculas_depois_dos_dois_pontos_ainda_sao_grito():
    r = titulo.check("A TRAGÉDIA DE X: O SEGREDO QUE NINGUÉM CONTA")
    assert "grito" in tipos(r)


def test_celular_avisa_quando_a_promessa_some():
    r = titulo.check("A TRAGÉDIA DE LITUYA BAY: A Onda Que Subiu Mais Alto Que Um Arranha-céu")
    assert "celular" in tipos(r)
    assert "promessa" in next(p["msg"] for p in r["problemas"] if p["tipo"] == "celular")


def test_celular_nao_avisa_quando_a_promessa_aparece():
    r = titulo.check("A TRAGÉDIA DE TOHOKU: Japão Destruído em 6 Minutos")
    assert "celular" not in tipos(r)


def test_titulo_comum_com_assunto_no_comeco_passa_no_celular():
    r = titulo.check("A cidade mais rica da Europa sumiu numa manhã de feriado")
    assert "celular" not in tipos(r)


def test_titulo_comum_que_comeca_com_enchimento_avisa_no_celular():
    r = titulo.check("E aí, hoje eu vou falar com vocês sobre um assunto que pouca gente conhece")
    assert "celular" in tipos(r)


# ---------- dados públicos (JSON do yt-dlp) ----------

def ytdlp_json(videos):
    """Duas abas aninhadas, como o --coletar grava, com um vídeo repetido."""
    ents = [{"id": f"v{i:02d}", "title": t, "view_count": v, "duration": d, "upload_date": u,
             "like_count": l, "comment_count": 3} for i, (t, v, d, u, l) in enumerate(videos)]
    return {"_type": "playlist", "entries": [{"entries": ents}, {"entries": ents[:1] + [
        {"id": "s01", "title": "Um corte curto", "view_count": 900, "duration": 40, "upload_date": "20261101",
         "like_count": 30}]}]}


# 12 vídeos longos, um por semana; os primeiros explodem, os últimos não; nos fracos, quem
# chega curte mais (perfil de problema de alcance). Um buraco de 3 semanas no meio.
SEMANAS = ["20260704", "20260711", "20260718", "20260725", "20260801", "20260808",
           "20260829", "20260905", "20260912", "20260919", "20260926", "20261003"]
VIEWS = [900000, 700000, 500000, 300000, 90000, 60000, 20000, 15000, 9000, 6000, 4000, 3000]
CURT = [18000, 14000, 10000, 6000, 2700, 1800, 800, 600, 360, 240, 160, 120]
LONGOS = [(f"Vídeo número {i}", v, 1500, u, l) for i, (v, u, l) in enumerate(zip(VIEWS, SEMANAS, CURT))]


@pytest.fixture
def publico(arquivo):
    return arquivo(json.dumps(ytdlp_json(LONGOS)), "canal-publico.json")


def test_le_o_json_do_ytdlp_aninhado_sem_repetir(publico):
    vids = resultado.ler_exportacao(str(publico))
    assert len(vids) == 13                               # 12 longos + 1 Short, o repetido sai
    v = vids[0]
    assert v["views"] == 900000 and v["curtidas"] == 18000 and v["publicado"] == "20260704" and v["ctr"] is None


def test_le_json_utf16_do_powershell(tmp_path):
    p = tmp_path / "ps.json"
    p.write_bytes(b"\xff\xfe" + json.dumps(ytdlp_json(LONGOS)).encode("utf-16-le"))
    assert len(resultado.ler_exportacao(str(p))) == 13


def test_json_que_nao_e_do_ytdlp_explica(arquivo):
    with pytest.raises(ValueError):
        resultado.ler_exportacao(str(arquivo('{"a": 1', "x.json")))


@pytest.mark.parametrize("texto,esperado", [
    ("2026-11-14", (2026, 11, 14)), ("20261114", (2026, 11, 14)), ("14/11/2026", (2026, 11, 14)),
    ("14 de nov. de 2026", (2026, 11, 14)), ("Nov 14, 2026", (2026, 11, 14)), ("", None), ("ontem", None),
])
def test_datas(texto, esperado):
    d = resultado.data(texto)
    assert (d.timetuple()[:3] if d else None) == esperado


@pytest.fixture
def analise(publico):
    return resultado.analisar(resultado.ler_exportacao(str(publico)), hoje=HOJE)


def test_curtida_alta_nos_fracos_e_problema_de_alcance(analise):
    x = analise["alcance"]["longo"]
    assert x["leitura"] == "ALCANCE" and x["fracos"] > x["fortes"]


def test_curtida_baixa_nos_fracos_e_problema_de_conteudo():
    vids = [{"id": str(i), "titulo": f"V {i}", "views": v, "duracao": 600, "curtidas": v * (0.04 if v > 5000 else 0.01),
             "ctr": None, "pct": None, "publicado": ""} for i, v in enumerate([90000, 50000, 30000, 20000, 3000, 2000, 1500, 1000])]
    assert resultado.analisar(vids, hoje=HOJE)["alcance"]["longo"]["leitura"] == "CONTEÚDO"


def test_tendencia_caindo(analise):
    t = analise["tendencia"]["longo"]
    assert t["leitura"] == "CAINDO" and t["inicio"] > t["fim"]


def test_video_novo_fica_fora_da_tendencia(arquivo):
    novos = LONGOS + [("Vídeo de ontem", 100, 1500, "20261204", 10)]
    a = resultado.analisar(resultado.ler_exportacao(str(arquivo(json.dumps(ytdlp_json(novos)), "c.json"))), hoje=HOJE)
    assert a["tendencia"]["longo"]["fora_por_serem_novos"] == 1


def test_constancia_acha_o_buraco_e_o_atraso(analise):
    c = analise["constancia"]
    assert c["intervalo_tipico"] == 7
    assert any(b["dias"] == 21 and b["depois_de"] == "2026-08-08" for b in c["buracos"])
    assert c["atrasado"] and c["dias_desde_o_ultimo"] == 34       # último Short em 01/11


def test_sem_formula_e_quase_tudo_nao_ganham_veredito():
    assert resultado.veredito({"formula_id": None, "sinal": True, "multiplo_mediano": 3}) == "-"
    assert resultado.veredito({"formula_id": "a-lista", "quase_tudo": True, "sinal": True,
                               "multiplo_mediano": 3}) == "é quase o canal inteiro"


def test_cli_com_dados_publicos_mostra_as_leituras(publico):
    r = rodar("yt-auditoria/resultado.py", publico)
    assert r.returncode == 0, r.stderr
    for parte in ("sem CTR e sem retenção", "ALCANCE OU CONTEÚDO", "TENDÊNCIA", "CONSTÂNCIA", "buraco de 21 dias"):
        assert parte in r.stdout, parte


def test_markdown_leva_as_leituras(analise):
    md = resultado.para_markdown(analise)
    assert "## Alcance ou conteúdo" in md and "## Tendência" in md and "## Constância" in md


@pytest.mark.parametrize("entrada,url", [
    ("@meucanal", "https://www.youtube.com/@meucanal"),
    ("meucanal", "https://www.youtube.com/@meucanal"),
    ("https://www.youtube.com/@meucanal/videos", "https://www.youtube.com/@meucanal"),
    ("https://www.youtube.com/channel/UC123/", "https://www.youtube.com/channel/UC123"),
])
def test_url_do_canal(entrada, url):
    assert resultado.url_do_canal(entrada) == url


def test_coletar_chama_o_ytdlp_nas_duas_abas_e_grava(tmp_path, monkeypatch):
    falso = tmp_path / "ytdlp_falso.py"
    falso.write_text("import json, sys\n"
                     "aba = sys.argv[-1].rsplit('/', 1)[-1]\n"
                     "print(json.dumps({'entries': [{'id': aba, 'title': aba, 'view_count': 10, 'duration': 600,\n"
                     "                                  'formats': ['x'] * 500, 'thumbnails': ['y'] * 50}]}))\n",
                     encoding="utf-8")
    monkeypatch.setitem(sys.modules, "calibrar", types.SimpleNamespace(ytdlp=lambda: [sys.executable, str(falso)]))
    saida = tmp_path / "c.json"
    assert resultado.coletar("@meucanal", 5, str(saida)) == str(saida)
    vids = resultado.ler_exportacao(str(saida))
    assert {v["id"] for v in vids} == {"videos", "shorts"}
    assert "formats" not in saida.read_text(encoding="utf-8")          # só o que a análise usa
