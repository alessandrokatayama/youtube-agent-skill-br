"""nicho.py: concorrência, sub-nichos e melhor dia e hora. O yt-dlp é trocado por um script falso."""

import datetime
import json
import sys

import pytest
from conftest import carregar

nicho = carregar("yt-viral/nicho.py")
INSCRITOS_REAL = nicho.inscritos_da_pagina

FALSO = r'''
import json, sys, datetime
args = sys.argv[1:]
alvo = args[-1]
CANAIS = {"pequeno": (5000, 3000), "pequeno2": (8000, 4000), "medio": (300000, 50000),
          "gigante": (3000000, 900000), "es": (2000000, 500000)}
def ent(i, c, views, dur=600, titulo=None):
    return {"id": f"{c}-{i}-{abs(hash(alvo)) % 997}", "title": titulo or f"Receita de bolo caseiro fofinho {i}",
            "channel": c.capitalize(), "view_count": views, "duration": dur,
            "channel_url": f"https://www.youtube.com/@{c}"}
if alvo.startswith("ytsearch"):
    termo = alvo.split(":", 1)[1]
    if "marmita" in termo:          # só gigante: concorrência alta
        es = [ent(i, "gigante", 400000) for i in range(20)]
    elif "bolo" in termo:           # canais pequenos com muita view: boa entrada
        es = [ent(i, "pequeno" if i % 2 else "pequeno2", 150000) for i in range(16)] + [ent(i, "medio", 120000) for i in range(4)]
    elif "vazio" in termo:
        es = []
    elif "espanhol" in termo:
        es = [ent(i, "es", 900000, titulo="Cómo hacer el pastel de chocolate") for i in range(20)]
    else:                            # pouca procura
        es = [ent(i, "medio", 3000, titulo=f"Torta salgada de frango cremosa {i}") for i in range(20)]
    print(json.dumps({"entries": es}))
elif "--flat-playlist" in args:
    c = alvo.split("@")[1].split("/")[0]
    insc, med = CANAIS[c]
    tit = "Cómo hacer el pan casero" if c == "es" else "Como fazer o bolo de domingo"
    print(json.dumps({"channel": c.capitalize(), "channel_follower_count": insc,
                      "entries": [{"id": f"{c}{i}", "title": f"{tit} {i}", "view_count": med} for i in range(12)]}))
else:
    # vídeos com hora: gigante e médio alternam sábado 10h (vai bem) e terça 19h (vai mal); o pequeno, quinta
    c = alvo.split("@")[1].split("/")[0]
    es = []
    for i in range(12):
        if c == "pequeno":
            d = datetime.datetime(2026, 11, 26, 15, 0, tzinfo=datetime.timezone.utc) - datetime.timedelta(weeks=i)
            v = 3000
        elif i % 2 == 0:
            d = datetime.datetime(2026, 11, 28, 13, 0, tzinfo=datetime.timezone.utc) - datetime.timedelta(weeks=i)
            v = {"gigante": 2000000, "medio": 80000}[c]
        else:
            d = datetime.datetime(2026, 11, 24, 22, 0, tzinfo=datetime.timezone.utc) - datetime.timedelta(weeks=i)
            v = {"gigante": 700000, "medio": 30000}[c]
        es.append({"id": f"{c}h{i}", "title": "x", "view_count": v, "timestamp": int(d.timestamp())})
    es.append({"id": "aovivo", "title": "live", "view_count": 10**7, "timestamp": 1764000000, "was_live": True})
    es.append({"id": "novo", "title": "novo", "view_count": 10, "timestamp": int(datetime.datetime(2026, 12, 5, tzinfo=datetime.timezone.utc).timestamp())})
    print(json.dumps({"entries": es}))
'''


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    """Nenhum teste abre o YouTube de verdade."""
    monkeypatch.setattr(nicho, "inscritos_da_pagina", lambda *a, **k: None)


@pytest.fixture
def exe(tmp_path):
    f = tmp_path / "falso.py"
    f.write_text(FALSO, encoding="utf-8")
    return [sys.executable, str(f)]


