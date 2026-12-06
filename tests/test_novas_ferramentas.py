"""batidas.py (cronômetro do roteiro), trechos.py (Shorts), calibrar.py (calibragem) e regras centralizadas."""

import csv
import json
import re
from datetime import date

import pytest

from conftest import SKILLS, carregar, ler_json, rodar

batidas = carregar("yt-roteiro/batidas.py")
trechos = carregar("yt-shorts/trechos.py")
calibrar = carregar("yt-roteiro/calibrar.py")
gancho = carregar("yt-roteiro/gancho.py")


# ---------- batidas.py ----------

ROTEIRO_RUIM = """Fala galera, sejam bem-vindos ao canal! Antes de começar, se inscreve e ativa o sininho.
[NA TELA: vinheta]

Seus primeiros 30 segundos são o motivo de ninguém terminar os seus vídeos.

Esse vídeo tem o oferecimento da Marca X. Usa o cupom do link na descrição e ganha desconto.
[PUBLI]

Se isso te ajudou, se inscreve, deixa seu like e comenta qual foi o seu penhasco.
"""

ROTEIRO_BOM = """Seus primeiros 30 segundos são o motivo de ninguém terminar os seus vídeos. Não é o assunto.
[NA TELA: gráfico de retenção caindo em 0:30]

Este vídeo tem patrocínio da Marca X. Hoje eu abro a retenção de três vídeos meus e mostro onde cada um vazou.
[NA TELA: Studio, aba Engajamento]

Primeiro vídeo. A queda foi no segundo vinte e oito, quando eu falei o meu nome.
[NA TELA: gráfico com a queda marcada]

A Marca X faz o microfone que eu uso nesses vídeos, e o link com o cupom está na descrição.
[PUBLI]
[NA TELA: microfone na mesa]

O próximo vídeo mostra o roteiro que eu uso hoje. Assiste esse aqui.
[NA TELA: tela final]
"""


def itens(r, nivel=None):
    return [(c["nivel"], c["item"]) for c in r["checagens"] if nivel is None or c["nivel"] == nivel]


def test_separa_batidas_tela_e_publi():
    bs = batidas.parse(ROTEIRO_BOM)
    assert len(bs) == 5
    assert bs[0]["telas"] == ["gráfico de retenção caindo em 0:30"] and "[NA TELA" not in bs[0]["fala"]
    assert "PUBLI" in bs[3]["marcas"]


def test_tempo_pela_velocidade():
    r = batidas.analyse(batidas.parse("uma " * 150 + "\n[NA TELA: x]"), ppm=150)
    assert r["total"] == pytest.approx(60, abs=0.5)


def test_roteiro_ruim_cai_nas_checagens():
    r = batidas.analyse(batidas.parse(ROTEIRO_RUIM))
    erros = {i for _, i in itens(r, "ERRO")}
    atencao = {i for _, i in itens(r, "ATENÇÃO")}
    assert "VIRADA" in erros
    assert {"TELA", "FECHO"} <= atencao


def test_roteiro_bom_passa_sem_erro():
    r = batidas.analyse(batidas.parse(ROTEIRO_BOM))
    assert not itens(r, "ERRO"), r["checagens"]
    assert ("OK", "PUBLI") in itens(r)


def test_publi_sem_identificacao_no_comeco_e_erro():
    texto = ROTEIRO_BOM.replace("Este vídeo tem patrocínio da Marca X. ", "")
    longo = texto.replace("Primeiro vídeo.", "Primeiro vídeo. " + "palavra " * 60)
    r = batidas.analyse(batidas.parse(longo))
    assert ("ERRO", "PUBLI") in itens(r)


def test_tela_parada_demais():
    r = batidas.analyse(batidas.parse("palavra " * 200 + "\n[NA TELA: rosto]"), max_tela=40)
    assert any(c["item"] == "TELA" and "parada" in c["msg"] for c in r["checagens"])


