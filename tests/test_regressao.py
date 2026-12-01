"""Erros do pacote original que esta adaptação corrige. Se um destes falhar, o erro voltou.

Todos foram reproduzidos rodando os scripts originais com texto em português ou
com arquivos exportados por um Studio em português.
"""

import json

from conftest import carregar, rodar

cortes = carregar("yt-edicao/cortes.py")
capitulos = carregar("yt-capitulos/capitulos.py")
titulo = carregar("yt-titulo/titulo.py")
retencao = carregar("yt-retencao/retencao.py")
gancho = carregar("yt-roteiro/gancho.py")
swipe = carregar("yt-viral/swipe.py")


def test_acento_nao_apaga_a_letra_na_comparacao_de_recomeco():
    # Original: norm("A ação") virava ['a', 'ao'], e "atenção" virava "ateno".
    assert cortes.norm("A ação é sempre útil") == ["a", "acao", "e", "sempre", "util"]


def test_acento_nao_quebra_a_palavra_do_capitulo():
    # Original: "câmera" virava "mera" no título sugerido.
    assert "câmera" in capitulos.keywords("A câmera e a câmera de novo").values()


def test_palavra_com_til_conta_como_uma_na_thumbnail():
    # Original: "NÃO ENCOSTEI EM NADA HOJE" contava 6 palavras, porque partia no "Ã".
    assert len(titulo.words("NÃO ENCOSTEI EM NADA HOJE")) == 5


def test_quatro_palavras_na_thumbnail_ja_avisa():
    # Original: dizia que três era o teto, mas só avisava acima de quatro.
    r = titulo.check("Gastei 30 dias editando", "QUATRO PALAVRAS AQUI AGORA")
    assert any(p["tipo"] == "thumb-longa" for p in r["problemas"])


def test_numero_por_extenso_e_nome_contam_no_titulo():
    # Original: só dígito contava, apesar da mensagem falar em "número, data ou nome".
    for t in ("Ganhei mil inscritos sem anúncio", "Testei o Claude no meu canal"):
        assert not any(p["tipo"] == "sem-numero" for p in titulo.check(t)["problemas"])


def test_csv_com_ponto_e_virgula_e_virgula_decimal(arquivo):
    # Original: "could not read at least 8 data points" com o arquivo de um Studio em português.
    linhas = "pos;ret\n" + "\n".join(f"{x};{100 - x * 0.45:.1f}".replace(".", ",") for x in range(101))
    rows, _ = retencao.load_csv(str(arquivo(linhas, "r.csv")))
    assert len(rows) == 101 and rows[10][1] == 95.5


def test_duracao_antes_do_arquivo(arquivo):
    # Original: "--duration 600 arquivo.csv" imprimia a ajuda, porque pegava "600" como arquivo.
    linhas = "\n".join(f"{x},{100 - x * 0.4:.1f}" for x in range(101))
    r = rodar("yt-retencao/retencao.py", "--duracao", "600", arquivo(linhas, "r.csv"))
    assert r.returncode == 0 and "VAZAMENTO" in r.stdout


def test_fala_da_queda_olha_a_janela_inteira(arquivo):
    # Original: procurava a fala só em volta do início do intervalo e perdia o que foi dito no fim dele.
    rows = [(x, 100 - x * 0.2 - (6 if x >= 40 else 0)) for x in range(101)]
    out = retencao.analyse(rows, 600, "porcentagem")
    c = [c for c in out["penhascos"] if c["perdeu"] > 5][0]
    assert c["segundo"] == 234 and c["ate_segundo"] == 240


def test_cortes_sobrepostos_nao_somam_duas_vezes():
    assert cortes.removed_seconds([{"inicio": 1, "fim": 3}, {"inicio": 2, "fim": 4}]) == 3


def test_empate_de_formula_e_igual_no_gancho_e_no_swipe():
    # Original: hookscore.py desempatava pela ordem do arquivo e swipe.py pela ordem alfabética invertida.
    vids = [{"channel": "C", "title": t, "views": v, "url": "", "duration": 600}
            for t, v in [("Por que isso?", 10), ("a", 10), ("b", 10), ("c", 100)]]
    res = swipe.analyse(vids, 0)
    por_titulo = {r["titulo"]: r["formula_id"] for r in res["outliers"]}
    assert por_titulo["Por que isso?"] == gancho.classify("Por que isso?")[0]


def test_shorts_nao_entram_na_mediana_dos_longos():
    # Original: uma mediana só por canal, com Short e longo misturados.
    vids = [{"channel": "C", "title": f"l{i}", "views": 10000, "url": "", "duration": 600} for i in range(4)]
    vids += [{"channel": "C", "title": f"s{i}", "views": 500000, "url": "/shorts/x", "duration": 30} for i in range(4)]
    assert not swipe.analyse(vids, 2)["outliers"]


def test_json_do_ytdlp_com_abas(arquivo):
    # O -J de um canal inteiro vem com uma aba (Vídeos, Shorts) dentro da outra.
    d = {"channel": "Canal", "entries": [{"title": "Canal - Vídeos", "entries": [
        {"title": f"v{i}", "view_count": 10, "url": f"u{i}", "duration": 300} for i in range(4)]}]}
    vids = swipe.read_file(str(arquivo(json.dumps(d), "abas.json")))
    assert len(vids) == 4 and all(v["channel"] == "Canal" for v in vids)
