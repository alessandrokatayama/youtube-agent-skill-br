#!/usr/bin/env python3
"""Exemplo de servidor HTTP para o seu app usar o agente de YouTube (multicanal).

    python -m pip install claude-agent-sdk fastapi uvicorn yt-dlp pillow
    set ANTHROPIC_API_KEY=...            (Linux/macOS: export ANTHROPIC_API_KEY=...)
    set YT_AGENT_SEGREDO=<texto aleatório com 32+ caracteres>
    set YT_BR_CLIENT_SECRETS=C:\\segredos\\client_secrets.json   (só para conectar ao YouTube)
    set YT_AGENT_URL=https://seuapp.com.br                       (o endereço público do app)
    python -m uvicorn servidor_exemplo:app --app-dir app --port 8000

Rotas (todas do usuário logado):

    GET  /canais                          os canais dele, com nicho, @ e API ligada ou não
    POST /canais                          cria um canal {"nome", "nicho", "arroba"}
    GET  /painel?atualizar=false          um cartão por canal: o que fazer agora, números, pautas
    POST /canais/{canal}/conversar        {"mensagem", "sessao"} -> {"texto", "sessao", ...}
    GET  /canais/{canal}/conectar         manda para o Google ("Conectar meu canal")
    GET  /youtube/volta                   o Google volta aqui com ?code=&state=

IMPORTANTE: o id do usuário sai do LOGIN do seu app, nunca do corpo da
requisição. Troque a função usuario_logado pela checagem de sessão/JWT do seu
sistema; do jeito que está, ela recusa tudo.
"""
from __future__ import annotations

import asyncio
import os

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

import youtube_agent as ya

app = FastAPI(title="YouTube Agent BR")

# Quanto cada mensagem pode gastar, no máximo (em dólares). Ajuste ao seu plano.
LIMITE_USD = float(os.environ.get("YT_AGENT_LIMITE_USD", "1.0"))
URL_APP = os.environ.get("YT_AGENT_URL", "http://localhost:8000").rstrip("/")
VOLTA = f"{URL_APP}/youtube/volta"      # cadastre este endereço no Google Cloud


class Pedido(BaseModel):
    mensagem: str
    sessao: str | None = None


class NovoCanal(BaseModel):
    nome: str
    nicho: str | None = None
    arroba: str | None = None


def usuario_logado(request: Request) -> str:
    """TROQUE ISTO pela autenticação do seu app (cookie de sessão, JWT, Firebase...).

    Deve devolver um id estável só com letras minúsculas, números, - e _
    (por exemplo, o id do banco). Nunca aceite o id vindo do próprio usuário.
    """
    raise HTTPException(status_code=401, detail="Ligue a autenticação do seu app aqui.")


def _canal_do_usuario(usuario: str, canal: str) -> None:
    if not ya.canal_existe(ya.pastas_do_usuario(usuario), canal):
        raise HTTPException(status_code=404, detail="Canal não encontrado.")


@app.get("/canais")
async def rota_canais(usuario: str = Depends(usuario_logado)):
    return await asyncio.to_thread(ya.canais_do_usuario, usuario)


@app.post("/canais")
async def rota_criar_canal(novo: NovoCanal, usuario: str = Depends(usuario_logado)):
    try:
        r = await asyncio.to_thread(ya.criar_canal, usuario, novo.nome, nicho=novo.nicho, arroba=novo.arroba)
    except ya.CanalInvalido as e:
        raise HTTPException(status_code=400, detail=str(e)) from None
    if not r["ok"]:
        raise HTTPException(status_code=400, detail=r["mensagem"])
    return r


@app.get("/painel")
async def rota_painel(atualizar: bool = False, usuario: str = Depends(usuario_logado)):
    return await asyncio.to_thread(ya.painel_do_usuario, usuario, None, atualizar)


@app.post("/canais/{canal}/conversar")
async def rota_conversar(canal: str, pedido: Pedido, usuario: str = Depends(usuario_logado)):
    _canal_do_usuario(usuario, canal)
    if not pedido.mensagem.strip():
        raise HTTPException(status_code=400, detail="Mensagem vazia.")
    return await ya.conversar(usuario, pedido.mensagem, canal=canal, sessao=pedido.sessao,
                              limite_usd=LIMITE_USD)


@app.get("/canais/{canal}/conectar")
async def rota_conectar(canal: str, usuario: str = Depends(usuario_logado)):
    _canal_do_usuario(usuario, canal)
    url = await asyncio.to_thread(ya.conectar_canal_url, usuario, canal, VOLTA)
    return RedirectResponse(url)


@app.get("/youtube/volta")
async def rota_volta(state: str, code: str | None = None, error: str | None = None,
                     usuario: str = Depends(usuario_logado)):
    if error or not code:
        raise HTTPException(status_code=400, detail="Conexão cancelada no Google.")
    try:
        dono, _canal = ya.ler_state(state)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None
    if dono != usuario:            # o link de conexão de uma pessoa não serve para outra
        raise HTTPException(status_code=403, detail="Esta conexão foi aberta por outro usuário.")
    r = await asyncio.to_thread(ya.finalizar_conexao, state, code, VOLTA)
    # Mostre r["avisos"] na tela: eles dizem se a pessoa escolheu o canal errado no Google.
    return r
