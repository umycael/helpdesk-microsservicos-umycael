import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import DOCS_ATIVA, JWT_SEGREDO
from app.erros import DependenciaIndisponivel, NaoEncontrado, RegraDeNegocio, SemPermissao
from app.seguranca_http import CabecalhosDeSeguranca


def criar_api(nome, banco, dados_exemplo, *rotas):
    @asynccontextmanager
    async def ciclo_de_vida(app):
        if len(JWT_SEGREDO) < 32:
            raise RuntimeError("JWT_SEGREDO precisa de pelo menos 32 caracteres. Rode python3 configurar.py.")
        banco.base.metadata.create_all(banco.engine)
        if os.getenv("DADOS_EXEMPLO", "1") == "1":
            with banco.sessao() as db:
                dados_exemplo(db)
        yield

    api = FastAPI(
        title=f"HelpDesk TI · {nome}", lifespan=ciclo_de_vida,
        docs_url="/docs" if DOCS_ATIVA else None, redoc_url=None,
        openapi_url="/openapi.json" if DOCS_ATIVA else None,
    )
    api.add_middleware(CabecalhosDeSeguranca)
    for router in rotas:
        api.include_router(router)

    @api.get("/saude", tags=["Saúde"])
    def saude():
        try:
            with banco.engine.connect() as conexao:
                conexao.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse(status_code=503, content={"status": "indisponivel"})
        return {"status": "ok"}

    @api.exception_handler(NaoEncontrado)
    def tratar_nao_encontrado(request, erro):
        return JSONResponse(status_code=404, content={"detail": str(erro)})

    @api.exception_handler(RegraDeNegocio)
    def tratar_regra(request, erro):
        return JSONResponse(status_code=422, content={"detail": str(erro)})

    @api.exception_handler(SemPermissao)
    def tratar_permissao(request, erro):
        return JSONResponse(status_code=403, content={"detail": str(erro)})

    @api.exception_handler(DependenciaIndisponivel)
    def tratar_dependencia(request, erro):
        return JSONResponse(status_code=503, content={"detail": str(erro)})

    @api.exception_handler(IntegrityError)
    def tratar_conflito(request, erro):
        return JSONResponse(status_code=409, content={"detail": "O registro conflita com outro já existente."})

    return api
