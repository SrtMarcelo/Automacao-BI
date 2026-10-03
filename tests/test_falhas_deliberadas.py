import sqlite3
from unittest.mock import MagicMock

import api
import database
import disparo_automatico
import pandas as pd
import pytest
import requests
import responses
from fastapi.testclient import TestClient
from integracao_sap import SAPDataPipeline

SAP_URL = "https://sap.exemplo.com/odata/pesagens"
PESAGEM = {"chave_acesso": "35260100000000000000550010000000011000000011"}


@pytest.fixture
def sap_real(monkeypatch):
    """Sai do modo simulação e isola as métricas, para checar o que foi contado."""
    monkeypatch.setenv("SAP_API_URL", SAP_URL)
    erros = MagicMock()
    monkeypatch.setattr(disparo_automatico, "ERROS_CRITICOS", erros)
    monkeypatch.setattr(disparo_automatico, "TOTAL_PESAGENS", MagicMock())
    return erros


# ---------------------------------------------------------------- SAP falhando
# Chamada direta da task: o Celery relança a exceção original no lugar de reagendar.


@responses.activate
def test_sap_500_aciona_retry_sem_marcar_erro_critico(sap_real):
    responses.add(responses.POST, SAP_URL, status=500)

    with pytest.raises(requests.exceptions.HTTPError):
        disparo_automatico.enviar_pesagem_sap_async(PESAGEM)

    assert len(responses.calls) == 1
    sap_real.inc.assert_not_called()


@responses.activate
def test_sap_400_nao_tenta_de_novo_e_marca_erro_critico(sap_real):
    responses.add(responses.POST, SAP_URL, status=400)

    with pytest.raises(requests.exceptions.HTTPError):
        disparo_automatico.enviar_pesagem_sap_async(PESAGEM)

    assert len(responses.calls) == 1
    sap_real.inc.assert_called_once()


@responses.activate
def test_sap_429_e_tratado_como_falha_transitoria(sap_real):
    responses.add(responses.POST, SAP_URL, status=429)

    with pytest.raises(requests.exceptions.HTTPError):
        disparo_automatico.enviar_pesagem_sap_async(PESAGEM)

    sap_real.inc.assert_not_called()


@responses.activate
def test_sap_timeout_e_queda_de_conexao_sao_repetiveis(sap_real):
    for erro in (
        requests.exceptions.ConnectTimeout("timeout"),
        requests.exceptions.ConnectionError("rede caiu"),
    ):
        (
            responses.replace(responses.POST, SAP_URL, body=erro)
            if len(responses.registered())
            else responses.add(responses.POST, SAP_URL, body=erro)
        )

        with pytest.raises(type(erro)):
            disparo_automatico.enviar_pesagem_sap_async(PESAGEM)

    sap_real.inc.assert_not_called()


def test_politica_de_retry_configurada():
    assert disparo_automatico.enviar_pesagem_sap_async.max_retries == 5
    assert disparo_automatico.enviar_pesagem_sap_async.default_retry_delay == 60


# ------------------------------------------------- banco caindo no meio da transação


@pytest.fixture
def banco_temp(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "falha.db"))
    database.inicializar_banco()


def test_queda_no_meio_da_transacao_faz_rollback(banco_temp):
    with pytest.raises(RuntimeError):
        with database.conectar() as conn:
            conn.execute(
                "INSERT INTO pesagens (tenant_id, id_balanca, peso) VALUES (?, ?, ?)",
                ("t1", "B01", 100.0),
            )
            raise RuntimeError("queda simulada do banco")

    assert database.buscar_pesagens_por_tenant("t1") == []


def test_segunda_gravacao_invalida_desfaz_a_primeira(banco_temp):
    with pytest.raises(sqlite3.IntegrityError):
        with database.conectar() as conn:
            conn.execute(
                "INSERT INTO pesagens (tenant_id, id_balanca, peso) VALUES (?, ?, ?)",
                ("t1", "B01", 100.0),
            )
            conn.execute(
                "INSERT INTO pesagens (tenant_id, id_balanca, peso) VALUES (?, ?, ?)",
                ("t1", "B02", None),  # peso NOT NULL
            )

    assert database.buscar_pesagens_por_tenant("t1") == []


def test_carga_de_staging_e_atomica(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'stg.db').as_posix()}")
    pipeline = SAPDataPipeline()
    df = pd.DataFrame(
        [
            {
                "Centro": "3010",
                "Operacao": "Balança 01",
                "PesoLiquido": 1.0,
                "Material": "Cana",
                "Status": "Pendente",
            },
            {
                "Centro": "3010",
                "Operacao": ["valor", "invalido"],  # o SQLite não aceita lista
                "PesoLiquido": 2.0,
                "Material": "Cana",
                "Status": "Pendente",
            },
        ]
    )

    with pytest.raises(Exception):  # noqa: B017
        pipeline.load_to_staging(df)

    with pipeline.engine.connect() as conn:
        assert conn.execute(pipeline.staging_table.select()).fetchall() == []
    pipeline.engine.dispose()


# ------------------------------------------------------ API com falha interna


def test_falha_interna_vira_500_e_aparece_nas_metricas(monkeypatch):
    def banco_fora(_tenant_id):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(api, "consultar_dados_por_tenant", banco_fora)
    api.app.dependency_overrides[api.usuario_atual] = lambda: {
        "usuario": "u",
        "tenant_id": "t1",
        "perfil": "operador",
    }
    try:
        client = TestClient(api.app, raise_server_exceptions=False)
        assert client.get("/pesagens").status_code == 500
        texto = client.get("/metrics").text
    finally:
        api.app.dependency_overrides.clear()

    assert 'route="/pesagens",status_code="500"' in texto