def test_cli_batidas_usa_ppm_do_canal(arquivo, base_canais):
    rodar("yt-canais/canais.py", "criar", "lia", "--ppm", "300", env={"YT_BR_DIR": str(base_canais)})
    r = rodar("yt-roteiro/batidas.py", arquivo("palavra " * 300 + "\n[NA TELA: x]"), "--canal", "lia", "--json",
              env={"YT_BR_DIR": str(base_canais)})
    d = json.loads(r.stdout)
    assert d["ppm"] == 300 and d["total"] == pytest.approx(60, abs=0.5)


# ---------- trechos.py ----------

FRASES = ["Isso foi o que eu aprendi depois de cem vídeos.", "E aí a gente vai pro segundo ponto.",
          "Seus primeiros 30 segundos são o motivo de ninguém terminar os seus vídeos.", "Eu achava que era a edição.",
          "Mas quando abri a retenção, a queda estava no segundo vinte e oito.", "Exatamente onde eu falava o meu nome.",
          "Apaguei a vinheta e a retenção dos 30 segundos subiu de 52% para 71%.",
          "Como eu falei antes, a thumbnail importa.", "Agora vamos falar de descrição.",
          "A descrição tem duas linhas que importam.", "O resto quase ninguém lê, então o link tem que estar ali.",
          "Por que o seu tutorial não aparece na busca?", "Porque o título não tem a palavra que a pessoa digita.",
          "Troquei uma palavra e o vídeo dobrou as visualizações em um mês."]


def cues_de(frases, ritmo=2.5, pausa=0.3):
    t, out = 0.0, []
    for f in frases:
        d = len(f.split()) / ritmo
        out.append((t, t + d, f))
        t += d + pausa
    return out


def test_frases_pontuadas_e_sem_pontuacao():
    assert len(trechos.sentences(cues_de(FRASES))) == len(FRASES)
    sem = [(a, b, re.sub(r"[.!?,]", "", t).lower()) for a, b, t in cues_de(FRASES, pausa=0.9)]
    assert len(trechos.sentences(sem)) == len(FRASES)


def test_melhor_trecho_abre_completo_e_fecha_antes_da_troca_de_assunto():
    res = trechos.find(trechos.sentences(cues_de(FRASES)), 20, 55, 3)
    top = res[0]
    assert top["primeira"].startswith("Seus primeiros 30 segundos")
    assert "Como eu falei" not in top["ultima"] and 20 <= top["duracao"] <= 55
    assert "tem virada" in top["motivos"]


def test_nunca_comeca_com_frase_dependente():
    for c in trechos.find(trechos.sentences(cues_de(FRASES * 2)), 20, 55, 10):
        assert not trechos.DEPENDENT.match(c["primeira"]), c["primeira"]


def test_trechos_nao_se_sobrepoem():
    res = trechos.find(trechos.sentences(cues_de(FRASES * 3)), 15, 55, 10)
    for a in res:
        for b in res:
            if a is not b:
                assert a["fim"] <= b["inicio"] or a["inicio"] >= b["fim"]


def test_cli_trechos(arquivo):
    def ts(x):
        return f"00:{int(x // 60):02d}:{x % 60:06.3f}".replace(".", ",")
    srt = "\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues_de(FRASES), 1))
    r = rodar("yt-shorts/trechos.py", arquivo(srt, "v.srt"), "--json")
    assert r.returncode == 0 and json.loads(r.stdout)


# ---------- calibrar.py ----------

def test_abertura_tira_repeticao_da_legenda_automatica():
    cues = [(0, 3, "seus primeiros 30"), (3, 6, "seus primeiros 30 segundos são o motivo"), (20, 22, "fora")]
    assert calibrar.abertura(cues) == "seus primeiros 30 segundos são o motivo"


def test_auc():
    assert calibrar.auc([3, 4], [1, 2]) == 1
    assert calibrar.auc([1, 2], [3, 4]) == 0
    assert calibrar.auc([1], [1]) == 0.5


def test_ruins_de_proposito_tiram_nota_baixa():
    assert max(gancho.score(t)["nota"] for t in calibrar.RUINS) < 40


