from app.api import criar_api
from servicos.chamados.banco import banco
from servicos.chamados.dados_exemplo import carregar
from servicos.chamados.notificacoes.rotas import router as notificacoes
from servicos.chamados.rotas import router

app = criar_api("Chamados", banco, carregar, router, notificacoes)