def test_concorrencia_alta_quando_os_grandes_ocupam_o_topo(exe):
    m = nicho.medir(exe, ["marmita da semana"], {})
    assert m["demanda_nivel"] == "alta" and m["concorrencia"] == "alta"
    assert m["inscritos_mediana"] == 3000000 and m["pequenos_no_topo"] == 0 and m["concentracao"] == 1.0
    assert "difícil" in m["veredito"]


def test_boa_entrada_quando_canal_pequeno_aparece_e_tem_procura(exe):
    m = nicho.medir(exe, ["bolo caseiro fácil"], {})
    assert m["demanda_nivel"] == "alta" and m["concorrencia"] == "baixa"
    assert m["pequenos_no_topo"] == pytest.approx(0.67, abs=0.01)
    assert "boa entrada" in m["veredito"]
    assert m["destaque_pequeno"]["views"] == 150000


def test_pouca_procura(exe):
    m = nicho.medir(exe, ["torta"], {})
    assert m["demanda_nivel"] == "baixa" and "pouca procura" in m["veredito"]


def test_canais_estrangeiros_nao_entram_na_conta(exe):
    m = nicho.medir(exe, ["pastel espanhol"], {})
    assert m["canais_estrangeiros"] == 1 and m["concorrencia"] == "?"


def test_estudo_mede_os_seis_subnichos_e_ordena_pela_oportunidade(exe):
    nome, chave, termos, subs = "Culinária", "culinaria", ["receita marmita"], nicho.canais.nichos()["culinaria"]["subnichos"]
    assert len(subs) >= 5
    cache = {}
    e = nicho.estudo(exe, nome, chave, termos, subs, extras=["torta salgada"], cache=cache, avisar=False)
    assert len(e["subnichos"]) == 7 and e["subnichos"][-1]["concorrencia"] in ("alta", "?", "média")
    ops = [m["oportunidade"] for m in e["subnichos"]]
    assert ops == sorted(ops, reverse=True)
    assert e["subnichos"][0]["nome"] == "Bolos e confeitaria caseira"
    assert any(m["seu"] for m in e["subnichos"])
    assert len(cache) <= 5                                   # cada canal lido uma vez só
    md = nicho.para_markdown(e)
    assert "| Sub-nicho |" in md and "Melhores entradas agora:** Bolos e confeitaria caseira" in md


def test_todos_os_nichos_tem_pelo_menos_cinco_subnichos():
    for chave, d in nicho.canais.nichos().items():
        if chave == "outro":
            continue
        assert len(d["subnichos"]) >= 5, chave
        for s in d["subnichos"]:
            assert s["nome"] and s["busca"] and all(isinstance(b, str) and b for b in s["busca"])


def test_assunto_fora_da_lista_tira_subnichos_dos_titulos():
    titulos = ["Aquário plantado low tech barato", "Low tech aquário plantado montagem",
               "Montagem de aquário plantado", "Peixes para aquário plantado comunitário", "CO2 caseiro aquário"]
    s = nicho.sugerir_subnichos(titulos, "aquário")
    assert [x["nome"] for x in s] == ["low tech"]              # só o par que se repete
    assert all(x["busca"][0].startswith("aquário ") and x["descoberto"] for x in s)


def test_alvo_pelo_texto_e_pela_chave(monkeypatch):
    class A:
        canal = None
        nicho = "culinaria"
    nome, chave, termos, subs = nicho.alvo(A())
    assert chave == "culinaria" and len(subs) == 6 and termos
    A.nicho = "receitas de bolo no pote"
    nome, chave, termos, subs = nicho.alvo(A())
    assert termos == ["receitas de bolo no pote"] and chave == "culinaria" and subs


def test_horarios_dos_concorrentes_e_sugestao(exe):
    conc = [{"nome": "Gigante", "url": "https://www.youtube.com/@gigante"},
            {"nome": "Medio", "url": "https://www.youtube.com/@medio"},
            {"nome": "Pequeno", "url": "https://www.youtube.com/@pequeno"}]
    h = nicho.horarios(exe, conc, hoje=datetime.date(2026, 12, 7))
    s = h["sugestao"]
    assert s["dia"] == "sábado" and s["hora"] == "10h"           # 13h UTC = 10h de Brasília
    assert {c["canal"]: c["dia_comum"] for c in h["concorrentes"]} == {
        "Gigante": "sábado", "Medio": "sábado", "Pequeno": "quinta"}
    dias = {d["dia"]: d for d in h["dias"]}
    assert dias["sábado"]["multiplo_mediano"] > 1 > dias["terça"]["multiplo_mediano"]
    assert h["videos"] == 36                                       # sem a live e sem o vídeo da última semana
    md = nicho.horarios_markdown("Culinária", h)
    assert "sábado, perto das 10h" in md and "Quando seus espectadores estão no YouTube" in md


