"""Versão 1.5: comentarios.py, conferir.py e dublagem nas regras. Dados fictícios."""

import json
import sys
import types

import pytest
from conftest import SKILLS, carregar, rodar

com = carregar("yt-plano/comentarios.py")
conf = carregar("yt-auditoria/conferir.py")
canais = carregar("yt-canais/canais.py")


# ---------- comentarios.py ----------

COMS = [("Faz um vídeo sobre Chernobyl por favor!", 120, "Ana"),
        ("Fala sobre a tragédia de Chernobyl, seria incrível", 80, "Bia"),
        ("Queria ver um vídeo sobre o Césio 137 em Goiânia", 60, "Caio"),
        ("Faz sobre o Césio 137, aconteceu aqui no Brasil", 45, "Duda"),
        ("Faz um sobre Brumadinho", 30, "Edu"),
        ("Qual programa você usa para fazer as imagens?", 40, "Gu"),
        ("Que programa vc usa pra fazer essas imagens?", 22, "Hugo"),
        ("Como você faz as imagens desse vídeo?", 10, "Ivo"),
        ("Na verdade o terremoto foi em 1755, não em 1775", 90, "Jo"),
        ("Me chama no whats que te ensino a ganhar dinheiro +55 11 98888-7777", 0, "Kiko"),
        ("Parabéns, chama no telegram para receber", 0, "Canal Exemplo Oficial"),
        ("Que vídeo incrível, parabéns!", 15, "Lu"),
        ("Valeu demais pessoal", 1, "Canal Exemplo")]


def json_comentarios():
    return {"channel": "Canal Exemplo", "entries": [{"id": "x", "title": "Vídeo 1", "channel": "Canal Exemplo", "comments": [
        {"text": t, "like_count": l, "author": a, "author_is_uploader": a == "Canal Exemplo", "parent": "root"}
        for t, l, a in COMS] + [{"text": "Faz sobre Chernobyl!", "like_count": 3, "author": "Zé", "parent": "abc"}]}]}


@pytest.fixture
def analise():
    canal, coms = com.ler_json(json_comentarios())
    return com.analisar(canal, coms)


def test_temas_pedidos_contam_cada_comentario_uma_vez(analise):
    t = {x["tema"]: x for x in analise["temas"]}
    assert t["Chernobyl"]["pedidos"] == 2 and t["Chernobyl"]["curtidas"] == 200     # a resposta não conta
    assert t["Césio"]["pedidos"] == 2                                              # "Césio" e "Césio 137" juntos
    assert analise["temas"][0]["tema"] == "Chernobyl"


def test_perguntas_parecidas_viram_um_grupo(analise):
    g = analise["perguntas"][0]
    assert g["vezes"] == 3 and "imagens" in g["palavras"]


def test_pergunta_sobre_o_video_nao_vira_pedido(analise):
    assert not any("imagens desse" in g["exemplo"] for g in analise["pedidos"])


def test_correcao_e_golpes(analise):
    assert "1755" in analise["correcoes"][0]["texto"]
    assert analise["golpes"]["total"] == 2 and analise["golpes"]["se_passam_pelo_canal"] == 1


def test_resposta_do_proprio_canal_fica_de_fora(analise):
    assert analise["do_canal"] == 1


@pytest.mark.parametrize("texto,pedido", [
    ("Faz um vídeo sobre o Titanic", True), ("Parte 2 por favor!", True), ("Você podia falar da Lua", True),
    ("Como faz o efeito desse vídeo?", False), ("Ótimo vídeo", False),
])
def test_reconhece_pedido(texto, pedido):
    assert bool(com.PEDIDO.search(texto)) == pedido


def test_le_txt_e_csv(arquivo):
    _, a = com.ler(str(arquivo("Faz sobre Chernobyl\n\nFaz sobre Chernobyl de novo\n", "c.txt")))
    assert len(a) == 2
    _, b = com.ler(str(arquivo("autor,comentario,curtidas\nAna,Faz sobre Chernobyl,10\n", "c.csv")))
    assert b[0]["curtidas"] == 10 and b[0]["texto"] == "Faz sobre Chernobyl"


