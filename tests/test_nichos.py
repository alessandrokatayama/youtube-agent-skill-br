"""O pacote se adapta ao nicho: nichos.json, nicho no canal, faixas por nicho e exemplos variados."""

import json
import re

import pytest
from conftest import carregar, ler_json, rodar

canais = carregar("yt-canais/canais.py")
gancho = carregar("yt-roteiro/gancho.py")

NICHOS = ler_json("yt-canais/nichos.json")["nichos"]
FORMULAS = ler_json("yt-roteiro/ganchos.json")["hooks"]
IDS = {f["id"] for f in FORMULAS}


# ---------- nichos.json ----------

@pytest.mark.parametrize("chave", list(NICHOS))
def test_cada_nicho_tem_nome_cuidados_e_ganchos_validos(chave):
    n = NICHOS[chave]
    assert n["nome"] and n["cuidados"], chave
    assert set(n["ganchos"]) <= IDS, set(n["ganchos"]) - IDS
    assert chave == canais.slug(chave)


def test_nichos_nao_trazem_numero_inventado():
    """Formato e cuidado são texto; número de plataforma mora no regras.json, com data."""
    for chave, n in NICHOS.items():
        for txt in n["cuidados"] + n["formatos"] + [n["provas"]]:
            assert not re.search(r"\d", txt), (chave, txt)


def test_existe_o_nicho_outro():
    assert "outro" in NICHOS


@pytest.mark.parametrize("texto,esperado", [
    ("receitas de bolo", "culinaria"),
    ("Educação Financeira", "financas"),
    ("canal de treino em casa", "saude-fitness"),
    ("gameplay de minecraft", "games"),
    ("futebol e brasileirão", "esporte"),
    ("dicas para o ENEM", "educacao"),
    ("adestramento de cachorro", "pets"),
    ("financas", "financas"),
    ("aquarismo marinho", None),
    ("", None),
])
def test_acha_o_nicho_pelas_palavras_do_usuario(texto, esperado):
    assert canais.achar_nicho(texto) == esperado


# ---------- nicho no canal ----------

def cli(base, *args):
    return rodar("yt-canais/canais.py", *args, env={"YT_BR_DIR": str(base)})


def meta(base, nome):
    return json.loads((base / "canais" / nome / "canal.json").read_text(encoding="utf-8"))


def test_criar_com_nicho_em_palavras(base_canais):
    r = cli(base_canais, "criar", "bia", "--nicho", "receitas de bolo")
    assert r.returncode == 0 and "culinaria" in r.stdout
    m = meta(base_canais, "bia")
    assert m["nicho"] == "culinaria" and m["assunto"] == "receitas de bolo"


def test_nicho_desconhecido_vira_outro_e_guarda_o_assunto(base_canais):
    cli(base_canais, "criar", "peixes", "--nicho", "aquarismo marinho")
    m = meta(base_canais, "peixes")
    assert m["nicho"] == "outro" and m["assunto"] == "aquarismo marinho"


def test_definir_muda_o_nicho_sem_mexer_no_resto(base_canais):
    cli(base_canais, "criar", "x", "--ppm", "170")
    assert cli(base_canais, "definir", "x", "--nicho", "games").returncode == 0
    m = meta(base_canais, "x")
    assert m["nicho"] == "games" and m["ppm"] == 170


def test_definir_sem_nada_avisa(base_canais):
    cli(base_canais, "criar", "x")
    assert cli(base_canais, "definir", "x").returncode == 2


def test_nicho_mostra_os_cuidados_do_canal(base_canais):
    cli(base_canais, "criar", "grana", "--nicho", "financas")
    r = cli(base_canais, "nicho", "grana", "--json")
    d = json.loads(r.stdout)
    assert d["nicho"] == "financas" and any("CVM" in c for c in d["cuidados"])
    assert d["faixas_gancho"]["ok"] < d["faixas_gancho"]["forte"]
    texto = cli(base_canais, "nicho", "grana").stdout
    assert "CUIDADOS DESTE NICHO" in texto and "FAIXAS DO GANCHO" in texto


def test_tipo_nicho_antigo_vira_tematico(base_canais):
    cli(base_canais, "criar", "time", "--tipo", "nicho", "--nicho", "futebol")
    assert meta(base_canais, "time")["tipo"] == "tematico"
    (base_canais / "canais" / "time" / "canal.json").write_text(
        json.dumps({"nome": "time", "tipo": "nicho"}), encoding="utf-8")     # canal criado na versão 1.1
    assert canais.ler_meta("time")["tipo"] == "tematico"


def test_listar_mostra_o_nicho(base_canais):
    cli(base_canais, "criar", "bia", "--nicho", "culinaria")
    assert "culinaria" in cli(base_canais, "listar").stdout


def test_faixas_do_canal_usam_a_calibragem_do_nicho(base_canais):
    cli(base_canais, "criar", "bia", "--nicho", "culinaria")
    geral = canais.faixas_gancho(canal="bia")
    assert "geral" in geral["origem"]
    (base_canais / "calibragem").mkdir()
    (base_canais / "calibragem" / "culinaria.json").write_text(
        json.dumps({"forte": 50, "ok": 35, "videos": 80, "medido_em": "2026-12-05"}), encoding="utf-8")
    f = canais.faixas_gancho(canal="bia")
    assert (f["forte"], f["ok"]) == (50, 35) and "culinaria" in f["origem"]
    assert gancho.band(40, f) == "OK" and gancho.band(40) == "FORTE"


def test_gancho_com_canal_usa_as_faixas_dele(base_canais):
    cli(base_canais, "criar", "bia", "--nicho", "culinaria")
    (base_canais / "calibragem").mkdir()
    (base_canais / "calibragem" / "culinaria.json").write_text(
        json.dumps({"forte": 99, "ok": 98, "videos": 80}), encoding="utf-8")
    r = rodar("yt-roteiro/gancho.py", "--canal", "bia", "--json",
              "--gancho", "Você está salgando a carne na hora errada, e é o motivo de ela sair dura.",
              env={"YT_BR_DIR": str(base_canais)})
    assert json.loads(r.stdout)["faixa"] == "FRACO"


# ---------- exemplos das fórmulas em nichos variados ----------

@pytest.mark.parametrize("f", FORMULAS, ids=[f["id"] for f in FORMULAS])
def test_cada_formula_tem_tres_exemplos_em_nichos_diferentes(f):
    ex = f["exemplos"]
    assert len(ex) >= 3 and len({e["nicho"] for e in ex}) == len(ex)


@pytest.mark.parametrize("f", FORMULAS, ids=[f["id"] for f in FORMULAS])
def test_todo_exemplo_e_reconhecido_pela_propria_formula(f):
    for e in f["exemplos"]:
        fid, _, hits = gancho.classify(e["texto"])
        assert fid == f["id"] and hits >= 2, (e["texto"], fid, hits)


def test_exemplo_principal_nao_fala_de_youtube():
    """O exemplo que a skill mostra primeiro não pode puxar todo canal para o assunto 'crescer no YouTube'."""
    for f in FORMULAS:
        assert f["example"] == f["exemplos"][0]["texto"]
        assert f["exemplos"][0]["nicho"] != "criadores", f["id"]
    assert len({f["exemplos"][0]["nicho"] for f in FORMULAS}) >= 8
