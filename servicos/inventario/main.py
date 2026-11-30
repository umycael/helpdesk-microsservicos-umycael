from app.api import criar_api
from servicos.inventario.banco import banco
from servicos.inventario.dados_exemplo import carregar
from servicos.inventario.rotas import router

app = criar_api("Inventário", banco, carregar, router)
