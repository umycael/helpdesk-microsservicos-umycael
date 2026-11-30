from contextlib import ExitStack
from secrets import token_urlsafe

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import api, config, consulta_http, tokens
from servicos.chamados import main as chamados
from servicos.gateway import main as gateway
from servicos.inventario import main as inventario
from servicos.usuarios import main as usuarios
from servicos.usuarios.auth import limite
from servicos.usuarios.esquemas import UsuarioCriar
from servicos.usuarios.servico import criar

SENHA = "Senha123"
SERVICOS = {"usuarios": usuarios, "inventario": inventario, "chamados": chamados}


@pytest.fixture
def bancos(monkeypatch):
    monkeypatch.setenv("DADOS_EXEMPLO", "0")
    segredo = token_urlsafe(48)
    for modulo in (api, config, tokens):
        monkeypatch.setattr(modulo, "JWT_SEGREDO", segredo)
    limite.limpar_tudo()

    sessoes = {}
    motores = []
    for nome, modulo in SERVICOS.items():
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        motores.append(engine)
        sessao = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        monkeypatch.setattr(modulo.banco, "engine", engine)
        monkeypatch.setattr(modulo.banco, "sessao", sessao)
        sessoes[nome] = sessao

    yield sessoes
    for engine in motores:
        engine.dispose()


@pytest.fixture
def sessao(bancos):
    return bancos["usuarios"]


@pytest.fixture
def rede(bancos, monkeypatch):
    indisponiveis = set()
    with ExitStack() as stack:
        apps = {nome: stack.enter_context(TestClient(modulo.app)) for nome, modulo in SERVICOS.items()}

        def enviar(request):
            nome = request.url.host
            if nome in indisponiveis:
                raise httpx.ConnectError("Serviço desligado", request=request)
            resposta = apps[nome].request(
                request.method, request.url.raw_path.decode(),
                headers=request.headers, content=request.content,
            )
            return httpx.Response(resposta.status_code, headers=resposta.headers, content=resposta.content)

        def consultar(url, **kwargs):
            return enviar(httpx.Request("GET", url, headers=kwargs["headers"]))

        monkeypatch.setattr(consulta_http.httpx, "get", consultar)
        yield apps, indisponiveis, httpx.MockTransport(enviar)


@pytest.fixture
def cliente(rede):
    _, _, transporte = rede
    with TestClient(gateway.app) as cliente:
        with cliente.portal.wrap_async_context_manager(httpx.AsyncClient(transport=transporte)) as http:
            gateway.app.state.cliente = http
            yield cliente


@pytest.fixture
def contas(sessao, cliente):
    """Cria um admin, dois solicitantes e um técnico."""
    with sessao() as db:
        for nome, email, perfil in [
            ("Admin", "admin@x.com", "admin"), ("Ana", "ana@x.com", "solicitante"),
            ("Bia", "bia@x.com", "solicitante"), ("Carla", "carla@x.com", "tecnico"),
        ]:
            criar(db, UsuarioCriar(nome=nome, email=email, perfil=perfil, senha=SENHA))

    resultado = {}
    for apelido in ("admin", "ana", "bia", "carla"):
        r = cliente.post("/auth/login", json={"email": f"{apelido}@x.com", "senha": SENHA}).json()
        resultado[apelido] = {
            "headers": {"Authorization": f"Bearer {r['access_token']}"}, "id": r["usuario"]["id"],
        }
    return resultado


@pytest.fixture
def ativo(cliente, contas):
    return cliente.post(
        "/ativos", headers=contas["carla"]["headers"],
        json={"patrimonio": "PAT-1", "tipo": "computador", "descricao": "Desktop", "setor": "TI"},
    ).json()
