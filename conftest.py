import os

import pytest

_url = os.environ.get("TEST_DB_URL")
if not _url:
    pytest.exit("Defina TEST_DB_URL (banco de testes PostgreSQL).", returncode=2)
os.environ["APP_DB_URL"] = _url

import database  # noqa: E402


@pytest.fixture(autouse=True)
def banco_limpo():
    database.inicializar_banco()
    with database.conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE pesagens, usuarios_api RESTART IDENTITY")
    yield
