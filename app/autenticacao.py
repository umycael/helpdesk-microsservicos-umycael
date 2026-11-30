from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer

from app import tokens
from app.config import URL_USUARIOS
from app.consulta_http import consultar
from app.erros import SemPermissao

esquema = HTTPBearer(auto_error=False)
NAO_AUTENTICADO = HTTPException(
    401, "Faça login para continuar.", headers={"WWW-Authenticate": "Bearer"},
)


@dataclass(frozen=True)
class Identidade:
    id: int
    perfil: str
    autorizacao: str = field(repr=False)


def usuario_atual(request: Request, credenciais=Depends(esquema)) -> Identidade:
    if credenciais is None:
        raise NAO_AUTENTICADO
    try:
        usuario_id, perfil = tokens.ler(credenciais.credentials)
    except tokens.TokenInvalido:
        raise NAO_AUTENTICADO
    return Identidade(usuario_id, perfil, request.headers["Authorization"])


def usuario_ativo(identidade: Identidade = Depends(usuario_atual)) -> Identidade:
    conta = consultar(f"{URL_USUARIOS}/auth/eu", identidade.autorizacao, "Usuários")
    return Identidade(identidade.id, conta["perfil"], identidade.autorizacao)


def exigir_perfil(*perfis: str):
    def verificar(usuario: Identidade = Depends(usuario_ativo)) -> Identidade:
        if usuario.perfil not in perfis:
            raise SemPermissao("Você não tem permissão para esta ação.")
        return usuario

    return verificar
