#!/usr/bin/env python3
"""youtube_api.py - a API do YouTube (Data v3 e Analytics), opcional, só com a sua autorização.

O pacote inteiro funciona sem API: CSV do Studio e yt-dlp. Esta ferramenta é
o salto de assertividade para quem autoriza: em vez de exportar o Studio à
mão, ela lê o canal com OAuth — vídeos, estatísticas, comentários e, quando a
Analytics API está ativa, a retenção média de cada vídeo. Nada aqui é
obrigatório, e nada publica sem você.

Credenciais (suas, fora do pacote — nunca coloque segredo no repositório):
  - o arquivo de cliente: YT_BR_CLIENT_SECRETS ou ~/.claude/youtube-br/client_secrets.json
    (o JSON "Aplicativo para computador" do Google Cloud; veja docs/api-youtube.md)
  - o token: UM POR CANAL, em canais/<canal>/token.json (gravado pelo `auth --canal`).
    Cada canal do YouTube tem a própria autorização: na tela do Google você
    escolhe o canal (a conta de marca) que está autorizando. Sem --canal, vale o
    canal ativo. YT_BR_TOKEN, se existir, aponta um arquivo fixo e vale mais que
    tudo; ~/.claude/youtube-br/token.json (o token antigo, de antes do
    multicanal) só é usado quando há um canal só.
  - sem esses arquivos, cada comando explica como criar e sai com código 2.

Escopos (o mínimo para cada coisa):
  - leitura: youtube.readonly e yt-analytics.readonly
  - upload em rascunho: youtube.upload, e só com --confirmo (veja abaixo)

O que lê (tudo GET, nada escreve):
  videos        os vídeos do canal, com views, likes e duração
  video         um vídeo, com estatísticas
  comentarios   os comentários de um vídeo (para o responder.py)
  analytics     views, duração média e % média assistida de um vídeo

Upload em rascunho (opt-in, nunca publica):
  upload-rascunho video.mp4 --titulo "..." --feito-para-criancas nao --confirmo
  Sobe como PRIVADO (ou não listado, com --privacidade unlisted). PUBLICADO
  não existe aqui: o comando recusa --privacidade public. Depois de subir,
  revise no Studio e mude a privacidade quando quiser — e a última pergunta
  continua sendo "publica assim, ou muda?".

Uso
  python3 youtube_api.py auth --canal lia           # mostra a URL, você cola o código
  python3 youtube_api.py auth --canal lia --code 4/0A...   # troca o código pelo token do canal lia
  python3 youtube_api.py conectados                 # quais canais têm a API ligada
  (todo comando aceita --canal; sem ele, vale o canal ativo)
  python3 youtube_api.py videos --json              # os vídeos do seu canal
  python3 youtube_api.py video ID_DO_VIDEO --json
  python3 youtube_api.py comentarios ID_DO_VIDEO --json
  python3 youtube_api.py analytics ID_DO_VIDEO --json
  python3 youtube_api.py upload-rascunho video.mp4 --titulo "T" --feito-para-criancas nao --confirmo

Só usa a biblioteca padrão do Python. Testes com mocks, sem rede: tests/test_youtube_api.py.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com"
ANALYTICS = "https://youtubeanalytics.googleapis.com"
REDIRECT = "http://localhost:8080"
LEITURA = ["https://www.googleapis.com/auth/youtube.readonly",
           "https://www.googleapis.com/auth/yt-analytics.readonly"]
UPLOAD = ["https://www.googleapis.com/auth/youtube.upload"]


class ApiError(Exception):
    def __init__(self, status, corpo=""):
        super().__init__(f"HTTP {status}: {corpo[:200]}")
        self.status = status
        self.corpo = corpo


def http_json(metodo, url, dados=None, cabecalhos=None):
    """Um GET/POST que devolve JSON. É o único lugar que toca a rede: os testes
    trocam esta função por uma falsa, sem precisar de credencial."""
    corpo = json.dumps(dados).encode("utf-8") if dados is not None else None
    req = urllib.request.Request(url, data=corpo, method=metodo,
                                 headers={"Content-Type": "application/json", **(cabecalhos or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode("utf-8", "replace")) from e


def repositorio_de(caminho):
    """A pasta do repositório git que contém o caminho, ou None. Credencial dentro de um
    repositório acaba num commit e, num fork público, na internet."""
    d = os.path.dirname(os.path.abspath(caminho))
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        pai = os.path.dirname(d)
        if pai == d:
            return None
        d = pai


def caminho_secrets():
    return os.environ.get("YT_BR_CLIENT_SECRETS",
                          os.path.expanduser("~/.claude/youtube-br/client_secrets.json"))


TOKEN_ANTIGO = os.path.expanduser("~/.claude/youtube-br/token.json")
_CANAL = None            # o --canal da linha de comando


def _canais():
    """O módulo canais.py (a pasta dos canais), ou None se não der para importar."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-canais"))
        import canais
        return canais
    except Exception:
        return None


