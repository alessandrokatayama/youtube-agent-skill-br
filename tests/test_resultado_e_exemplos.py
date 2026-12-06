"""resultado.py (o que funciona no próprio canal) e a pasta exemplos/, rodada de ponta a ponta."""

import json
import zipfile

import pytest

from conftest import RAIZ, carregar, rodar

resultado = carregar("yt-auditoria/resultado.py")
EX = RAIZ / "exemplos"


# ---------- leitura da exportação do Studio ----------

@pytest.mark.parametrize("valor,esperado", [
    ("48200", 48200), ("48.200", 48200), ("1.234.567", 1234567), ("7,9", 7.9), ("7.9", 7.9),
    ("12,345", 12345), ("1.234,5", 1234.5), ("0:03:45", 225), ("3:45", 225), ("12%", 12), ("", None), ("—", None),
])
def test_numero(valor, esperado):
    assert resultado.numero(valor) == esperado


@pytest.mark.parametrize("nome,chave", [
    ("Conteúdo", "id"), ("Content", "id"), ("Título do vídeo", "titulo"), ("Video title", "titulo"),
    ("Visualizações", "views"), ("Views", "views"), ("Taxa de cliques de impressões (%)", "ctr"),
    ("Impressions click-through rate (%)", "ctr"), ("Porcentagem média visualizada (%)", "pct"),
    ("Average percentage viewed (%)", "pct"), ("Duração média da visualização", "duracao_media"),
    ("Duração", "duracao"), ("Tempo de exibição (horas)", "horas"), ("Impressões", "impressoes"),
])
def test_colunas_em_portugues_e_ingles(nome, chave):
    assert resultado.coluna(nome) == chave


def test_le_a_exportacao_de_exemplo_sem_a_linha_total():
    vids = resultado.ler_exportacao(str(EX / "studio-conteudo.csv"))
    assert len(vids) == 23 and all(v["titulo"] for v in vids)
    assert vids[0]["views"] == 48200 and vids[0]["ctr"] == 7.9 and vids[0]["duracao"] == 612


def test_exportacao_em_ingles(arquivo):
    linhas = ["Content,Video title,Video publish time,Duration,Views,Impressions click-through rate (%)",
              "Total,,,,1000,"] + [f"id{i},Video {i},Jan 1 2026,600,{100 + i},5.0" for i in range(8)]
    vids = resultado.ler_exportacao(str(arquivo("\n".join(linhas), "en.csv")))
    assert len(vids) == 8 and vids[0]["ctr"] == 5.0


def test_le_o_zip_da_exportacao(tmp_path):
    z = tmp_path / "exportacao.zip"
    with zipfile.ZipFile(z, "w") as fh:
        fh.writestr("Dados do gráfico.csv", "x,y\n1,2\n")
        fh.writestr("Dados da tabela.csv", (EX / "studio-conteudo.csv").read_text(encoding="utf-8"))
    assert len(resultado.ler_exportacao(str(z))) == 23


def test_le_utf16_do_windows(tmp_path):
    p = tmp_path / "ps.csv"
    p.write_bytes(b"\xff\xfe" + (EX / "studio-conteudo.csv").read_text(encoding="utf-8").encode("utf-16-le"))
    assert len(resultado.ler_exportacao(str(p))) == 23


def test_arquivo_sem_as_colunas_explica(arquivo):
    with pytest.raises(ValueError, match="Dados da tabela"):
        resultado.ler_exportacao(str(arquivo("a,b\n1,2\n", "x.csv")))


# ---------- histórico ----------

def test_historico_aceita_id_e_nome_da_formula(arquivo):
    h = arquivo("- 2026-01-01 | gancho: O Erro | título: Meu vídeo | thumb: X\n"
                "- 2026-01-02 | gancho: a-lista | primeira: \"Sete coisas\" | id: abc123XYZ_0\n"
                "texto solto que não é linha de histórico\n", "historico.md")
    por_titulo, por_id = resultado.ler_historico(str(h))
    assert por_titulo["meu video"]["gancho"] == "o-erro"
    assert por_id["abc123XYZ_0"]["gancho"] == "a-lista"


# ---------- análise ----------

@pytest.fixture(scope="module")
def analise():
    vids = resultado.ler_exportacao(str(EX / "studio-conteudo.csv"))
    return resultado.analisar(vids, resultado.ler_historico(str(EX / "historico.md")))


def grupo(lista, fmt, fid):
    return next(g for g in lista if g["formato"] == fmt and g["formula_id"] == fid)


def test_shorts_e_longos_separados(analise):
    assert analise["formatos"]["longo"]["videos"] == 17 and analise["formatos"]["short"]["videos"] == 6


def test_formulas_de_titulo_com_veredito(analise):
    assert resultado.veredito(grupo(analise["titulos"], "longo", "eu-testei")) == "FUNCIONA AQUI"
    assert resultado.veredito(grupo(analise["titulos"], "longo", "a-lista")) == "não funciona aqui"


def test_menos_de_tres_videos_nao_tem_veredito(analise):
    g = grupo(analise["titulos"], "longo", "o-erro")
    assert g["videos"] < 3 and resultado.veredito(g) == "pouco dado"


