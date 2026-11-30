from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.autenticacao import usuario_ativo
from servicos.chamados.banco import get_db
from servicos.chamados.notificacoes import servico
from servicos.chamados.notificacoes.esquemas import NotificacaoSaida
from app.autenticacao import Identidade

router = APIRouter(prefix="/notificacoes", tags=["Notificações"])


@router.get("", response_model=list[NotificacaoSaida])
def minhas_notificacoes(usuario: Identidade = Depends(usuario_ativo), db: Session = Depends(get_db)):
    """Cada usuário vê só as próprias notificações."""
    return servico.listar(db, usuario.id)