class CanalNaoEncontrado(Exception):
    pass


def canal_do_token(canal=None):
    """O canal cuja autorização vale agora: o pedido, senão o ativo."""
    c = _canais()
    pedido = canal or _CANAL
    if c is None:
        return None
    if pedido:
        nome = c.resolver(pedido)
        if not nome:
            raise CanalNaoEncontrado(pedido)
        return nome
    return c.ativo()


def caminho_token(canal=None, gravar=False):
    """Onde fica o token do canal. YT_BR_TOKEN vale mais que tudo."""
    if os.environ.get("YT_BR_TOKEN"):
        return os.environ["YT_BR_TOKEN"]
    c = _canais()
    nome = canal_do_token(canal)
    if nome and c:
        proprio = os.path.join(c.pasta(nome), "token.json")
        # o token antigo (um só para tudo) continua servindo enquanto há um canal só
        if not gravar and not os.path.exists(proprio) and len(c.todos()) == 1 \
                and os.path.exists(TOKEN_ANTIGO):
            return TOKEN_ANTIGO
        return proprio
    return TOKEN_ANTIGO


def conectados():
    """Cada canal e se a API está ligada nele (sem ler o conteúdo do token)."""
    c = _canais()
    if not c:
        return []
    out = []
    for n in c.todos():
        m = c.ler_meta(n)
        tok = os.path.join(c.pasta(n), "token.json")
        out.append({"canal": n, "arroba": m.get("arroba", ""), "conectado": os.path.exists(tok),
                    "youtube_id": m.get("youtube_id", ""), "youtube_titulo": m.get("youtube_titulo", "")})
    return out