def test_comando_estudo_grava_no_canal(exe, tmp_path, monkeypatch):
    monkeypatch.setenv("YT_BR_DIR", str(tmp_path / "yt"))
    monkeypatch.delenv("YT_BR_CANAL", raising=False)
    monkeypatch.setattr(nicho, "ytdlp", lambda: exe)
    import subprocess
    subprocess.run([sys.executable, str(nicho.canais.__file__), "criar", "bia", "--nicho", "culinária"],
                   check=True, capture_output=True)
    assert nicho.main(["estudo", "--canal", "bia", "--json"]) == 0
    md = (tmp_path / "yt" / "canais" / "bia" / "estudo-nicho.md").read_text(encoding="utf-8")
    assert "Estudo do nicho: Culinária e receitas" in md
    salvo = json.loads((tmp_path / "yt" / "estudos" / "culinaria.json").read_text(encoding="utf-8"))
    assert len(salvo["subnichos"]) == 6
    assert nicho.main(["horarios", "--canal", "bia"]) == 0        # usa os concorrentes do estudo salvo
    assert (tmp_path / "yt" / "canais" / "bia" / "horarios.md").is_file()


def test_painel_mostra_concorrencia_e_horario(exe, tmp_path, monkeypatch):
    monkeypatch.setenv("YT_BR_DIR", str(tmp_path / "yt"))
    monkeypatch.delenv("YT_BR_CANAL", raising=False)
    monkeypatch.setattr(nicho, "ytdlp", lambda: exe)
    import subprocess
    subprocess.run([sys.executable, str(nicho.canais.__file__), "criar", "bia", "--nicho", "culinária"],
                   check=True, capture_output=True)
    nicho.main(["estudo", "--canal", "bia"])
    nicho.main(["horarios", "--canal", "bia"])
    painel = carregar("yt-canais/painel.py")
    d = painel.dados_canal("bia", datetime.date.today())
    j = painel.resumo_json(d)
    assert j["concorrencia"] and len(j["subnichos"]) == 6 and j["publicar"]["dia"]
    html = painel.bloco(d)
    assert "Publicar:" in html and "concorrência" in html


def test_sem_inscritos_o_tamanho_vem_das_views(tmp_path):
    f = tmp_path / "falso2.py"
    f.write_text(FALSO.replace('"channel_follower_count": insc,', ''), encoding="utf-8")
    exe2 = [sys.executable, str(f)]
    alta = nicho.medir(exe2, ["marmita da semana"], {})
    assert alta["tamanho_por"] == "views" and alta["concorrencia"] == "alta"
    boa = nicho.medir(exe2, ["bolo caseiro fácil"], {})
    assert boa["concorrencia"] in ("baixa", "média") and boa["demanda_nivel"] == "alta"


def test_numeros_nunca_vem_da_pagina_em_portugues(tmp_path):
    """Com lang=pt o yt-dlp lê "1,2 mi de visualizações" como 1: views e inscritos vêm da leitura
    normal, e a versão em português só confere o idioma de canal que parece estrangeiro."""
    f = tmp_path / "trad.py"
    f.write_text("""import sys, json
pt = "youtube:lang=pt" in sys.argv
if pt:
    es = [{"id": f"v{i}", "title": f"Frango na air fryer crocante e fácil {i}", "view_count": 3} for i in range(10)]
    print(json.dumps({"channel": "Canal BR", "channel_follower_count": 1, "entries": es}))
else:
    es = [{"id": f"v{i}", "title": f"Crispy chicken in the air fryer, easy and quick {i}", "view_count": 50000}
          for i in range(10)]
    print(json.dumps({"channel": "Canal BR", "channel_follower_count": 250000, "entries": es}))
""", encoding="utf-8")
    i = nicho.info_canal([sys.executable, str(f)], "https://www.youtube.com/@br", {})
    assert i["idioma"] == "pt" and i["titulos_traduzidos"]
    assert i["mediana"] == 50000 and i["inscritos"] == 250000


