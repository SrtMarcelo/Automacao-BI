from fastapi.testclient import TestClient

import api


def test_metricas_registram_rotas_da_api():
    client = TestClient(api.app)
    assert client.get("/pesagens").status_code == 401

    texto = client.get("/metrics").text

    assert "api_http_requests_total" in texto
    assert 'route="/pesagens"' in texto
    assert 'status_code="401"' in texto
