import auth
import database
import pytest

SENHA_TESTE = "Teste-Segura-9"


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "auth_teste.db"))


def test_credenciais_validas_retornam_dados_do_usuario():
    auth.criar_usuario("Maria", SENHA_TESTE, "empresa_a", "analista")
    resultado = auth.verificar_credenciais("maria", SENHA_TESTE)
    assert resultado == {
        "usuario": "maria",
        "tenant_id": "empresa_a",
        "perfil": "analista",
    }


def test_senha_errada_retorna_none():
    auth.criar_usuario("joao", SENHA_TESTE, "empresa_a")
    assert auth.verificar_credenciais("joao", "outra-senha-123") is None


def test_usuario_inexistente_retorna_none():
    assert auth.verificar_credenciais("ninguem", SENHA_TESTE) is None


def test_usuario_duplicado_levanta_erro():
    auth.criar_usuario("ana", SENHA_TESTE, "empresa_a")
    with pytest.raises(ValueError, match="já cadastrado"):
        auth.criar_usuario("ANA", SENHA_TESTE, "empresa_b")


@pytest.mark.parametrize(
    ("senha", "perfil"),
    [("curta", "operador"), ("a" * 80, "operador"), (SENHA_TESTE, "superuser")],
)
def test_dados_invalidos_levantam_erro(senha, perfil):
    with pytest.raises(ValueError):
        auth.criar_usuario("carlos", senha, "empresa_a", perfil)


def test_credenciais_vazias_retornam_none():
    assert auth.verificar_credenciais("", "") is None
    assert auth.verificar_credenciais(None, None) is None
