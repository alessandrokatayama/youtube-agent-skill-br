"""Coerência do pacote: as 13 skills, os arquivos que elas citam e os manifestos."""

import json
import re

import pytest

from conftest import RAIZ, SKILLS

PASTAS = sorted(p for p in SKILLS.iterdir() if p.is_dir())
NOMES = [p.name for p in PASTAS]


def frontmatter(pasta):
    texto = (pasta / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    assert m, f"{pasta.name}: SKILL.md sem frontmatter"
    return m.group(1), texto[m.end():]


def test_sao_treze_skills():
    assert len(PASTAS) == 13


@pytest.mark.parametrize("pasta", PASTAS, ids=NOMES)
def test_frontmatter_nome_e_descricao(pasta):
    fm, _ = frontmatter(pasta)
    assert re.search(rf"^name: {re.escape(pasta.name)}$", fm, re.M)
    desc = " ".join(fm.split("description:", 1)[1].split())
    assert 80 < len(desc) < 1024
    assert "<" not in desc and ">" not in desc.replace(">-", "")


@pytest.mark.parametrize("pasta", PASTAS, ids=NOMES)
def test_toda_skill_segue_a_regra_de_canais(pasta):
    _, corpo = frontmatter(pasta)
    if pasta.name != "yt-canais":
        assert "## Qual canal" in corpo
        assert "## A trava" in corpo and "publica assim, ou muda?" in corpo


def test_qual_canal_extraido():
    """A regra de qual canal existe numa cópia só (qual-canal.md); as skills apontam para ela."""
    canonico = SKILLS / "yt-canais" / "qual-canal.md"
    assert canonico.exists()
    texto = " ".join(canonico.read_text(encoding="utf-8").split())
    assert "## Qual canal" in texto and "Nada de um canal entra no trabalho de outro." in texto
    for pasta in PASTAS:
        if pasta.name == "yt-canais":
            continue
        _, corpo = frontmatter(pasta)
        assert "../yt-canais/qual-canal.md" in corpo, pasta.name
        assert "Nada de um canal entra no trabalho de outro." not in " ".join(corpo.split()), pasta.name


@pytest.mark.parametrize("pasta", PASTAS, ids=NOMES)
def test_scripts_e_dados_citados_existem(pasta):
    _, corpo = frontmatter(pasta)
    for arq in set(re.findall(r"\b([a-z_]+\.(?:py|json))\b", corpo)):
        if arq in ("canal.json", "coletados.json", "calibragem.json", "publico.json", "plano.json",
                   "comentarios.json"):  # arquivo que a skill manda criar ou exemplo de entrada
            continue
        assert list(SKILLS.glob(f"*/{arq}")), f"{pasta.name} cita {arq}, que não existe"


@pytest.mark.parametrize("pasta", PASTAS, ids=NOMES)
def test_caminhos_relativos_citados_existem(pasta):
    _, corpo = frontmatter(pasta)
    for rel in set(re.findall(r"\.\./(yt-[a-z]+/[a-z_]+\.(?:py|json))", corpo)):
        assert (SKILLS / rel).exists(), f"{pasta.name} cita ../{rel}"


@pytest.mark.parametrize("pasta", PASTAS, ids=NOMES)
def test_comandos_citados_existem(pasta):
    _, corpo = frontmatter(pasta)
    for cmd in set(re.findall(r"`/(yt-[a-z]+)`", corpo)):
        assert cmd in NOMES, f"{pasta.name} cita /{cmd}, que não existe"


def test_nenhum_resto_do_pacote_original():
    proibidos = re.compile(r"hookscore|title\.py|deadair\.py|chapters\.py|retention\.py|hooks\.json|"
                           r"/yt-(?:script|package|edit|comment|chapters|retention|audit)\b|"
                           r"ship it|\.claude/youtube/voice\.md(?!\s*\()|templates/voice")
    for arq in list(SKILLS.rglob("*.md")) + list(SKILLS.rglob("*.py")) + [RAIZ / "README.md"]:
        texto = arq.read_text(encoding="utf-8")
        if arq.name == "README.md":
            texto = re.sub(r"\(https://github\.com/[Jj]akeschincariol[^)]*\)", "", texto)
            texto = texto.split("## O que mudou em relação ao original", 1)[0]
        texto = texto.replace("~/.claude/youtube/voice.md", "").replace("voice.md do pacote original", "")
        m = proibidos.search(texto)
        assert not m, f"{arq}: {m.group(0) if m else ''}"


def test_nenhuma_conta_pessoal_do_autor():
    """O pacote é genérico: nenhum canal ou perfil real do mantenedor nos exemplos."""
    for arq in list(SKILLS.rglob("*")) + [RAIZ / "README.md"]:
        if arq.is_file() and arq.suffix in (".md", ".py", ".json"):
            texto = arq.read_text(encoding="utf-8").lower()
            for nome in ("geninho", "maisemporio", "mais empório", "alviverde"):
                assert nome not in texto, f"{arq} cita {nome}"


@pytest.mark.parametrize("arq", [".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"])
def test_manifestos(arq):
    dados = json.loads((RAIZ / arq).read_text(encoding="utf-8"))
    nome = dados.get("name") if arq.endswith("plugin.json") else dados["plugins"][0]["name"]
    assert nome == "youtube-agent-br"


def test_licenca_mantem_os_dois_creditos():
    texto = (RAIZ / "LICENSE").read_text(encoding="utf-8")
    assert "Jake Schincariol" in texto and "Alessandro Katayama" in texto


def test_readme_lista_todas_as_skills():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    for nome in NOMES:
        assert f"`/{nome}`" in readme, nome


def test_versao_do_plugin_e_a_do_changelog():
    versao = json.loads((RAIZ / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    primeira = re.search(r"^## (\d+\.\d+\.\d+)", (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert primeira and primeira.group(1) == versao


def test_modelos_de_issue_em_portugues():
    modelos = list((RAIZ / ".github" / "ISSUE_TEMPLATE").glob("*.yml"))
    assert len(modelos) >= 3
    for m in modelos:
        if m.name != "config.yml":
            texto = m.read_text(encoding="utf-8")
            assert re.search(r"(?i)\b(?:você|não|seu|sua|qual|que)\b", texto), m.name
            assert not re.search(r"(?i)\b(?:what|describe|expected|steps to reproduce)\b", texto), m.name