def ler_secrets():
    try:
        with open(caminho_secrets(), encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    if repositorio_de(caminho_secrets()):
        print(f"ATENÇÃO  {caminho_secrets()} está dentro de um repositório git. Mova para "
              "~/.claude/youtube-br/ antes de qualquer commit.", file=sys.stderr)
    inst = d.get("installed") or d.get("web") or d
    return {"client_id": inst.get("client_id"), "client_secret": inst.get("client_secret")}


def ler_token(canal=None):
    try:
        with open(caminho_token(canal), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def gravar_token(tok, canal=None, caminho=None):
    caminho = caminho or caminho_token(canal, gravar=True)
    repo = repositorio_de(caminho)
    if repo:
        print(f"Não gravei o token: {caminho} fica dentro de um repositório git ({repo}), e um commit\n"
              "levaria o acesso ao canal junto. Deixe o padrão (~/.claude/youtube-br/token.json) ou aponte\n"
              "YT_BR_TOKEN para uma pasta fora de qualquer repositório.", file=sys.stderr)
        sys.exit(2)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    # o token dá acesso ao canal: só o dono do arquivo lê (no Windows o chmod não restringe, e não quebra)
    fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(tok, fh, indent=2, ensure_ascii=False)
    try:
        os.chmod(caminho, 0o600)
    except OSError:
        pass
    return caminho


def url_autorizacao(client_id, escopos, redirect=None, state=None):
    params = {"client_id": client_id, "redirect_uri": redirect or REDIRECT,
              "response_type": "code", "scope": " ".join(escopos),
              "access_type": "offline", "prompt": "consent"}
    if state:
        params["state"] = state          # o app confere na volta: a conexão é de quem pediu
    return f"{AUTH_URL}?{urllib.parse.urlencode(params)}"


def trocar_codigo(client, codigo, escopos, redirect=None):
    tok = http_json("POST", TOKEN_URL, {"code": codigo, "client_id": client["client_id"],
                                        "client_secret": client["client_secret"],
                                        "redirect_uri": redirect or REDIRECT,
                                        "grant_type": "authorization_code"})
    tok["scope"] = " ".join(escopos)
    return tok


def atualizar_token(client, tok):
    novo = http_json("POST", TOKEN_URL, {"refresh_token": tok["refresh_token"],
                                         "client_id": client["client_id"],
                                         "client_secret": client["client_secret"],
                                         "grant_type": "refresh_token"})
    novo["refresh_token"] = tok.get("refresh_token")
    novo["scope"] = tok.get("scope", "")
    return novo


class Api:
    """Uma sessão autorizada: guarda o token, renova quando expira (401) e
    devolve JSON. Sem token, nem tenta: explica e sai."""

    def __init__(self, escopos=None, canal=None):
        self.escopos = escopos or LEITURA
        self.client = ler_secrets()
        self.caminho = caminho_token(canal)
        self.tok = ler_token(canal) if canal else ler_token()
        if not self.client or not self.tok:
            nome = canal_do_token(canal)
            alvo = f" --canal {nome}" if nome else " --canal NOME_DO_CANAL"
            print("Sem credencial do YouTube" + (f" para o canal {nome}" if nome else "") +
                  ". O passo a passo está em docs/api-youtube.md:\n"
                  "  1. crie o projeto no Google Cloud e ative YouTube Data API v3\n"
                  "  2. baixe o client_secrets.json para ~/.claude/youtube-br/\n"
                  f"  3. rode: youtube_api.py auth{alvo}   (cada canal tem a própria autorização)",
                  file=sys.stderr)
            sys.exit(2)

    def get(self, url):
        try:
            return http_json("GET", url, cabecalhos={"Authorization": f"Bearer {self.tok['access_token']}"})
        except ApiError as e:
            if e.status != 401 or not self.tok.get("refresh_token"):
                raise
            self.tok = atualizar_token(self.client, self.tok)
            gravar_token(self.tok, caminho=self.caminho)
            return http_json("GET", url, cabecalhos={"Authorization": f"Bearer {self.tok['access_token']}"})

    def meu_canal(self):
        """O canal do YouTube que esta autorização alcança: id, título e @."""
        d = self.get(f"{API}/youtube/v3/channels?part=snippet&mine=true")
        itens = d.get("items") or []
        if not itens:
            return None
        sn = itens[0].get("snippet", {})
        return {"id": itens[0].get("id", ""), "titulo": sn.get("title", ""),
                "arroba": sn.get("customUrl", "")}

    def videos_do_canal(self, maximo=10):
        """Os vídeos do canal autorizado, com estatísticas. Pela playlist de envios."""
        canal = self.get(f"{API}/youtube/v3/channels?part=contentDetails,snippet&mine=true")
        itens = canal.get("items") or []
        if not itens:
            return []
        lista = itens[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = self.get(f"{API}/youtube/v3/playlistItems?part=contentDetails&playlistId={lista}"
                      f"&maxResults={maximo}")
        ids = [i["contentDetails"]["videoId"] for i in pl.get("items", [])]
        if not ids:
            return []
        return self.detalhes_videos(ids)

    def detalhes_videos(self, ids):
        d = self.get(f"{API}/youtube/v3/videos?part=snippet,statistics,contentDetails&id={','.join(ids)}")
        return [{"id": v["id"], "titulo": v["snippet"]["title"],
                 "publicado": v["snippet"].get("publishedAt"),
                 "duracao": v["contentDetails"].get("duration"),
                 "views": int(v["statistics"].get("viewCount", 0)),
                 "likes": int(v["statistics"].get("likeCount", 0)),
                 "comentarios": int(v["statistics"].get("commentCount", 0))}
                for v in d.get("items", [])]

    def comentarios(self, video_id, maximo=20):
        d = self.get(f"{API}/youtube/v3/commentThreads?part=snippet&videoId={video_id}"
                     f"&maxResults={maximo}&textFormat=plainText")
        out = []
        for item in d.get("items", []):
            c = item["snippet"]["topLevelComment"]["snippet"]
            out.append({"autor": c.get("authorDisplayName"), "texto": c.get("textDisplay"),
                        "curtidas": int(c.get("likeCount", 0)), "data": c.get("publishedAt")})
        return out

    def analytics(self, video_id, inicio=None, fim=None):
        """Sem --inicio, conta desde a publicação do vídeo (todo o período dele)."""
        import datetime
        fim = fim or datetime.date.today().isoformat()
        if not inicio:
            try:
                inicio = self.detalhes_videos([video_id])[0]["publicado"][:10]
            except Exception:
                inicio = "2010-01-01"
        q = urllib.parse.urlencode({"ids": "channel==MINE", "startDate": inicio, "endDate": fim,
                                    "metrics": "views,averageViewDuration,averagePercentageViewed",
                                    "dimensions": "video", "filters": f"video=={video_id}"})
        d = self.get(f"{ANALYTICS}/v2/reports?{q}")
        linhas = d.get("rows") or []
        if not linhas:
            return {"video": video_id, "views": None, "duracao_media_s": None, "porcentagem_media": None,
                    "aviso": "sem dados no período (a Analytics API demora dias para mostrar um vídeo novo)."}
        _, views, dur, pct = linhas[0]
        return {"video": video_id, "views": int(views), "duracao_media_s": round(float(dur), 1),
                "porcentagem_media": round(float(pct), 1)}


def upload_rascunho(api, arquivo, titulo, descricao="", privacidade="private", confirmar=False, para_criancas=None):
    """Sobe um vídeo como rascunho. Sem --confirmo, recusa. Sem privacidade
    public: o comando nem aceita o valor. "Feito para crianças" é obrigatório e
    explícito: marcar errado tem punição (ver o nicho infantil no nichos.json)."""
    if para_criancas is None:
        print("Diga se o vídeo é feito para crianças: --feito-para-criancas sim ou nao. O pacote não\n"
              "escolhe por você, porque marcar errado tem punição no YouTube.", file=sys.stderr)
        return 2
    if privacidade not in ("private", "unlisted"):
        print("upload-rascunho só aceita private ou unlisted. Publicar é decisão sua, no Studio.",
              file=sys.stderr)
        return 2
    if not confirmar:
        print("Nada foi enviado. Para subir como rascunho, rode de novo com --confirmo, e confira\n"
              "o título e a descrição antes: depois de subir, revise no Studio. A pergunta\n"
              "continua sendo: publica assim, ou muda?", file=sys.stderr)
        return 2
    if not os.path.isfile(arquivo):
        print(f"não achei {arquivo}", file=sys.stderr)
        return 2
    if "youtube.upload" not in (api.tok.get("scope") or ""):
        print("O token não tem o escopo youtube.upload. Rode `auth` de novo pedindo esse escopo:\n"
              "  youtube_api.py auth --upload  (depois cole o código)", file=sys.stderr)
        return 2
    meta = {"snippet": {"title": titulo, "description": descricao, "categoryId": "22"},
            "status": {"privacyStatus": privacidade, "selfDeclaredMadeForKids": bool(para_criancas)}}
    limite = "YT_BR_UPLOAD"
    corpo = (f"--{limite}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"
             f"{json.dumps(meta, ensure_ascii=False)}\r\n--{limite}\r\n"
             f"Content-Type: video/mp4\r\n\r\n").encode("utf-8")
    with open(arquivo, "rb") as fh:
        corpo += fh.read()
    corpo += f"\r\n--{limite}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        f"{API}/upload/youtube/v3/videos?uploadType=multipart&part=snippet,status", data=corpo,
        method="POST", headers={"Authorization": f"Bearer {api.tok['access_token']}",
                                "Content-Type": f"multipart/related; boundary={limite}"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            d = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode("utf-8", "replace")) from e
    print(f"Rascunho enviado: {d['id']} ({privacidade}). Nada publicado: revise no Studio e\n"
          "mude a privacidade quando quiser. A pergunta continua: publica assim, ou muda?")
    return 0


def _sem_arroba(t):
    return (t or "").strip().lstrip("@").lower()


def registrar_canal(nome, info):
    """Grava no canal.json qual canal do YouTube foi autorizado e devolve avisos
    (o token é de outro canal já conectado, ou o @ não bate)."""
    c = _canais()
    if not c or not nome or not info:
        return []
    avisos = []
    for outro in c.todos():
        if outro != nome and c.ler_meta(outro).get("youtube_id") == info["id"]:
            avisos.append(f"ATENÇÃO  essa autorização é do mesmo canal do YouTube que '{outro}'. "
                          "Na tela do Google, escolha o canal certo (conta de marca) e rode o auth de novo.")
    meta = c.ler_meta(nome)
    if meta.get("arroba") and info.get("arroba") and _sem_arroba(meta["arroba"]) != _sem_arroba(info["arroba"]):
        avisos.append(f"ATENÇÃO  o canal '{nome}' tem {meta['arroba']}, mas a autorização é de "
                      f"{info['arroba']} ({info['titulo']}). Confira se escolheu o canal certo no Google.")
    meta.update(youtube_id=info["id"], youtube_titulo=info["titulo"])
    if not meta.get("arroba") and info.get("arroba"):
        meta["arroba"] = info["arroba"]
    c._gravar_meta(nome, meta)
    return avisos


def main():
    global _CANAL
    ap = argparse.ArgumentParser(description="A API do YouTube, opcional, com a sua autorização.")
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--canal", help="o canal (nome, slug ou @); sem ele, vale o canal ativo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    _add = sub.add_parser
    sub.add_parser = lambda *x, **k: _add(*x, parents=[comum], **k)

    s = sub.add_parser("auth", help="autoriza: mostra a URL, depois troca o código pelo token")
    s.add_argument("--code", help="o código que o Google devolveu na URL de retorno")
    s.add_argument("--upload", action="store_true", help="pede também o escopo de upload em rascunho")
    s.add_argument("--redirect", help="endereço de retorno do seu app (padrão: http://localhost:8080)")
    s.add_argument("--state", help="valor que o Google devolve junto com o código (o app confere)")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("videos", help="os vídeos do seu canal, com estatísticas")
    s.add_argument("--maximo", type=int, default=10)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("video", help="um vídeo, com estatísticas")
    s.add_argument("id")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("comentarios", help="os comentários de um vídeo")
    s.add_argument("id")
    s.add_argument("--maximo", type=int, default=20)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("analytics", help="views, duração média e % assistida de um vídeo")
    s.add_argument("id")
    s.add_argument("--inicio", help="AAAA-MM-DD (padrão: a data de publicação do vídeo)")
    s.add_argument("--fim")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("upload-rascunho", help="sobe um vídeo como PRIVADO ou não listado (opt-in)")
    s.add_argument("arquivo")
    s.add_argument("--titulo", required=True)
    s.add_argument("--descricao", default="")
    s.add_argument("--privacidade", default="private", choices=["private", "unlisted", "public"])
    s.add_argument("--confirmo", action="store_true", help="confirma o envio como rascunho")
    s.add_argument("--feito-para-criancas", choices=["sim", "nao"], help="obrigatório: o vídeo é feito para crianças?")
    s = sub.add_parser("conectados", help="cada canal e se a API está ligada nele")
    s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    _CANAL = a.canal

    if a.cmd == "conectados":
        lista = conectados()
        if a.json:
            print(json.dumps(lista, ensure_ascii=False, indent=1))
        else:
            for x in lista:
                estado = "API ligada" if x["conectado"] else "sem API"
                quem = f" ({x['youtube_titulo']})" if x["youtube_titulo"] else ""
                print(f"{x['canal']}\t{x['arroba'] or '-'}\t{estado}{quem}")
            if not lista:
                print("Nenhum canal criado. Crie com: canais.py criar NOME --nicho ...")
        return
    try:
        nome = canal_do_token()
    except CanalNaoEncontrado as e:
        c = _canais()
        print(f"Canal \"{e}\" não encontrado. Existentes: {', '.join(c.todos()) if c else '-'}", file=sys.stderr)
        sys.exit(2)
    c = _canais()
    if not nome and c and len(c.todos()) > 1 and not os.environ.get("YT_BR_TOKEN"):
        print("Vários canais e nenhum ativo: diga qual com --canal "
              f"({', '.join(c.todos())}). Cada canal tem a própria autorização.", file=sys.stderr)
        sys.exit(2)

    if a.cmd == "auth":
        client = ler_secrets()
        if not client:
            print("Falta o client_secrets.json. O passo a passo está em docs/api-youtube.md.",
                  file=sys.stderr)
            sys.exit(2)
        escopos = LEITURA + (UPLOAD if a.upload else [])
        if not a.code:
            url = url_autorizacao(client["client_id"], escopos, a.redirect, a.state)
            if a.json:
                print(json.dumps({"url": url, "canal": nome}, ensure_ascii=False))
                return
            print("Abra esta URL, autorize e copie o código da barra de endereço:\n")
            print(url)
            print("\nNa tela do Google, escolha o canal certo (se você tiver mais de um, cada um é uma\n"
                  "conta de marca). Depois rode: youtube_api.py auth"
                  + (f" --canal {nome}" if nome else "") + " --code CODIGO" + (" --upload" if a.upload else ""))
            return
        tok = trocar_codigo(client, a.code, escopos, a.redirect)
        caminho = gravar_token(tok, nome)
        info, avisos = None, []
        if nome:
            try:
                info = Api(canal=nome).meu_canal()
            except (Exception, SystemExit):
                info = None
            if info:
                avisos = registrar_canal(nome, info)
        if a.json:
            print(json.dumps({"canal": nome, "conectado": True, "youtube": info, "avisos": avisos},
                             ensure_ascii=False))
            return
        print(f"Token gravado em {caminho}" + (f" (canal {nome})" if nome else "") +
              ". Revogue quando quiser em https://myaccount.google.com/permissions")
        if info:
            print(f"Canal autorizado: {info['titulo']} {info['arroba']}")
        for aviso in avisos:
            print(aviso, file=sys.stderr)
        return

    api = Api(canal=nome) if nome else Api()
    if a.cmd == "videos":
        out = api.videos_do_canal(a.maximo)
    elif a.cmd == "video":
        out = api.detalhes_videos([a.id])
    elif a.cmd == "comentarios":
        out = api.comentarios(a.id, a.maximo)
    elif a.cmd == "analytics":
        out = api.analytics(a.id, a.inicio, a.fim)
    elif a.cmd == "upload-rascunho":
        criancas = None if a.feito_para_criancas is None else a.feito_para_criancas == "sim"
        sys.exit(upload_rascunho(api, a.arquivo, a.titulo, a.descricao, a.privacidade, a.confirmo, criancas))
    if getattr(a, "json", False):
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for item in (out if isinstance(out, list) else [out]):
            print(json.dumps(item, ensure_ascii=False))


if __name__ == "__main__":
    main()