def test_busca_e_canal_em_portugues_nao_pedem_a_pagina_em_portugues(exe, tmp_path):
    log = tmp_path / "args.txt"
    f = tmp_path / "espiao.py"
    f.write_text(f"import sys, json\nopen({str(log)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
                 "print(json.dumps({'entries': [{'id': 'a', 'title': 'Como fazer o bolo de cenoura da vovó', "
                 "'view_count': 10}]*5}))\n", encoding="utf-8")
    e = [sys.executable, str(f)]
    nicho.buscar(e, "air fryer")
    nicho.info_canal(e, "https://www.youtube.com/@x", {})
    assert "lang=pt" not in log.read_text()


def test_sem_dados_diz_o_motivo(exe):
    m = nicho.medir(exe, ["pastel espanhol"], {})
    assert "1 de 1 canais do topo com títulos em outro idioma" in m["veredito"]


def test_dia_com_poucos_videos_nao_conta(exe):
    conc = [{"nome": "Gigante", "url": "https://www.youtube.com/@gigante"},
            {"nome": "Pequeno", "url": "https://www.youtube.com/@pequeno"}]
    h = nicho.horarios(exe, conc, hoje=datetime.date(2026, 12, 7))
    h["dias"][6] = {"dia": "domingo", "videos": 1, "multiplo_mediano": 23.22}
    md = nicho.horarios_markdown("Culinária", h)
    assert "| domingo | 1 | 23,22 (poucos vídeos, não conta) |" in md
    assert "vez(es) o normal em" in md


def test_numeros_como_o_youtube_escreve():
    for texto, n in (("1,2 mi", 1200000), ("32,5 mil", 32500), ("840", 840), ("3 mi", 3000000),
                     ("1.2M", 1200000), ("45K", 45000), ("1.234", 1234), ("47,4 milhões", 47400000),
                     ("1 milhão", 1000000), ("2,1 bilhões", 2100000000)):
        assert nicho.numero_br(texto) == n, texto


def test_inscritos_da_pagina_quando_o_ytdlp_nao_traz(tmp_path, monkeypatch):
    monkeypatch.setattr(nicho, "inscritos_da_pagina", INSCRITOS_REAL)   # a de verdade, com a página falsa
    real = nicho
    paginas = []

    def abrir(u):
        paginas.append(u)
        return 'Se ainda nao é inscrito... meta de 100 mil inscritos! "accessibilityLabel":"632 mil inscritos, 322 vídeos"'
    assert real.inscritos_da_pagina("https://www.youtube.com/@x", abrir) == 632000     # o rótulo, não a descrição
    assert paginas[0].endswith("/@x/videos?hl=pt-BR&gl=BR")
    rot = '"accessibilityLabel":"{} inscritos, 1,9 mil vídeos"'
    assert real.inscritos_da_pagina("https://www.youtube.com/@x", lambda u: rot.format("47,4 milhões de")) == 47400000
    assert real.inscritos_da_pagina("https://www.youtube.com/@x", lambda u: rot.format("876")) == 876
    assert real.inscritos_da_pagina("https://www.youtube.com/@x",
                                    lambda u: '"accessibilityLabel":"3.01M subscribers, 9 videos"') == 3010000
    assert real.inscritos_da_pagina("https://www.youtube.com/@x", lambda u: "nada") is None

    def falha(u):
        raise OSError("sem internet")
    assert real.inscritos_da_pagina("https://www.youtube.com/@x", falha) is None
    f = tmp_path / "semins.py"
    f.write_text(FALSO.replace('"channel_follower_count": insc,', ''), encoding="utf-8")
    i = real.info_canal([sys.executable, str(f)], "https://www.youtube.com/@gigante", {},
                        abrir=lambda u: '"accessibilityLabel":"3 milhões de inscritos, 40 vídeos"')
    assert i["inscritos"] == 3000000
