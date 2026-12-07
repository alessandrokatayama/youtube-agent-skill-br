"""yt.py: o comando único, o auditar e a rotina semanal. Nada aqui acessa a internet."""

import os
import subprocess
import sys

import pytest
from conftest import RAIZ, rodar



def _yt():
    import importlib.util
    spec = importlib.util.spec_from_file_location("yt_cmd", RAIZ / "yt.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def cli(*args, env=None):
    e = dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {}))
    return subprocess.run([sys.executable, str(RAIZ / "yt.py"), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", env=e)


def test_ajuda_lista_todas_as_ferramentas():
    r = cli("ajuda")
    assert r.returncode == 0
    for f in ("verificar", "painel", "auditar", "pautas", "gancho", "rotina", "texto-thumb"):
        assert f"yt {f}" in r.stdout, f


def test_todas_as_ferramentas_existem():
    m = _yt()
    for nome, (script, _) in m.FERRAMENTAS.items():
        assert os.path.exists(script), nome


def test_comando_desconhecido():
    r = cli("xyz")
    assert r.returncode == 2 and "não conheço" in r.stdout


def test_repassa_argumentos_e_codigo_de_saida():
    r = cli("gancho", RAIZ / "exemplos" / "ganchos.txt")
    assert r.returncode == 0 and "vencedor" in r.stdout
    assert cli("roteiro", RAIZ / "exemplos" / "roteiro.txt").returncode == 1      # o roteiro de exemplo tem erro


def test_apelidos_com_acento():
    assert cli("título", "--titulo", "Teste de título").returncode in (0, 1)


def test_nichos():
    assert "culinaria" in cli("nichos").stdout


def test_auditar_poe_o_arroba_e_monta_os_tres_passos(tmp_path):
    r = cli("auditar", "meucanal", "--pasta", tmp_path, "--simular")
    assert r.returncode == 0
    assert "--coletar @meucanal" in r.stdout and r.stdout.count("[simulação]") == 3
    assert "meucanal" + os.sep + "thumbs" in r.stdout or "meucanal/thumbs" in r.stdout


def test_auditar_sem_canal():
    assert cli("auditar").returncode == 2


def test_rotina_sem_canal(base_canais):
    assert cli("rotina", "rodar", "--simular").returncode == 2


def test_rotina_rodar_simula_os_passos_na_ordem(base_canais):
    rodar("yt-canais/canais.py", "criar", "bia", "--nicho", "culinaria", "--arroba", "@bia")
    rodar("yt-canais/canais.py", "criar", "duda", "--nicho", "culinaria")
    rodar("yt-canais/canais.py", "criar", "gamer", "--nicho", "games", "--arroba", "@gamer")
    (base_canais / "canais" / "bia" / "historico.md").write_text("- 2026-12-01 | nota_gancho: 40\n", encoding="utf-8")
    r = cli("rotina", "rodar", "--simular")
    assert r.returncode == 0, r.stdout + r.stderr
    nomes = [l.strip("= ").strip() for l in r.stdout.splitlines() if l.strip().startswith("=====")]
    assert nomes[0] == "dados públicos dos canais" and nomes[-1] == "painel"
    assert "comentários de bia" in nomes and "conferência de bia" in nomes and "comentários de duda" not in nomes
    assert nomes.count("pautas de culinaria") == 1 and "pautas de games" in nomes


def test_schtasks_e_cron():
    m = _yt()
    cmd = m.schtasks_criar("qua", "09:30")
    assert cmd[:3] == ["schtasks", "/Create", "/F"] and "WED" in cmd and "09:30" in cmd and m.MARCA in cmd
    assert "rotina rodar" in cmd[-1]
    linha = m.linha_cron("dom", "07:05")
    assert linha.startswith("5 7 * * 0 ") and linha.endswith("# " + m.MARCA)


def test_instalar_com_dia_errado():
    m = _yt()
    assert m.rotina_instalar(["--dia", "feriado"]) == 2
    assert m.rotina_instalar(["--hora", "25:00"]) == 2


@pytest.mark.skipif(os.name == "nt", reason="cron é do Mac e do Linux")
def test_instalar_e_remover_no_cron_preserva_o_resto(monkeypatch):
    m = _yt()
    estado = {"cron": "0 3 * * * backup.sh\n"}
    monkeypatch.setattr(m, "ler_cron", lambda: estado["cron"])
    monkeypatch.setattr(m, "gravar_cron", lambda t: estado.update(cron=t) or 0)
    assert m.rotina_instalar(["--dia", "seg", "--hora", "08:00"]) == 0
    assert "backup.sh" in estado["cron"] and estado["cron"].count(m.MARCA) == 1
    assert m.rotina_instalar([]) == 0 and estado["cron"].count(m.MARCA) == 1      # reinstalar não duplica
    assert m.rotina_remover() == 0
    assert m.MARCA not in estado["cron"] and "backup.sh" in estado["cron"]


def test_lancadores_existem():
    bat = (RAIZ / "yt.bat").read_bytes()
    assert b"\r\n" in bat and b"yt.py" in bat
    assert (RAIZ / "instalar.bat").read_bytes().count(b"\r\n") > 5
    if os.name != "nt":
        assert os.access(RAIZ / "yt", os.X_OK) and os.access(RAIZ / "instalar.sh", os.X_OK)


def test_instalador_unico_faz_tudo():
    bat = (RAIZ / "instalar.bat").read_bytes()
    texto = bat.decode("ascii")                       # sem acento: o cmd do Windows não se perde
    assert bat.count(b"\r\n") > 100 and b"\n" not in bat.replace(b"\r\n", b"")
    linhas = texto.split("\r\n")
    lanca = next(l for l in linhas if l.startswith("powershell "))
    # tudo depois do PowerShell na MESMA linha: o instalador pode se atualizar enquanto roda
    assert lanca.endswith("& echo. & pause & exit /b") and "%" not in lanca
    assert linhas.index(lanca) < linhas.index(":POWERSHELL")
    for passo in ("winget install --id Python.Python", "archive/refs/heads/main.zip", "git clone",
                  "pip install", "'.claude\\skills'", "verificar.py", "WindowsApps"):
        assert passo in texto, passo


def test_zips_para_o_navegador(tmp_path):
    import importlib.util
    import zipfile
    spec = importlib.util.spec_from_file_location("empacotar", RAIZ / "empacotar.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    feitos = m.empacotar(str(tmp_path))
    assert len(feitos) == 13
    for f in feitos:
        nome = os.path.basename(f)[:-4]
        with zipfile.ZipFile(f) as z:
            nomes = z.namelist()
        assert f"{nome}/SKILL.md" in nomes
        assert all(n.startswith(nome + "/") and "\\" not in n and "__pycache__" not in n for n in nomes)
