#!/usr/bin/env python3
"""Exemplo de servidor HTTP para o seu app conversar com o agente de YouTube.

    python -m pip install claude-agent-sdk fastapi uvicorn
    set ANTHROPIC_API_KEY=...            (no Linux/macOS: export ANTHROPIC_API_KEY=...)
    python -m uvicorn servidor_exemplo:app --app-dir app --port 8000

O seu app (site, celular) chama:

    POST /conversar   {"mensagem": "Audite o canal @exemplo", "sessao": null}
    -> {"texto": "...", "sessao": "abc123", "custo_usd": 0.12, "erro": null}

Guarde "sessao" e mande de volta na próxima mensagem para continuar a conversa.

IMPORTANTE: o id do usuário sai do LOGIN do seu app, nunca do corpo da
requisição. Troque a função usuario_logado pela checagem de sessão/JWT do seu
sistema; do jeito que está, ela recusa tudo.
"""
from __future__ import annotations

import os
import re

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel

from youtube_agent import ID_VALIDO, conversar

app = FastAPI(title="YouTube Agent BR")

# Quanto cada conversa pode gastar, no máximo (em dólares). Ajuste ao seu plano.
LIMITE_USD = float(os.environ.get("YT_AGENT_LIMITE_USD", "1.0"))


class Pedido(BaseModel):
    mensagem: str
    sessao: str | None = None


def usuario_logado(request: Request) -> str:
    """TROQUE ISTO pela autenticação do seu app (cookie de sessão, JWT, Firebase...).

    Deve devolver um id estável e só com letras minúsculas, números, - e _
    (por exemplo, o id do banco). Nunca aceite o id vindo do próprio usuário.
    """
    raise HTTPException(status_code=401, detail="Ligue a autenticação do seu app aqui.")


@app.post("/conversar")
async def rota_conversar(pedido: Pedido, usuario: str = Depends(usuario_logado)):
    if not ID_VALIDO.match(usuario):
        usuario = re.sub(r"[^a-z0-9_-]", "-", usuario.lower())[:64].strip("-") or "sem-id"
    if not pedido.mensagem.strip():
        raise HTTPException(status_code=400, detail="Mensagem vazia.")
    return await conversar(usuario, pedido.mensagem, sessao=pedido.sessao,
                           limite_usd=LIMITE_USD)
