"""painel.py: a página com todos os canais. Dados fictícios."""

import json

from conftest import rodar


def criar(base, nome, *extra):
    r = rodar("yt-canais/canais.py", "criar", nome, *extra, env={"YT_BR_DIR": str(base)})
    assert r.returncode == 0, r.stderr
    return base / "canais" / nome


def publico(pasta, views, datas):
    ents = [{"id": f"v{i:02d}", "title": f"Vídeo {i}", "view_count": v, "duration": 900, "upload_date": d,
             "like_count": v // 50} for i, (v, d) in enumerate(zip(views, datas))]
    (pasta / "canal-publico.json").write_text(json.dumps({"entries": ents}), encoding="utf-8")


SEMANAS = ["20260704", "20260711", "20260718", "20260725", "20260801", "20260808", "20260815", "20260822"]


def test_painel_sem_canal(base_canais, tmp_path):
    r = rodar("yt-canais/painel.py", "--saida", tmp_path / "p.html")
    assert r.returncode == 0 and "Nenhum canal" in (tmp_path / "p.html").read_text(encoding="utf-8")


def test_canal_novo_pede_voz_e_arroba(base_canais):
    criar(base_canais, "bia", "--nicho", "culinaria")
    r = rodar("yt-canais/painel.py", "--json")
    d = json.loads(r.stdout)[0]
    assert d["nicho"] == "culinaria" and "voz.md" in d["acao"]


def test_canal_com_dados_mostra_leituras_e_acao(base_canais):
    p = criar(base_canais, "hist", "--nicho", "historia", "--arroba", "@exemplo")
    (p / "voz.md").write_text("# Voz\nTom calmo, narrativo.\n", encoding="utf-8")
    publico(p, [900000, 600000, 400000, 200000, 20000, 9000, 5000, 3000], SEMANAS)
    r = rodar("yt-canais/painel.py", env={"YT_BR_HOJE": "2026-09-30"})
    assert r.returncode == 0, r.stderr
    assert "Atrasado" in r.stdout                                    # último em 22/08, ritmo semanal
    html = (base_canais / "painel.html").read_text(encoding="utf-8")
    for parte in ("hist", "@exemplo", "tendência", "CAINDO", "Melhores", "Piores", "Cuidados do nicho", "<svg"):
        assert parte in html, parte


def test_canal_em_dia_e_caindo_com_alcance_pede_embalagem(base_canais):
    p = criar(base_canais, "hist", "--nicho", "historia", "--arroba", "@exemplo")
    (p / "voz.md").write_text("# Voz\nPreenchido.\n", encoding="utf-8")
    publico(p, [900000, 600000, 400000, 200000, 20000, 9000, 5000, 3000], SEMANAS)
    ents = json.loads((p / "canal-publico.json").read_text(encoding="utf-8"))
    for k, e in enumerate(ents["entries"]):                          # fracos com mais curtidas por view
        e["like_count"] = e["view_count"] // (10 if k >= 4 else 60)
    (p / "canal-publico.json").write_text(json.dumps(ents), encoding="utf-8")
    d = json.loads(rodar("yt-canais/painel.py", "--json", env={"YT_BR_HOJE": "2026-08-25"}).stdout)[0]
    assert "embalagem" in d["acao"]


def test_json_quebrado_nao_derruba_o_painel(base_canais):
    p = criar(base_canais, "x", "--nicho", "games")
    (p / "canal-publico.json").write_text("{quebrado", encoding="utf-8")
    r = rodar("yt-canais/painel.py")
    assert r.returncode == 0 and "não consegui ler" in (base_canais / "painel.html").read_text(encoding="utf-8")


# ---------- só português do Brasil ----------

def test_titulos_em_ingles_geram_aviso():
    from conftest import carregar
    res = carregar("yt-auditoria/resultado.py")
    vids = [{"id": str(i), "titulo": t, "views": 1000 * (i + 1), "duracao": 900, "ctr": None, "pct": None, "publicado": ""}
            for i, t in enumerate(["How to bake the best bread", "The secret of the perfect cake", "What you need to know",
                                   "Why your bread is flat", "The best oven for your home", "How to cook rice"])]
    assert any("não parecem português" in a for a in res.analisar(vids)["avisos"])
    vids_pt = [dict(v, titulo=t) for v, t in zip(vids, ["Como fazer pão em casa", "O segredo do bolo perfeito",
               "O que você precisa saber", "Por que o seu pão não cresce", "O melhor forno para a sua casa",
               "Como fazer arroz soltinho"])]
    assert not any("não parecem português" in a for a in res.analisar(vids_pt)["avisos"])


def test_comentarios_em_ingles_geram_aviso():
    from conftest import carregar
    com = carregar("yt-plano/comentarios.py")
    cs = [{"texto": t, "curtidas": 0, "video": "", "autor": "", "do_canal": False, "resposta": False}
          for t in ["Great video, thanks!", "Amazing story", "Please make one about Rome", "Love this channel"]]
    assert com.analisar("", cs, titulos=[])["portugues"] is False


def test_painel_mostra_pautas_recentes_do_nicho_e_escapa(base_canais):
    p = criar(base_canais, "bia", "--nicho", "culinaria")
    (p / "voz.md").write_text("# Voz\nPreenchido.\n", encoding="utf-8")
    (base_canais / "pautas").mkdir()
    (base_canais / "pautas" / "culinaria.json").write_text(json.dumps({"data": "2026-12-01", "videos": [
        {"titulo": "Bolo <b>de pote</b>", "canal": "Pequeno", "multiplo": 60.0}]}), encoding="utf-8")
    rodar("yt-canais/painel.py", env={"YT_BR_HOJE": "2026-12-06"})
    html = (base_canais / "painel.html").read_text(encoding="utf-8")
    assert "Explodiram no nicho" in html and "60,0x" in html and "&lt;b&gt;" in html
    rodar("yt-canais/painel.py", env={"YT_BR_HOJE": "2027-01-30"})                  # pauta velha some
    assert "Explodiram no nicho" not in (base_canais / "painel.html").read_text(encoding="utf-8")
