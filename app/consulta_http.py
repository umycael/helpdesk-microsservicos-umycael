import httpx
from fastapi import HTTPException

from app.erros import DependenciaIndisponivel, NaoEncontrado

TIMEOUT = 2.0


def consultar(url, autorizacao, servico, mensagem_404=None):
    mensagem_falha = f"Serviço de {servico} indisponível. Tente novamente."
    try:
        resposta = httpx.get(
            url, headers={"Authorization": autorizacao}, timeout=TIMEOUT, trust_env=False,
        )
    except httpx.RequestError as erro:
        raise DependenciaIndisponivel(mensagem_falha) from erro
    if resposta.status_code == 404 and mensagem_404:
        raise NaoEncontrado(mensagem_404)
    if resposta.status_code == 401:
        raise HTTPException(401, "Faça login para continuar.", headers={"WWW-Authenticate": "Bearer"})
    if resposta.status_code != 200:
        raise DependenciaIndisponivel(mensagem_falha)
    return resposta.json()
