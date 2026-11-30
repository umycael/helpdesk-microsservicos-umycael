import pytest

from servicos.chamados.banco import Base as Chamados
from servicos.inventario.banco import Base as Inventario
from servicos.usuarios.banco import Base as Usuarios
from servicos.usuarios.modelos import Usuario


def test_cada_banco_tem_apenas_suas_tabelas():
    assert set(Usuarios.metadata.tables) == {"usuarios"}
    assert set(Inventario.metadata.tables) == {"ativos"}
    assert set(Chamados.metadata.tables) == {"chamados", "comentarios", "notificacoes"}
    assert not Chamados.metadata.tables["chamados"].foreign_keys


@pytest.mark.parametrize("nome,rota", [
    ("usuarios", "/usuarios"), ("inventario", "/ativos"), ("chamados", "/chamados"),
])
def test_cada_servico_confere_token(rede, contas, nome, rota):
    apps, _, _ = rede
    assert apps[nome].get(rota).status_code == 401
    headers = contas["ana"]["headers"]
    assert apps[nome].get(rota, headers=headers).status_code == 200
    assert apps[nome].get(rota, headers={"Authorization": headers["Authorization"] + "x"}).status_code == 401


def test_inventario_indisponivel_afeta_so_chamado_com_ativo(cliente, contas, ativo, rede):
    _, indisponiveis, _ = rede
    indisponiveis.add("inventario")
    h = contas["carla"]["headers"]
    dados = {"titulo": "Impressora", "descricao": "Sem papel", "prioridade": "baixa"}

    assert cliente.get("/usuarios", headers=h).status_code == 200
    assert cliente.get("/chamados", headers=h).json() == []
    r = cliente.post("/chamados", headers=h, json={**dados, "ativo_id": ativo["id"]})
    assert r.status_code == 503
    assert "Inventário indisponível" in r.json()["detail"]
    assert cliente.get("/chamados", headers=h).json() == []
    assert cliente.post("/chamados", headers=h, json=dados).status_code == 201

    saude = cliente.get("/saude")
    assert saude.status_code == 503
    assert saude.json()["servicos"] == {"usuarios": "ok", "inventario": "indisponivel", "chamados": "ok"}


def test_usuarios_indisponivel_impede_atribuicao(cliente, contas, rede):
    _, indisponiveis, _ = rede
    h = contas["carla"]["headers"]
    dados = {"titulo": "Impressora", "descricao": "Sem papel", "prioridade": "baixa"}
    cid = cliente.post("/chamados", headers=h, json=dados).json()["id"]

    indisponiveis.add("usuarios")
    r = cliente.patch(
        f"/chamados/{cid}/atribuir", headers=h, json={"tecnico_id": contas["carla"]["id"]},
    )
    assert r.status_code == 503
    assert "Usuários indisponível" in r.json()["detail"]
    indisponiveis.remove("usuarios")
    assert cliente.get(f"/chamados/{cid}", headers=h).json()["status"] == "aberto"


def test_conta_desativada_perde_acesso_antes_de_o_token_expirar(cliente, contas, sessao):
    ana = contas["ana"]
    with sessao() as db:
        db.get(Usuario, ana["id"]).ativo = False
        db.commit()
    for rota in ("/usuarios", "/ativos", "/chamados"):
        assert cliente.get(rota, headers=ana["headers"]).status_code == 401
