"""Título e thumbnail (yt-titulo/titulo.py) e descrição (yt-seo/descricao.py)."""

import json

import pytest

from conftest import carregar, rodar

titulo = carregar("yt-titulo/titulo.py")
descricao = carregar("yt-seo/descricao.py")


def tipos(r):
    return {p["tipo"] for p in r["problemas"]}


# ---------- titulo.py ----------

def test_titulo_bom_passa_limpo():
    r = titulo.check("Deixei uma IA cuidar do meu canal por 30 dias", "NÃO ENCOSTEI")
    assert tipos(r) <= {"celular"} and r["nota"] >= 90


def test_cortes_de_tamanho():
    assert "tamanho" in tipos(titulo.check("x " * 35))
    assert "celular" in tipos(titulo.check("Uma frase com mais de quarenta caracteres no total"))
    longo = titulo.check("a" * 101)
    assert any("não vai salvar" in p["msg"] for p in longo["problemas"])


def test_thumb_que_repete_o_titulo_ignorando_acento_e_caixa():
    r = titulo.check("Você está errando a thumbnail", "VOCE ERRANDO")
    assert "repete" in tipos(r)


def test_thumb_com_quatro_palavras_ja_e_demais():
    assert "thumb-longa" in tipos(titulo.check("Gastei 30 dias editando", "UM DOIS TRÊS QUATRO"))
    assert "thumb-longa" not in tipos(titulo.check("Gastei 30 dias editando", "NÃO ENCOSTEI NADA"))


def test_palavra_com_acento_conta_uma_vez_so():
    assert len(titulo.words("NÃO ENCOSTEI")) == 2


@pytest.mark.parametrize("t", ["O método INCRÍVEL pra crescer", "O segredo do algoritmo", "O guia definitivo de edição"])
def test_palavra_vaga(t):
    assert "vago" in tipos(titulo.check(t))


@pytest.mark.parametrize("t,tem", [("Ganhei 4 mil inscritos", True), ("Ganhei mil inscritos", True),
                                   ("Entrevistei a Ana Maria", True), ("Como crescer no YouTube", True),
                                   ("Como crescer no canal", False)])
def test_numero_ou_nome(t, tem):
    assert ("sem-numero" not in tipos(titulo.check(t))) == tem


def test_isca_e_caixa_alta():
    r = titulo.check("O SEGREDO QUE NINGUÉM CONTA (assista até o final)")
    assert {"isca", "grito"} <= tipos(r)


def test_sinal_de_menor_e_maior():
    assert "caractere" in tipos(titulo.check("Python <3 Claude"))


def test_cli_ranqueia_arquivo(arquivo):
    r = rodar("yt-titulo/titulo.py", arquivo("O segredo incrível\nDeixei uma IA cuidar do canal por 30 dias\n"),
              "--json")
    rows = json.loads(r.stdout)
    assert rows[0]["titulo"].startswith("Deixei")


# ---------- descricao.py ----------

DESC = """Montei a agenda de uploads da semana com o Claude e a exportação do YouTube Studio.
Planilha grátis: https://exemplo.com/planilha

0:00 Abertura
0:45 Exportando do Studio
3:10 O prompt

#youtube #claude
"""


def niveis(r, item):
    return [i["nivel"] for i in r["itens"] if i["item"] == item]


def test_previa_sao_as_duas_primeiras_linhas():
    r = descricao.check(DESC)
    assert r["previa"].startswith("Montei") and "0:00" not in r["previa"]
    assert len(r["previa"]) <= 150


def test_busca_ignora_acento():
    r = descricao.check(DESC, "Agenda de uploads", ["exportacao do youtube studio", "calendário editorial"])
    msg = [i["msg"] for i in r["itens"] if i["item"] == "BUSCA"][0]
    assert "1/2" in msg and "calendário editorial" in msg


def test_capitulos_validos_e_invalidos():
    assert niveis(descricao.check(DESC), "CAPÍTULOS") == ["OK"]
    ruim = DESC.replace("0:00 Abertura", "0:05 Abertura")
    assert niveis(descricao.check(ruim), "CAPÍTULOS") == ["ERRO"]


def test_link_de_afiliado_sem_identificacao_e_erro():
    r = descricao.check(DESC + "\nMeu microfone: https://amzn.to/abc123\n")
    assert "ERRO" in niveis(r, "PUBLICIDADE")


def test_publi_escondida_depois_do_mais_e_erro():
    r = descricao.check(DESC + "\n#publi Vídeo patrocinado pela Marca X.\n")
    assert "ERRO" in niveis(r, "PUBLICIDADE")


def test_publi_na_primeira_linha_passa():
    r = descricao.check("#publi Vídeo patrocinado pela Marca X.\n" + DESC)
    assert niveis(r, "PUBLICIDADE")[0] == "OK"


def test_parceria_sozinha_e_so_atencao():
    r = descricao.check(DESC + "\nFiz uma parceria com meu irmão nesse vídeo.\n")
    assert niveis(r, "PUBLICIDADE")[0] == "ATENÇÃO"


def test_hashtags_demais_e_com_acento():
    muitas = DESC + " ".join(f"#tag{i}" for i in range(61))
    assert "ERRO" in niveis(descricao.check(muitas), "HASHTAGS")
    assert "ATENÇÃO" in niveis(descricao.check(DESC + "#organização"), "HASHTAGS")


def test_limites():
    assert "ERRO" in niveis(descricao.check("a" * 5001), "TAMANHO")
    assert any(i["item"] == "CARACTERE" for i in descricao.check("use <b>negrito</b>")["itens"])
    assert "ERRO" in niveis(descricao.check(DESC, tags=",".join(["palavrachave"] * 50)), "TAGS")


def test_cli_codigo_de_saida(arquivo):
    assert rodar("yt-seo/descricao.py", arquivo(DESC)).returncode == 0
    assert rodar("yt-seo/descricao.py", arquivo(DESC), "--publi").returncode == 1


def test_palavra_comum_em_caixa_alta_nao_e_nome():
    t = carregar("yt-titulo/titulo.py")
    assert t.names("O SEGREDO QUE OS BANCOS NÃO QUEREM QUE VOCÊ SAIBA") == []
    assert "CLT" in t.names("A CLT mudou e ninguém te avisou")
