import os

from app.config import URL_USUARIOS
from app.consulta_http import consultar
from app.erros import RegraDeNegocio

URL_INVENTARIO = os.getenv("URL_INVENTARIO", "http://inventario:8000")


def conferir_ativo(ativo_id, autorizacao):
    consultar(
        f"{URL_INVENTARIO}/ativos/{ativo_id}", autorizacao, "Inventário",
        f"Equipamento {ativo_id} não encontrado.",
    )


def conferir_tecnico(tecnico_id, autorizacao):
    usuario = consultar(
        f"{URL_USUARIOS}/usuarios/{tecnico_id}", autorizacao, "Usuários",
        f"Usuário {tecnico_id} não encontrado.",
    )
    if usuario["perfil"] != "tecnico":
        raise RegraDeNegocio(f"Usuário {tecnico_id} não é técnico.")
