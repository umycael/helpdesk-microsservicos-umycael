import os

from servicos.usuarios import servico
from servicos.usuarios.esquemas import UsuarioCriar


def carregar(db):
    if servico.listar(db):
        return
    senha = os.getenv("SENHA_EXEMPLO", "Helpdesk2026")
    contas = [
        ("Admin TI", "admin", "admin"),
        ("Ana Souza", "ana", "solicitante"),
        ("Bruno Lima", "bruno", "solicitante"),
        ("Carla Dias", "carla", "tecnico"),
        ("Diego Rocha", "diego", "tecnico"),
    ]
    for nome, login, perfil in contas:
        servico.criar(db, UsuarioCriar(nome=nome, email=f"{login}@empresa.com", perfil=perfil, senha=senha))
