from app.api import criar_api
from servicos.usuarios.auth.rotas import router as auth
from servicos.usuarios.banco import banco
from servicos.usuarios.dados_exemplo import carregar
from servicos.usuarios.rotas import router

app = criar_api("Usuários", banco, carregar, auth, router)
