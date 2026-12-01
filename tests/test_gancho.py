"""Nota do gancho (yt-roteiro/gancho.py) e as 21 fórmulas (ganchos.json)."""

import json
import re
import statistics

import pytest

from conftest import carregar, ler_json, rodar

gancho = carregar("yt-roteiro/gancho.py")
FORMULAS = ler_json("yt-roteiro/ganchos.json")["hooks"]


# ---------- ganchos.json ----------

def test_sao_21_formulas_com_id_unico():
    assert len(FORMULAS) == 21
    assert len({f["id"] for f in FORMULAS}) == 21


@pytest.mark.parametrize("f", FORMULAS, ids=[f["id"] for f in FORMULAS])
def test_formula_completa_e_regex_compila(f):
    for campo in ("id", "name", "shape", "example", "fails_when", "match"):
        assert f.get(campo), campo
    for p in f["match"]:
        re.compile(p, re.IGNORECASE)


@pytest.mark.parametrize("f", FORMULAS, ids=[f["id"] for f in FORMULAS])
def test_cada_exemplo_e_reconhecido_pela_propria_formula(f):
    fid, _, hits = gancho.classify(f["example"])
    assert fid == f["id"], f"{f['example']!r} virou {fid}"
    assert hits >= 2


def test_exemplos_estao_em_portugues():
    for f in FORMULAS:
        assert not re.search(r"\b(?:the|you|your|this|channel|video)\b", f["example"], re.I), f["example"]


# ---------- os cinco critérios ----------

@pytest.mark.parametrize("texto", [
    "Fala galera, beleza? Hoje eu vou falar sobre produtividade.",
    "Sejam muito bem-vindos ao canal, hoje tem vídeo novo.",
    "Se inscreve no canal e ativa o sininho antes de começar.",
    "Neste vídeo vamos falar sobre um assunto muito incrível e poderoso.",
    "Meu nome é João e esse é o meu canal de tecnologia.",
])
def test_abertura_fraca_tira_nota_baixa_e_alerta(texto):
    r = gancho.score(texto)
    assert r["nota"] < 30 and r["faixa"] == "FRACO", r
    assert r["alertas"]


def test_exemplos_ganham_dos_ganchos_ruins():
    bons = [gancho.score(f["example"])["nota"] for f in FORMULAS]
    ruins = [gancho.score(t)["nota"] for t in (
        "Fala galera, beleza? Hoje eu vou falar sobre produtividade, então se inscreve no canal.",
        "Neste vídeo vamos falar sobre um assunto muito incrível e poderoso.",
        "Produtividade é importante porque ajuda a fazer mais coisas.")]
    assert statistics.median(bons) > max(ruins) + 10


def test_numero_por_extenso_conta_como_concreto():
    assert gancho.specificity("Perdi trinta dias de gravação") > gancho.specificity("Perdi muito tempo de gravação")


def test_dinheiro_em_reais_conta_como_concreto():
    assert gancho.specificity("Gastei R$ 18.000 num estúdio") >= 56


def test_adjetivo_vago_derruba_concreto():
    assert gancho.specificity("Um método incrível, absurdo e definitivo") < 20


def test_voce_nas_seis_primeiras_palavras():
    assert gancho.address("Você está perdendo inscritos sem saber") > gancho.address("Os canais perdem inscritos sem saber")
    assert gancho.address("Vc tá perdendo inscritos") >= 76


def test_por_que_abre_curiosidade_e_porque_fecha():
    aberta = gancho.curiosity("Por que seus vídeos morrem nos 30 segundos?")
    fechada = gancho.curiosity("Seus vídeos morrem nos 30 segundos porque a abertura é longa.")
    assert aberta > fechada + 20


@pytest.mark.parametrize("n,esperado", [(5, 56), (9, 100), (24, 100), (30, 58)])
def test_tamanho(n, esperado):
    assert gancho.brevity(" ".join(["palavra"] * n)) == esperado


def test_nota_pesa_o_criterio_mais_fraco():
    r = gancho.score("97% das pessoas que abrem um canal desistem antes do vídeo 30.")
    vals = list(r["criterios"].values())
    media = sum(vals) / len(vals)
    assert r["nota"] == round(0.6 * media + 0.4 * min(vals))


# ---------- linha de comando ----------

def test_cli_ranqueia_e_mostra_vencedor(arquivo):
    r = rodar("yt-roteiro/gancho.py", arquivo("Fala galera, beleza?\n" + FORMULAS[2]["example"] + "\n"))
    assert r.returncode == 0
    assert "vencedor:" in r.stdout and FORMULAS[2]["example"] in r.stdout.split("vencedor:")[1]


def test_cli_json_um_gancho():
    r = rodar("yt-roteiro/gancho.py", "--gancho", FORMULAS[0]["example"], "--json")
    d = json.loads(r.stdout)
    assert d["formula_id"] == "a-estatistica" and set(d["criterios"]) == set(gancho.PROPS)


def test_cli_arquivo_inexistente():
    r = rodar("yt-roteiro/gancho.py", "nao-existe.txt")
    assert r.returncode == 2 and "não encontrado" in r.stderr