def test_cli_grava_no_canal(base_canais, tmp_path):
    rodar("yt-canais/canais.py", "criar", "ex", "--nicho", "historia")
    j = tmp_path / "c.json"
    j.write_text(json.dumps(json_comentarios()), encoding="utf-8")
    r = rodar("yt-plano/comentarios.py", j, "--canal", "ex")
    assert r.returncode == 0, r.stderr
    assert "TEMAS PEDIDOS" in r.stdout and "GOLPES" in r.stdout
    assert "Chernobyl" in (base_canais / "canais" / "ex" / "comentarios.md").read_text(encoding="utf-8")


def test_coletar_pede_comentarios_ao_ytdlp_e_enxuga(tmp_path, monkeypatch):
    falso = tmp_path / "f.py"
    falso.write_text("import json, sys\n"
                     "assert '--write-comments' in sys.argv\n"
                     "print(json.dumps({'channel': 'C', 'entries': [{'id': 'a', 'title': 'T', 'formats': [1]*99,\n"
                     "  'comments': [{'text': 'Faz sobre Marte', 'like_count': 2, 'author': 'x', 'html': 'lixo'}]}]}))\n",
                     encoding="utf-8")
    monkeypatch.setitem(sys.modules, "calibrar", types.SimpleNamespace(ytdlp=lambda: [sys.executable, str(falso)]))
    saida = tmp_path / "s.json"
    com.coletar("@c", 3, 50, str(saida))
    texto = saida.read_text(encoding="utf-8")
    assert "formats" not in texto and "html" not in texto and "Faz sobre Marte" in texto


# ---------- conferir.py ----------

def test_spearman():
    assert conf.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == 1.0
    assert conf.spearman([1, 2, 3, 4], [40, 30, 20, 10]) == -1.0
    assert conf.spearman([1, 2], [1, 2]) is None


NOTAS = [55, 50, 48, 45, 42, 40, 38, 30, 28, 25, 22, 20, 18, 15]
VIEWS = [90000, 70000, 60000, 50000, 40000, 30000, 26000, 9000, 8000, 7000, 5000, 4000, 3000, 2000]


@pytest.fixture
def canal_conferido(base_canais, tmp_path):
    rodar("yt-canais/canais.py", "criar", "ex", "--nicho", "historia")
    vids, hist = [], ["# Histórico", ""]
    for i, (n, v) in enumerate(zip(NOTAS, VIEWS)):
        dia = f"2026-{(i % 9) + 1:02d}-{(i % 27) + 1:02d}"
        vids.append({"id": f"v{i:02d}", "title": f"Vídeo {i}", "view_count": v, "duration": 900,
                     "upload_date": dia.replace("-", "")})
        hist.append(f"- {dia} | gancho: a-cena | nota_gancho: {n} | título: Vídeo {i} | nota_titulo: {60 + i} | id: v{i:02d}")
    vids.append({"id": "novo", "title": "Vídeo novo", "view_count": 50, "duration": 900, "upload_date": "20261203"})
    hist.append("- 2026-12-03 | gancho: a-cena | nota_gancho: 50 | título: Vídeo novo | id: novo")
    hist.append("- 2026-11-01 | gancho: o-erro | título: Vídeo que não está nos dados")
    (base_canais / "canais" / "ex" / "historico.md").write_text("\n".join(hist) + "\n", encoding="utf-8")
    j = tmp_path / "publico.json"
    j.write_text(json.dumps({"entries": vids}), encoding="utf-8")
    return j


def test_conferir_acerta_erra_e_aguarda(canal_conferido):
    r = rodar("yt-auditoria/conferir.py", canal_conferido, "--canal", "ex", "--hoje", "2026-12-05", "--json")
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    por = {v["titulo"]: v for v in d["videos"]}
    assert por["Vídeo novo"]["etapa"] == "aguarde" and por["Vídeo novo"]["acertou"] is None
    assert por["Vídeo 0"]["acertou"] is True                         # nota 55 (FORTE), muito acima da mediana
    assert por["Vídeo que não está nos dados"]["achado"] is False
    assert d["resumo"]["nota_gancho"]["leitura"] == "AJUDA" and d["resumo"]["nota_gancho"]["correlacao"] > 0.9
    assert d["resumo"]["nota_titulo"]["leitura"] == "NÃO AJUDA"     # nota do título sobe quando as views caem


def test_conferir_texto_avisa_o_que_falta(canal_conferido):
    r = rodar("yt-auditoria/conferir.py", canal_conferido, "--canal", "ex", "--hoje", "2026-12-05")
    assert "CONFERÊNCIA" in r.stdout and "sem nota_gancho" in r.stdout and "sem id" in r.stdout


