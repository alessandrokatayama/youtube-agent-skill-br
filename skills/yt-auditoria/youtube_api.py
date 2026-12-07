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
  - o token: YT_BR_TOKEN ou ~/.claude/youtube-br/token.json (gravado pelo `auth`)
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
  python3 youtube_api.py auth                       # mostra a URL, você cola o código
  python3 youtube_api.py auth --code 4/0A...        # troca o código pelo token e grava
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


def caminho_token():
    return os.environ.get("YT_BR_TOKEN", os.path.expanduser("~/.claude/youtube-br/token.json"))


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


def ler_token():
    try:
        with open(caminho_token(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def gravar_token(tok):
    caminho = caminho_token()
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


def url_autorizacao(client_id, escopos):
    q = urllib.parse.urlencode({"client_id": client_id, "redirect_uri": REDIRECT,
                                "response_type": "code", "scope": " ".join(escopos),
                                "access_type": "offline", "prompt": "consent"})
    return f"{AUTH_URL}?{q}"


def trocar_codigo(client, codigo, escopos):
    tok = http_json("POST", TOKEN_URL, {"code": codigo, "client_id": client["client_id"],
                                        "client_secret": client["client_secret"],
                                        "redirect_uri": REDIRECT, "grant_type": "authorization_code"})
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

    def __init__(self, escopos=None):
        self.escopos = escopos or LEITURA
        self.client = ler_secrets()
        self.tok = ler_token()
        if not self.client or not self.tok:
            print("Sem credencial do YouTube. O passo a passo está em docs/api-youtube.md:\n"
                  "  1. crie o projeto no Google Cloud e ative YouTube Data API v3\n"
                  "  2. baixe o client_secrets.json para ~/.claude/youtube-br/\n"
                  "  3. rode: youtube_api.py auth", file=sys.stderr)
            sys.exit(2)

    def get(self, url):
        try:
            return http_json("GET", url, cabecalhos={"Authorization": f"Bearer {self.tok['access_token']}"})
        except ApiError as e:
            if e.status != 401 or not self.tok.get("refresh_token"):
                raise
            self.tok = atualizar_token(self.client, self.tok)
            gravar_token(self.tok)
            return http_json("GET", url, cabecalhos={"Authorization": f"Bearer {self.tok['access_token']}"})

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


def main():
    ap = argparse.ArgumentParser(description="A API do YouTube, opcional, com a sua autorização.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("auth", help="autoriza: mostra a URL, depois troca o código pelo token")
    s.add_argument("--code", help="o código que o Google devolveu na URL de retorno")
    s.add_argument("--upload", action="store_true", help="pede também o escopo de upload em rascunho")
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
    a = ap.parse_args()

    if a.cmd == "auth":
        client = ler_secrets()
        if not client:
            print("Falta o client_secrets.json. O passo a passo está em docs/api-youtube.md.",
                  file=sys.stderr)
            sys.exit(2)
        escopos = LEITURA + (UPLOAD if a.upload else [])
        if not a.code:
            print("Abra esta URL, autorize e copie o código da barra de endereço:\n")
            print(url_autorizacao(client["client_id"], escopos))
            print("\nDepois rode: youtube_api.py auth --code CODIGO" + (" --upload" if a.upload else ""))
            return
        tok = trocar_codigo(client, a.code, escopos)
        print(f"Token gravado em {gravar_token(tok)}. Validade do acesso: revogue quando quiser em "
              "https://myaccount.google.com/permissions")
        return

    api = Api()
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
