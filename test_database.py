import gc
import os

import pytest

from database import buscar_pesagens_por_tenant, inicializar_banco, inserir_pesagem


@pytest.fixture(autouse=True)
def gerenciar_banco_teste():
    db_file = "industrial_saas.db"
    gc.collect()
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except PermissionError:
            pass
    yield
    gc.collect()
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except PermissionError:
            pass


def test_inicializar_banco():
    inicializar_banco()
    assert os.path.exists("industrial_saas.db")


def test_inserir_e_buscar_pesagem():
    inicializar_banco()

    inserir_pesagem("empresa_a", id_balanca=101, peso=5000.0)
    inserir_pesagem("empresa_b", id_balanca=202, peso=7500.0)

    resultados_a = buscar_pesagens_por_tenant("empresa_a")
    assert len(resultados_a) == 1
    assert int(resultados_a[0][1]) == 101
    assert float(resultados_a[0][2]) == 5000.0

    resultados_b = buscar_pesagens_por_tenant("empresa_b")
    assert len(resultados_b) == 1
    assert int(resultados_b[0][1]) == 202
    assert float(resultados_b[0][2]) == 7500.0


def test_buscar_pesagens_tenant_inexistente():
    inicializar_banco()
    inserir_pesagem("empresa_a", id_balanca=101, peso=5000.0)

    resultados = buscar_pesagens_por_tenant("empresa_sem_dados")
    assert resultados == []
