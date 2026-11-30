from fastapi import Depends
from sqlalchemy.orm import Session

from app.autenticacao import NAO_AUTENTICADO, Identidade, usuario_atual as identidade_atual
from app.erros import SemPermissao
from servicos.usuarios.banco import get_db
from servicos.usuarios.modelos import Usuario


def usuario_atual(
    identidade: Identidade = Depends(identidade_atual), db: Session = Depends(get_db),
) -> Usuario:
    usuario = db.get(Usuario, identidade.id)
    if usuario is None or not usuario.ativo:
        raise NAO_AUTENTICADO
    return usuario


def exigir_perfil(*perfis: str):
    def verificar(usuario: Usuario = Depends(usuario_atual)) -> Usuario:
        if usuario.perfil not in perfis:
            raise SemPermissao("Você não tem permissão para esta ação.")
        return usuario

    return verificar
