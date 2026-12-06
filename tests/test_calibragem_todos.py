"""calibragem-todos.json: a medição geral documentada e os próximos nichos a medir.

Nada aqui é número inventado: a medição geral é a primeira medição brasileira
(61 vídeos, 5 canais, 2026-12-01, a mesma do regras.json) e os três nichos
estão com status a_medir e AUC null — medir é rodar calibrar.py nicho <nicho>.
"""

import json

from conftest import SKILLS, carregar, ler_json, rodar


def test_medicao_geral_e_a_primeira_medicao():
    d = ler_json("yt-roteiro/calibragem-todos.json")
    g = d["medicao_geral"]
    assert g["videos"] == 61 and g["canais"] == 5
    assert g["auc_dentro_do_canal"] == 0.6 and g["auc_real_contra_ruim"] == 0.92
    assert g["faixas_sugeridas"] == {"ok": 30, "forte": 40}
    assert g["medido_em"] == "2026-12-01"
    assert "tecnologia" in g["nichos"]
    # a mesma medição que o regras.json declara: os dois arquivos não podem divergir
    regras = ler_json("yt-canais/regras.json")["gancho"]
    assert regras["videos"] == g["videos"] and regras["canais"] == g["canais"]
    assert regras["auc_dentro_do_canal"] == g["auc_dentro_do_canal"]
    assert regras["forte"] == g["faixas_sugeridas"]["forte"] and regras["ok"] == g["faixas_sugeridas"]["ok"]


def test_nichos_a_medir_nao_tem_numero_inventado():
    d = ler_json("yt-roteiro/calibragem-todos.json")
    assert {n["nicho"] for n in d["nichos"]} == {"culinaria", "financas", "educacao"}
    for n in d["nichos"]:
        assert n["status"] == "a_medir"
        assert n["videos"] is None and n["auc_dentro_do_canal"] is None
        assert n["auc_real_contra_ruim"] is None and n["faixas_sugeridas"] is None


def test_nicho_medido_tem_que_ter_faixas():
    """Guarda para o futuro: quando um nicho for medido, o embutir exige 60
    vídeos e AUC 0,75; um nicho com vídeo e sem faixa é arquivo incompleto."""
    d = ler_json("yt-roteiro/calibragem-todos.json")
    for n in d["nichos"]:
        if (n.get("videos") or 0) >= 60:
            assert n["faixas_sugeridas"], n["nicho"]


def test_readme_aponta_o_arquivo():
    readme = (SKILLS / ".." / "README.md").read_text(encoding="utf-8")
    assert "skills/yt-roteiro/calibragem-todos.json" in readme


# ---------- benchmark mensal ----------

checar = carregar("yt-roteiro/checar_benchmark.py")


def test_semente_nao_tem_veredito():
    ok, msg = checar.veredito({"videos": 12, "auc_dentro_do_canal": 1.0})
    assert ok and "SEMENTE" in msg


def test_auc_baixa_com_60_videos_falha():
    ok, msg = checar.veredito({"videos": 61, "auc_dentro_do_canal": 0.5})
    assert not ok and "0,55" in msg


def test_auc_boa_com_60_videos_passa():
    ok, _ = checar.veredito({"videos": 61, "auc_dentro_do_canal": 0.6})
    assert ok


def test_benchmark_roda_no_acervo_semente(tmp_path):
    r = rodar("yt-roteiro/calibrar.py", "medir", "--tsv", SKILLS / "yt-roteiro" / "acervo-semente.tsv",
              "--saida", tmp_path / "medir.json")
    assert r.returncode == 0, r.stderr
    d = json.loads((tmp_path / "medir.json").read_text(encoding="utf-8"))
    assert d["videos"] == 12
    r = rodar("yt-roteiro/checar_benchmark.py", tmp_path / "medir.json")
    assert r.returncode == 0 and "SEMENTE" in r.stdout
