from datetime import datetime, timedelta, timezone

import api
import auth
import database
import pytest
from fastapi.testclient import TestClient
from jose import jwt

SENHA = "Teste-Segura-9"
SENHA_ERRADA = "errada-123"  # pragma: allowlist secret
CHAVE_TESTE = "chave-de-teste-somente-para-ci"  # pragma: allowlist secret


@pytest.fixture(autouse=True)
def ambiente(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "api_teste.db"))
    monkeypatch.setenv("JWT_SECRET_KEY", CHAVE_TESTE)
    api.limiter.reset()


@pytest.fixture
def client():
    return TestClient(api.app)


def _token(client, usuario, senha=SENHA):
    resposta = client.post("/token", data={"username": usuario, "password": senha})
    return resposta.json()["access_token"]


def _cabecalho(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_valido_retorna_token(client):
    auth.criar_usuario("maria", SENHA, "empresa_a")
    resposta = client.post("/token", data={"username": "maria", "password": SENHA})
    assert resposta.status_code == 200
    assert resposta.json()["token_type"] == "bearer"
    assert resposta.json()["access_token"]


def test_senha_errada_retorna_401(client):
    auth.criar_usuario("maria", SENHA, "empresa_a")
    resposta = client.post(
        "/token", data={"username": "maria", "password": SENHA_ERRADA}
    )
    assert resposta.status_code == 401


def test_usuario_inexistente_retorna_401(client):
    resposta = client.post("/token", data={"username": "ninguem", "password": SENHA})
    assert resposta.status_code == 401


def test_pesagens_sem_token_retorna_401(client):
    assert client.get("/pesagens").status_code == 401


def test_token_adulterado_retorna_401(client):
    auth.criar_usuario("maria", SENHA, "empresa_a")
    token = _token(client, "maria")
    resposta = client.get("/pesagens", headers=_cabecalho(token + "x"))
    assert resposta.status_code == 401


def test_token_expirado_retorna_401(client):
    payload = {
        "sub": "maria",
        "tenant_id": "empresa_a",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
    }
    token = jwt.encode(payload, CHAVE_TESTE, algorithm="HS256")
    resposta = client.get("/pesagens", headers=_cabecalho(token))
    assert resposta.status_code == 401


def test_token_assinado_com_outra_chave_retorna_401(client):
    payload = {
        "sub": "maria",
        "tenant_id": "empresa_a",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    token = jwt.encode(payload, "outra-chave-qualquer", algorithm="HS256")
    resposta = client.get("/pesagens", headers=_cabecalho(token))
    assert resposta.status_code == 401


def test_isolamento_entre_tenants(client):
    database.inicializar_banco()
    database.inserir_pesagem("empresa_a", id_balanca=101, peso=5000.0)
    database.inserir_pesagem("empresa_b", id_balanca=202, peso=7500.0)
    auth.criar_usuario("maria", SENHA, "empresa_a")
    auth.criar_usuario("pedro", SENHA, "empresa_b")

    resposta_a = client.get("/pesagens", headers=_cabecalho(_token(client, "maria")))
    resposta_b = client.get("/pesagens", headers=_cabecalho(_token(client, "pedro")))

    assert resposta_a.json()["tenant"] == "empresa_a"
    assert resposta_a.json()["total_registros"] == 1
    assert resposta_a.json()["dados"][0][2] == 5000.0
    assert resposta_b.json()["tenant"] == "empresa_b"
    assert resposta_b.json()["dados"][0][2] == 7500.0


def test_sem_chave_configurada_a_api_recusa_emitir_token(monkeypatch):
    auth.criar_usuario("maria", SENHA, "empresa_a")
    monkeypatch.delenv("JWT_SECRET_KEY")
    cliente = TestClient(api.app, raise_server_exceptions=False)
    resposta = cliente.post("/token", data={"username": "maria", "password": SENHA})
    assert resposta.status_code == 500


def test_admin_acessa_lista_de_usuarios(client):
    auth.criar_usuario("chefe", SENHA, "empresa_a", perfil="admin")
    resposta = client.get("/usuarios", headers=_cabecalho(_token(client, "chefe")))
    assert resposta.status_code == 200
    usuarios = resposta.json()["usuarios"]
    assert any(u["usuario"] == "chefe" and u["perfil"] == "admin" for u in usuarios)


def test_operador_nao_acessa_lista_de_usuarios(client):
    auth.criar_usuario("joao", SENHA, "empresa_a", perfil="operador")
    resposta = client.get("/usuarios", headers=_cabecalho(_token(client, "joao")))
    assert resposta.status_code == 403


def test_analista_nao_acessa_lista_de_usuarios(client):
    auth.criar_usuario("ana", SENHA, "empresa_a", perfil="analista")
    resposta = client.get("/usuarios", headers=_cabecalho(_token(client, "ana")))
    assert resposta.status_code == 403
