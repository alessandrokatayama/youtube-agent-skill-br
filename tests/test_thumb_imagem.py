"""thumb_imagem.py: legibilidade do texto, com OCR quando existe e heurística quando não."""

from PIL import Image, ImageDraw

from conftest import carregar, rodar

thumb_imagem = carregar("yt-titulo/thumb_imagem.py")


def imagem(tmp_path, nome="thumb.jpg", texto="TESTE"):
    p = tmp_path / nome
    im = Image.new("RGB", (320, 180), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([10, 60, 310, 120], fill="black")
    d.text((20, 80), texto, fill="white")
    im.save(p)
    return p


def test_sem_ocr_diz_que_nao_mediu(tmp_path, monkeypatch):
    monkeypatch.setattr(thumb_imagem, "OCR", False)
    r = thumb_imagem.analisar(str(imagem(tmp_path)), "SEM ACADEMIA")
    assert r["ocr_disponivel"] is False and r["palavras_ocr"] is None
    assert r["legibilidade"] in ("não medido", "duvidoso")
    assert any("sem OCR" in m for m in r["motivos"])
    assert len(r["checklist_rosto"]) == 4 and len(r["variacoes"]) == 3


def test_com_ocr_mede_a_altura_da_letra(tmp_path, monkeypatch):
    monkeypatch.setattr(thumb_imagem, "ler_texto_ocr", lambda caminho: [
        {"palavra": "SEM", "confianca": 90, "altura_feed_px": 12},
        {"palavra": "ACADEMIA", "confianca": 85, "altura_feed_px": 11}])
    r = thumb_imagem.analisar(str(imagem(tmp_path)))
    assert r["legibilidade"] == "legível"


def test_letra_pequena_no_feed_e_ilegivivel(tmp_path, monkeypatch):
    monkeypatch.setattr(thumb_imagem, "ler_texto_ocr", lambda caminho: [
        {"palavra": "texto", "confianca": 90, "altura_feed_px": 3}])
    r = thumb_imagem.analisar(str(imagem(tmp_path)))
    assert r["legibilidade"] == "ilegível"


def test_variacoes_sao_deterministicas():
    vs = thumb_imagem.sugerir_variacoes("Você está batendo o bolo do jeito errado")
    assert len(vs[0]["texto"].split()) <= 4
    assert vs[1]["texto"].endswith("?")
    assert len(vs[2]["texto"].split()) == 2
    assert vs[0]["texto"] and vs[1]["texto"] and vs[2]["texto"]


def test_cli_json(tmp_path, monkeypatch):
    monkeypatch.setattr(thumb_imagem, "OCR", False)
    r = rodar("yt-titulo/thumb_imagem.py", imagem(tmp_path), "--texto", "SEM ACADEMIA", "--json",
              env={"YT_BR_SEM_OCR": "1"})              # o CLI roda em outro processo: o monkeypatch não chega lá
    assert r.returncode == 0
    import json
    d = json.loads(r.stdout)
    assert d["legibilidade"] in ("não medido", "duvidoso") and len(d["variacoes"]) == 3
