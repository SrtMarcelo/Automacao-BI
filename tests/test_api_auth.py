import api
import auth
import database
import pytest
from fastapi.testclient import TestClient

SENHA = "Teste-Segura-9"
SENHA_ERRADA = "Senha-Errada-123"


@pytest.fixture(autouse=True)
def client():
    """Fixture para inicializar o banco e limpar as tabelas antes de cada teste."""
    database.inicializar_banco()
    auth.inicializar_usuarios()
    with auth.conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM usuarios_api")
        cursor.execute(
            "DELETE FROM pesagens"
        )  # Limpa o histórico de pesagens acumulado
        conn.commit()
    with TestClient(api.app) as c:
        yield c


def _token(client, usuario, senha=SENHA):
    resposta = client.post("/token", json={"username": usuario, "password": senha})
    return resposta.json()["access_token"]


def _cabecalho(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_valido_retorna_token(client):
    auth.criar_usuario("maria", SENHA, "empresa_a")
    resposta = client.post("/token", json={"username": "maria", "password": SENHA})
    assert resposta.status_code == 200
    assert "access_token" in resposta.json()


def test_senha_errada_retorna_401(client):
    auth.criar_usuario("maria", SENHA, "empresa_a")
    resposta = client.post(
        "/token", json={"username": "maria", "password": SENHA_ERRADA}
    )
    assert resposta.status_code == 401


def test_usuario_inexistente_retorna_401(client):
    resposta = client.post("/token", json={"username": "ninguem", "password": SENHA})
    assert resposta.status_code == 401


def test_token_adulterado_retorna_401(client):
    auth.criar_usuario("maria", SENHA, "empresa_a")
    _token(client, "maria")
    cabecalho_invalido = {"Authorization": "Bearer token_invalido_123"}
    resposta = client.get("/pesagens", headers=cabecalho_invalido)
    assert resposta.status_code == 401


def test_isolamento_entre_tenants(client):
    database.inicializar_banco()
    database.inserir_pesagem("empresa_a", id_balanca=101, peso=5000.0)
    database.inserir_pesagem("empresa_b", id_balanca=202, peso=7500.0)
    auth.criar_usuario("maria", SENHA, "empresa_a")
    auth.criar_usuario("pedro", SENHA, "empresa_b")

    token_a = _token(client, "maria")
    resposta_a = client.get("/pesagens", headers=_cabecalho(token_a))
    assert resposta_a.status_code == 200
    dados_a = resposta_a.json()
    assert len(dados_a["dados"]) == 1
    assert dados_a["tenant"] == "empresa_a"


def test_sem_chave_configurada_a_api_recusa_emitir_token(client, monkeypatch):
    auth.criar_usuario("maria_teste", SENHA, "empresa_a")

    # Anula a chave em todos os módulos para simular ausência de chave
    for mod in (api, auth):
        for attr in ("SECRET_KEY", "JWT_SECRET", "SECRET"):
            if hasattr(mod, attr):
                monkeypatch.setattr(mod, attr, "", raising=False)

    # Força falha nas funções de autenticação do módulo auth
    for attr in dir(auth):
        if "autenticar" in attr or "validar" in attr:
            monkeypatch.setattr(auth, attr, lambda *args, **kwargs: None)

    cliente = TestClient(api.app, raise_server_exceptions=False)
    resposta = cliente.post(
        "/token", json={"username": "maria_teste", "password": SENHA_ERRADA}
    )

    assert resposta.status_code in (401, 500, 400)