def test_tabela_de_gancho_so_com_o_que_esta_no_historico(analise):
    assert all(g["formula_id"] for g in analise["ganchos"])
    assert analise["fora_do_historico"] == 13


def test_formato_com_poucos_videos_fica_de_fora():
    vids = [{"id": str(i), "titulo": f"Vídeo {i}", "views": 100, "duracao": 600} for i in range(8)]
    vids += [{"id": "s", "titulo": "Short", "views": 9999, "duracao": 30}]
    for v in vids:
        for k in ("ctr", "pct"):
            v[k] = None
    a = resultado.analisar(vids)
    assert "short" not in a["formatos"] and a["avisos"]


def test_cli_grava_resultados_na_pasta_do_canal(base_canais):
    env = {"YT_BR_DIR": str(base_canais)}
    rodar("yt-canais/canais.py", "criar", "exemplo", env=env)
    (base_canais / "canais" / "exemplo" / "historico.md").write_text(
        (EX / "historico.md").read_text(encoding="utf-8"), encoding="utf-8")
    r = rodar("yt-auditoria/resultado.py", EX / "studio-conteudo.csv", "--canal", "exemplo", env=env)
    assert r.returncode == 0, r.stderr
    md = (base_canais / "canais" / "exemplo" / "resultados.md").read_text(encoding="utf-8")
    assert "Eu Testei" in md and "FUNCIONA AQUI" in md


# ---------- a pasta exemplos/, de ponta a ponta ----------

EXEMPLOS = [
    # (script, argumentos, código de saída esperado, texto que tem que aparecer)
    ("yt-roteiro/gancho.py", ["ganchos.txt"], 0, "vencedor: Você está batendo o bolo"),
    ("yt-titulo/titulo.py", ["titulos.txt"], 0, "isca"),
    ("yt-roteiro/batidas.py", ["roteiro.txt", "--alvo", "2:30"], 1, "Pedido de inscrição"),
    ("yt-edicao/cortes.py", ["video.srt"], 0, "REPETIÇÃO"),
    ("yt-capitulos/capitulos.py", ["video.srt", "--alvo", "5"], 0, "0:00"),
    ("yt-capitulos/capitulos.py", ["--validar", "descricao.txt"], 0, "VALE"),
    ("yt-retencao/retencao.py", ["retencao.csv", "--transcricao", "video.srt"], 0, "patrocinador"),
    ("yt-shorts/trechos.py", ["video.srt", "--top", "3"], 0, "Você está batendo o bolo"),
    ("yt-seo/descricao.py", ["descricao.txt"], 1, "PUBLICIDADE"),
    ("yt-auditoria/resultado.py", ["studio-conteudo.csv", "--historico", "historico.md"], 0, "FUNCIONA AQUI"),
    ("yt-humano/detectar.py", ["roteiro.txt"], None, "VOZ"),
]


@pytest.mark.parametrize("script,args,codigo,texto", EXEMPLOS, ids=[f"{e[0]} {e[1][0]}" for e in EXEMPLOS])
def test_cada_exemplo_roda(script, args, codigo, texto):
    caminhos = [str(EX / a) if (EX / a).exists() else a for a in args]
    r = rodar(script, *caminhos)
    if codigo is not None:
        assert r.returncode == codigo, r.stdout + r.stderr
    assert texto in r.stdout, r.stdout[-800:]


def test_publi_do_exemplo_vira_um_penhasco_so():
    r = rodar("yt-retencao/retencao.py", EX / "retencao.csv", "--transcricao", EX / "video.srt", "--json")
    cliffs = json.loads(r.stdout)["penhascos"]
    assert len([c for c in cliffs if c["perdeu"] > 3]) == 1


def test_publi_nao_vira_short():
    r = rodar("yt-shorts/trechos.py", EX / "video.srt", "--top", "10", "--json")
    assert not any("patrocinador" in c["primeira"].lower() or "cupom" in c["ultima"].lower()
                   for c in json.loads(r.stdout))


def test_todo_exemplo_esta_no_leia_me():
    leia = (EX / "README.md").read_text(encoding="utf-8")
    for arq in EX.rglob("*"):
        if arq.is_file() and arq.name != "README.md":
            assert arq.name in leia, arq.name


def test_exemplos_sao_ficticios():
    for arq in EX.rglob("*"):
        if not arq.is_file():
            continue
        texto = arq.read_text(encoding="utf-8").lower()
        for real in ("geninho", "mais empório", "maisemporio", "alviverde"):
            assert real not in texto, (arq.name, real)


def test_financas_esta_em_queda_e_a_publi_esta_certa():
    r = rodar("yt-auditoria/resultado.py", EX / "financas" / "studio-conteudo.csv",
              "--historico", EX / "financas" / "historico.md")
    assert r.returncode == 0 and "CAINDO" in r.stdout, r.stdout[-800:]
    r = rodar("yt-seo/descricao.py", EX / "financas" / "descricao.txt")
    assert r.returncode == 0, r.stdout + r.stderr
    painel = (EX / "financas" / "painel.html").read_text(encoding="utf-8")
    assert "financas-da-lia" in painel and "cozinha-da-bia" in painel
    assert "O que fazer agora" in painel and "CAINDO" in painel
