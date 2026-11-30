import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, JSONResponse, Response

from app.config import DOCS_ATIVA, TAMANHO_MAXIMO_REQUISICAO
from app.seguranca_http import CabecalhosDeSeguranca

WEB = Path(__file__).parent / "web"
SERVICOS = {
    "usuarios": ("Usuários", os.getenv("URL_USUARIOS", "http://usuarios:8000")),
    "inventario": ("Inventário", os.getenv("URL_INVENTARIO", "http://inventario:8000")),
    "chamados": ("Chamados", os.getenv("URL_CHAMADOS", "http://chamados:8000")),
}
DESTINOS = {
    "auth": "usuarios", "usuarios": "usuarios", "ativos": "inventario",
    "chamados": "chamados", "notificacoes": "chamados",
}


@asynccontextmanager
async def ciclo_de_vida(app):
    async with httpx.AsyncClient(timeout=5, trust_env=False) as cliente:
        app.state.cliente = cliente
        yield


app = FastAPI(title="HelpDesk TI · Gateway", lifespan=ciclo_de_vida, openapi_url=None)
app.add_middleware(CabecalhosDeSeguranca)


@app.get("/")
def tela():
    return FileResponse(WEB / "index.html")


@app.get("/app.js")
def script():
    return FileResponse(WEB / "app.js", media_type="text/javascript")


@app.get("/estilo.css")
def estilo():
    return FileResponse(WEB / "estilo.css", media_type="text/css")


async def estado(cliente, url):
    try:
        resposta = await cliente.get(f"{url}/saude", timeout=1)
        return "ok" if resposta.status_code == 200 else "indisponivel"
    except httpx.RequestError:
        return "indisponivel"


@app.get("/saude")
async def saude(request: Request):
    resultados = await asyncio.gather(*(
        estado(request.app.state.cliente, url) for _, url in SERVICOS.values()
    ))
    ok = all(resultado == "ok" for resultado in resultados)
    return JSONResponse(
        {"status": "ok" if ok else "degradado", "servicos": dict(zip(SERVICOS, resultados))},
        status_code=200 if ok else 503,
    )


async def enviar(request, nome, caminho, corpo=b""):
    rotulo, url = SERVICOS[nome]
    cabecalhos = {
        chave: request.headers[chave]
        for chave in ("authorization", "content-type") if chave in request.headers
    }
    try:
        resposta = await request.app.state.cliente.request(
            request.method, f"{url}{caminho}", headers=cabecalhos,
            params=request.query_params.multi_items(), content=corpo,
        )
    except httpx.RequestError as erro:
        raise HTTPException(503, f"Serviço de {rotulo} indisponível. Tente novamente.") from erro

    cabecalhos = {
        chave: resposta.headers[chave]
        for chave in ("content-type", "www-authenticate", "allow") if chave in resposta.headers
    }
    return Response(resposta.content, status_code=resposta.status_code, headers=cabecalhos)


if DOCS_ATIVA:
    @app.get("/docs")
    def documentacao():
        return get_swagger_ui_html(
            openapi_url="/openapi/usuarios.json", title="HelpDesk TI · APIs",
            swagger_ui_parameters={"urls": [
                {"name": rotulo, "url": f"/openapi/{nome}.json"}
                for nome, (rotulo, _) in SERVICOS.items()
            ]},
        )

    @app.get("/openapi/{nome}.json")
    async def esquema(request: Request, nome: str):
        if nome not in SERVICOS:
            raise HTTPException(404, "Serviço não encontrado.")
        return await enviar(request, nome, "/openapi.json")


@app.api_route("/{rota:path}", methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS", "HEAD"])
async def encaminhar(request: Request, rota: str):
    nome = DESTINOS.get(rota.split("/", 1)[0])
    if nome is None or any(parte in {".", ".."} for parte in rota.split("/")):
        raise HTTPException(404, "Rota não encontrada.")

    corpo = bytearray()
    async for parte in request.stream():
        if len(corpo) + len(parte) > TAMANHO_MAXIMO_REQUISICAO:
            raise HTTPException(413, "Requisição grande demais.")
        corpo.extend(parte)
    caminho = request.scope["raw_path"].decode("ascii")
    return await enviar(request, nome, caminho, bytes(corpo))
