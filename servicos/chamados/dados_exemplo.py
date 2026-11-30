from datetime import datetime

from sqlalchemy import select

from servicos.chamados.modelos import Chamado
from servicos.chamados.servico import calcular_prazo, notificar_abertura, notificar_atribuicao


def carregar(db):
    if db.scalar(select(Chamado.id).limit(1)) is not None:
        return

    # IDs dos usuários e equipamentos cadastrados pelos dados de exemplo.
    exemplos = [
        ("Computador não liga", "Apertei o botão e nada acontece.", "alta", 2, 1, 4),
        ("Impressora atolando papel", "Atola a cada 3 folhas.", "media", 3, 2, None),
        ("Acesso ao sistema de RH", "Preciso de acesso para a nova estagiária.", "baixa", 3, None, None),
    ]
    agora = datetime.now()
    for titulo, descricao, prioridade, solicitante, ativo, tecnico in exemplos:
        chamado = Chamado(
            titulo=titulo, descricao=descricao, prioridade=prioridade,
            solicitante_id=solicitante, ativo_id=ativo, tecnico_id=tecnico,
            status="em_atendimento" if tecnico else "aberto", criado_em=agora,
            prazo_sla=calcular_prazo(prioridade, agora),
        )
        db.add(chamado)
        db.flush()
        notificar_abertura(db, chamado)
        if tecnico:
            notificar_atribuicao(db, chamado)
    db.commit()