def acervo(tmp_path, canais=1):
    bons = ["Seus primeiros 30 segundos são o motivo de ninguém terminar os seus vídeos.",
            "Por que seus vídeos morrem nos 30 segundos se o assunto é bom?",
            "Você está perdendo 40% do público antes do primeiro minuto."]
    maus = ["Fala galera, beleza? Hoje tem vídeo novo no canal.", "Oi pessoal, sejam bem-vindos, vamos começar.",
            "Neste vídeo vamos falar de um assunto importante."]
    rows = []
    for c in range(canais):
        pasta = tmp_path / f"c{c}"
        pasta.mkdir()
        for g, lista in (("bom", bons), ("ruim", maus)):
            for i, t in enumerate(lista):
                vid = f"{c}{g}{i}"
                (pasta / f"{vid}.pt.vtt").write_text(f"WEBVTT\n\n00:00:00.000 --> 00:00:05.000\n{t}\n", encoding="utf-8")
                rows.append({"canal": f"Canal {c}", "id": vid, "views": 1, "grupo": g, "pasta": f"c{c}"})
    with open(tmp_path / "rotulos.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["canal", "id", "views", "grupo", "pasta"], delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    return tmp_path


def test_medir_acervo(tmp_path):
    m = rodar("yt-roteiro/calibrar.py", "medir", "--pasta", acervo(tmp_path, 2), "--json")
    d = json.loads(m.stdout)
    assert d["videos"] == 12 and d["canais"] == 2
    assert d["auc_bom_contra_ruim"] == 1 and d["faixas_sugeridas"]["forte"] > d["faixas_sugeridas"]["ok"]


def test_gravar_exige_60_videos(tmp_path):
    r = rodar("yt-roteiro/calibrar.py", "medir", "--pasta", acervo(tmp_path, 2), "--gravar", "--nicho", "culinaria")
    assert r.returncode == 1 and "60" in r.stderr


def test_gravar_exige_o_nicho(tmp_path):
    r = rodar("yt-roteiro/calibrar.py", "medir", "--pasta", acervo(tmp_path, 10), "--gravar")
    assert r.returncode == 2 and "--nicho" in r.stderr


def test_gravar_por_nicho_fica_na_pasta_do_usuario_e_o_gancho_usa(tmp_path, base_canais):
    antes = (SKILLS / "yt-canais" / "regras.json").read_text(encoding="utf-8")
    r = rodar("yt-roteiro/calibrar.py", "medir", "--pasta", acervo(tmp_path, 10), "--gravar", "--nicho", "culinaria")
    assert r.returncode == 0, r.stderr
    gravado = json.loads((base_canais / "calibragem" / "culinaria.json").read_text(encoding="utf-8"))
    assert gravado["videos"] == 60 and gravado["nicho"] == "culinaria"
    assert (SKILLS / "yt-canais" / "regras.json").read_text(encoding="utf-8") == antes   # o pacote não muda
    g = rodar("yt-roteiro/gancho.py", "--nicho", "culinaria", "--gancho", "Fala galera, beleza?")
    assert "calibragem do nicho culinaria" in g.stdout
    g = rodar("yt-roteiro/gancho.py", "--nicho", "games", "--gancho", "Fala galera, beleza?")
    assert "medição geral do pacote" in g.stdout and "games ainda não foi calibrado" in g.stdout


def test_medir_tsv_feito_a_mao(arquivo):
    tsv = "canal\tgrupo\tgancho\n" + "\n".join(
        f"A\t{g}\t{t}" for g, t in [("bom", "Você está perdendo 40% do público antes do primeiro minuto."),
                                    ("ruim", "Fala galera, beleza?")] * 4)
    r = rodar("yt-roteiro/calibrar.py", "medir", "--tsv", arquivo(tsv, "g.tsv"))
    assert r.returncode == 0 and "AUC" in r.stdout


def test_ytdlp_fora_do_path_usa_o_modulo(monkeypatch):
    """No Windows o yt-dlp.exe fica fora do PATH depois do pip install: usa python -m yt_dlp."""
    import sys
    import types
    monkeypatch.setattr(calibrar.shutil, "which", lambda _: None)
    monkeypatch.setitem(sys.modules, "yt_dlp", types.ModuleType("yt_dlp"))
    assert calibrar.ytdlp() == [sys.executable, "-m", "yt_dlp"]


def test_sem_ytdlp_explica_como_instalar(monkeypatch, capsys):
    import sys
    monkeypatch.setattr(calibrar.shutil, "which", lambda _: None)
    monkeypatch.setitem(sys.modules, "yt_dlp", None)          # import falha
    with pytest.raises(SystemExit):
        calibrar.ytdlp()
    assert "pip install -U yt-dlp" in capsys.readouterr().err


# ---------- regras centralizadas ----------

REGRAS = ler_json("yt-canais/regras.json")


def test_regras_revisadas_ha_menos_de_seis_meses():
    """Falha de propósito quando a revisão envelhece: confira as regras e atualize revisado_em."""
    revisado = date.fromisoformat(REGRAS["revisado_em"])
    dias = (date.today() - revisado).days
    assert dias <= REGRAS["revisar_a_cada_dias"], (
        f"regras.json foi revisado há {dias} dias. Confira YouTube e CONAR, corrija regras.md e regras.json "
        "e atualize revisado_em nos dois.")


def test_regras_md_e_json_com_a_mesma_data():
    md = (SKILLS / "yt-canais" / "regras.md").read_text(encoding="utf-8")
    assert f"revisado_em: {REGRAS['revisado_em']}" in md


def test_numeros_do_md_batem_com_o_json():
    md = (SKILLS / "yt-canais" / "regras.md").read_text(encoding="utf-8").replace(".", "")
    for n in (REGRAS["titulo"]["corte_computador"], REGRAS["titulo"]["corte_celular"], REGRAS["titulo"]["limite"],
              REGRAS["descricao"]["limite"], REGRAS["descricao"]["hashtags_ignora_acima_de"],
              REGRAS["descricao"]["tags_limite_caracteres"], REGRAS["capitulos"]["segundos_minimos"]):
        assert str(n) in md, n


def test_scripts_usam_o_regras_json():
    titulo = carregar("yt-titulo/titulo.py")
    descricao = carregar("yt-seo/descricao.py")
    capitulos = carregar("yt-capitulos/capitulos.py")
    assert titulo.DESKTOP == REGRAS["titulo"]["corte_computador"]
    assert descricao.MAX_DESC == REGRAS["descricao"]["limite"]
    assert capitulos.MIN == REGRAS["capitulos"]["segundos_minimos"]


VOLATEIS = re.compile(r"1\.000 inscritos|4\.000 horas|10 milhões|1º de junho de 2026|31 de março de 2025|"
                      r"500 caracteres|mais de 60|até 3 minutos|horário de verão")


@pytest.mark.parametrize("pasta", sorted(p for p in SKILLS.iterdir() if p.is_dir()), ids=lambda p: p.name)
def test_skills_nao_repetem_numero_que_envelhece(pasta):
    texto = (pasta / "SKILL.md").read_text(encoding="utf-8")
    m = VOLATEIS.search(texto)
    assert not m, f"{pasta.name}/SKILL.md repete '{m.group(0)}': cite ../yt-canais/regras.md"


def test_skill_que_fala_de_conar_cita_regras():
    for p in SKILLS.glob("*/SKILL.md"):
        texto = p.read_text(encoding="utf-8")
        if "CONAR" in texto and p.parent.name != "yt-canais":
            assert "regras.md" in texto, p.parent.name


# ---------- calibragem com dados reais (o que a primeira rodada ensinou) ----------

def test_limpa_marcacao_da_legenda_automatica():
    assert calibrar.limpar("[música] Em 2012, &gt;&gt; três [risos] gigantes") == "Em 2012, três gigantes"


def test_nota_vai_na_primeira_afirmacao_e_nao_nos_15_segundos():
    bloco = ("Só esse vídeo trouxe 1.000 inscritos e 9,5 mil horas. Que que isso significa? "
             "Bateu os requisitos da monetização e eu vou te mostrar como, passo a passo, com calma.")
    g = calibrar.primeira_afirmacao(bloco)
    assert g == "Só esse vídeo trouxe 1.000 inscritos e 9,5 mil horas."


def test_desfaz_texto_estragado_pelo_powershell():
    estragado = "Voc├¬ est├í perdendo"
    assert calibrar.sem_mojibake(estragado) == "Você está perdendo"


def test_mesma_abertura_em_grupos_opostos_sai_da_conta():
    itens = [{"canal": "C", "grupo": "bom", "gancho": "Em 18 de outubro de 2026, quatro militares sumiram."},
             {"canal": "C", "grupo": "ruim", "gancho": "Em 18 de outubro de 2026, quatro [música] militares sumiram."},
             {"canal": "C", "grupo": "ruim", "gancho": "Outra coisa completamente diferente aqui hoje."}]
    sobra, n = calibrar.deduplicar(itens)
    assert n == 2 and len(sobra) == 1


def test_saida_grava_utf8(tmp_path):
    destino = tmp_path / "c.json"
    rodar("yt-roteiro/calibrar.py", "medir", "--pasta", acervo(tmp_path, 2), "--saida", destino)
    d = json.loads(destino.read_text(encoding="utf-8"))
    assert all("nota" in i for i in d["itens"]) and "DIREÇÃO" in d["auc_por_criterio_dentro_do_canal"]


def test_le_json_gravado_pelo_powershell_em_utf16(tmp_path):
    origem = tmp_path / "orig.json"
    rodar("yt-roteiro/calibrar.py", "medir", "--pasta", acervo(tmp_path, 2), "--saida", origem)
    ps = tmp_path / "ps.json"
    ps.write_bytes(b"\xff\xfe" + origem.read_text(encoding="utf-8").encode("utf-16-le"))
    r = rodar("yt-roteiro/calibrar.py", "medir", "--de-json", ps)
    assert r.returncode == 0 and "CALIBRAGEM" in r.stdout


def test_regras_tem_fontes_e_as_politicas_atuais():
    md = (SKILLS / "yt-canais" / "regras.md").read_text(encoding="utf-8")
    for secao in ("## Conteúdo que não monetiza", "## Conteúdo de marca", "## Conteúdo feito com IA",
                  "## Monetização", "## Título, thumbnail e spam", "## Fontes"):
        assert secao in md, secao
    fontes = md.split("## Fontes", 1)[1]
    assert len(re.findall(r"https://", fontes)) >= 8
    assert "1º de fevereiro de 2027" in md


def test_persona_nao_e_especialista_em_tema_sensivel():
    texto = (SKILLS / "yt-canais" / "SKILL.md").read_text(encoding="utf-8")
    assert "não é especialista em tema sensível" in texto


# ---------- responder.py e plano.py (1.7.0) ----------

responder = carregar("yt-resposta/responder.py")
plano = carregar("yt-plano/plano.py")

COMENTARIOS = [
    {"texto": "Como você calcula a retenção dos 30 segundos?", "curtidas": 12, "video": "V1",
     "autor": "ana", "do_canal": False, "resposta": False},
    {"texto": "Como você calcula a retenção dos 30 segundos no Short?", "curtidas": 3, "video": "V1",
     "autor": "bia", "do_canal": False, "resposta": False},
    {"texto": "Faz um vídeo sobre a retenção do primeiro minuto", "curtidas": 5, "video": "V1",
     "autor": "cai", "do_canal": False, "resposta": False},
    {"texto": "Na verdade foi em 1755, não em 1756.", "curtidas": 9, "video": "V1",
     "autor": "dan", "do_canal": False, "resposta": False},
    {"texto": "Adorei esse vídeo, parabéns!", "curtidas": 20, "video": "V1",
     "autor": "eli", "do_canal": False, "resposta": False},
    {"texto": "Me segue lá no meu canal que eu sigo de volta", "curtidas": 0, "video": "V1",
     "autor": "felipe", "do_canal": False, "resposta": False},
    {"texto": "Me chama no zap pra ganhar dinheiro", "curtidas": 0, "video": "V1",
     "autor": "golpista", "do_canal": False, "resposta": False},
    {"texto": "Achei o vídeo legal.", "curtidas": 1, "video": "V1",
     "autor": "gus", "do_canal": False, "resposta": False},
    {"texto": "Obrigado pela resposta!", "curtidas": 4, "video": "V1",
     "autor": "lia", "do_canal": True, "resposta": False},
]


def test_responder_separa_nas_cinco_pilhas():
    r = responder.separar("lia", COMENTARIOS)
    cont = {p: len(r["pilhas"][p]) for p in responder.PILHAS + ("outros",)}
    assert cont == {"perguntas": 3, "correcoes": 1, "elogios": 1, "isca_ataque": 1,
                    "golpes": 1, "outros": 1}
    assert r["do_canal"] == 1


def test_responder_fixa_a_pergunta_que_mais_se_repete():
    r = responder.separar("lia", COMENTARIOS)
    fx = responder.fixar(r)
    assert fx and "retenção dos 30 segundos" in fx["texto"] and fx["vezes"] == 2


def test_responder_cli_json(arquivo):
    texto = "\n".join(c["texto"] for c in COMENTARIOS)
    r = rodar("yt-resposta/responder.py", arquivo(texto), "--canal", "lia", "--json")
    assert r.returncode == 0
    d = json.loads(r.stdout)
    assert d["contagem"]["perguntas"] == 3 and d["fixar"]["vezes"] == 2


PLANO_OK = {"canal": "lia", "horas_disponiveis": 10, "videos": [
    {"titulo": "A", "formato": "análise", "tipo": "ancora", "horas": 6, "dia": "quinta"},
    {"titulo": "B", "formato": "teste", "tipo": "barato", "horas": 2, "dia": "sábado"},
    {"titulo": "S1", "formato": "short", "tipo": "short", "origem": "ancora", "horas": 0.5, "dia": "sexta"},
    {"titulo": "S2", "formato": "short", "tipo": "short", "origem": "ancora", "horas": 0.5, "dia": "sábado"},
    {"titulo": "S3", "formato": "short", "tipo": "short", "origem": "ancora", "horas": 0.5, "dia": "domingo"}]}


def test_plano_exemplo_do_pacote_vale():
    exemplo = json.loads((SKILLS / "yt-plano" / "exemplo_plano.json").read_text(encoding="utf-8"))
    r = plano.validar(exemplo)
    assert r["erros"] == [] and r["avisos"] == [] and r["total_horas"] == 9.5


def test_plano_sem_horas_e_erro():
    p = json.loads(json.dumps(PLANO_OK))
    p["horas_disponiveis"] = 5
    r = plano.validar(p)
    assert any("custa" in e for e in r["erros"])


def test_plano_ancora_e_barato_no_mesmo_formato_e_erro():
    p = json.loads(json.dumps(PLANO_OK))
    p["videos"][1]["formato"] = "análise"
    r = plano.validar(p)
    assert any("mesmo formato" in e for e in r["erros"])


def test_plano_sem_ancora_e_erro():
    p = json.loads(json.dumps(PLANO_OK))
    p["videos"][0]["tipo"] = "barato"
    r = plano.validar(p)
    assert any("âncora" in e for e in r["erros"])


def test_plano_com_poucos_shorts_e_aviso_e_nao_erro():
    p = json.loads(json.dumps(PLANO_OK))
    p["videos"] = p["videos"][:3]
    r = plano.validar(p)
    assert r["erros"] == [] and any("Short" in a for a in r["avisos"])


def test_plano_cli_sai_1_com_erro_e_0_com_aviso(arquivo):
    ruim = json.loads(json.dumps(PLANO_OK))
    ruim["horas_disponiveis"] = 5
    r = rodar("yt-plano/plano.py", arquivo(json.dumps(ruim), "plano.json"))
    assert r.returncode == 1 and "ERRO" in r.stdout
    curto = json.loads(json.dumps(PLANO_OK))
    curto["videos"] = curto["videos"][:3]
    r = rodar("yt-plano/plano.py", arquivo(json.dumps(curto), "plano2.json"))
    assert r.returncode == 0 and "AVISO" in r.stdout