def test_gravar_faixas_do_canal_e_o_gancho_usa(canal_conferido, base_canais):
    r = rodar("yt-auditoria/conferir.py", canal_conferido, "--canal", "ex", "--hoje", "2026-12-05", "--gravar-faixas")
    assert r.returncode == 0, r.stderr
    f = json.loads((base_canais / "canais" / "ex" / "faixas.json").read_text(encoding="utf-8"))
    assert f["videos"] == 14 and 15 < f["ok"] < f["forte"] <= 55
    faixas = canais.faixas_gancho(canal="ex")
    assert (faixas["ok"], faixas["forte"]) == (f["ok"], f["forte"]) and "próprio canal" in faixas["origem"]


def test_nao_grava_faixas_com_poucos_videos(base_canais, tmp_path):
    rodar("yt-canais/canais.py", "criar", "ex")
    (base_canais / "canais" / "ex" / "historico.md").write_text(
        "- 2026-01-01 | nota_gancho: 40 | título: A | id: a\n", encoding="utf-8")
    j = tmp_path / "p.json"
    j.write_text(json.dumps({"entries": [{"id": "a", "title": "A", "view_count": 10, "duration": 900,
                                          "upload_date": "20260101"}]}), encoding="utf-8")
    r = rodar("yt-auditoria/conferir.py", j, "--canal", "ex", "--gravar-faixas", "--hoje", "2026-12-05")
    assert r.returncode == 1 and "precisa de 12" in r.stderr


# ---------- dublagem ----------

def test_regras_falam_de_dublagem():
    texto = (SKILLS / "yt-canais" / "regras.md").read_text(encoding="utf-8")
    assert "## Dublagem automática e outros idiomas" in texto and "answer/15569972" in texto
    assert "Outros idiomas" in (SKILLS / "yt-seo" / "SKILL.md").read_text(encoding="utf-8")


# ---------- regressões do primeiro teste com comentários reais (textos parecidos, não copiados) ----------

@pytest.mark.parametrize("texto", [
    "Essas tragédias fazem parte da natureza.",
    "Ele conta a História de um jeito bonito, parabéns.",
    "Que preguiça usar IA pra fazer vídeos de história.",
])
def test_nao_e_pedido(texto):
    assert not com.PEDIDO.search(texto)


@pytest.mark.parametrize("texto", [
    "O maior erro do homem é achar que manda na natureza.",
    "No meu ponto de vista o erro está na sociedade.",
])
def test_opiniao_com_erro_nao_e_correcao(texto):
    assert not com.CORRECAO.search(texto)


@pytest.mark.parametrize("texto", ["Na verdade o terremoto foi em 1755", "Corrigindo: eram 300 pessoas",
                                   "Você errou o ano, não foi em 1912"])
def test_correcao_de_fato(texto):
    assert com.CORRECAO.search(texto)


def test_tema_em_minuscula_e_sem_o_nome_de_quem_pede():
    pedidos = [{"texto": "Já faça a história de cracatoa por favor", "curtidas": 0},
               {"texto": "Eu Marcos Silva queria saber sobre a ilha de Páscoa", "curtidas": 2}]
    nomes = {t["tema"] for t in com.temas(pedidos)}
    assert "Cracatoa" in nomes and "Páscoa" in nomes and not any("Marcos" in n for n in nomes)


def test_tema_ja_feito_mesmo_com_erro_de_digitacao():
    t = com.temas([{"texto": "Faz um vídeo sobre a tragédia de Galviston", "curtidas": 1}],
                  titulos=["A TRAGÉDIA DE GALVESTON: A cidade que o mar apagou"])
    assert t and all(x["ja_feito"] for x in t)


def test_citados_sem_pedir_so_caso_ou_nome_proprio():
    coms = [{"texto": "Aqui na Cidade de Caraguatatuba houve uma tragédia parecida", "curtidas": 3},
            {"texto": "Procurem sobre a catástrofe de halifax de 1917", "curtidas": 1},
            {"texto": "Li isso num livro de mitologia quando criança", "curtidas": 9}]
    nomes = {t["tema"] for t in com.citados(coms)}
    assert {"Caraguatatuba", "Halifax"} <= nomes and "Mitologia" not in nomes


def test_falsa_parceria_em_ingles_e_spam():
    assert com.GOLPE.search("Hey! Do you have a business contact?")
