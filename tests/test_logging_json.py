import json
import logging

from logging_config import JsonFormatter, configurar_logging


def test_formatter_gera_json_valido_com_campos_basicos():
    registro = logging.LogRecord(
        "meu.logger", logging.WARNING, __file__, 1, "Falha para %s", ("maria",), None
    )
    saida = json.loads(JsonFormatter().format(registro))

    assert saida["level"] == "WARNING"
    assert saida["logger"] == "meu.logger"
    assert saida["message"] == "Falha para maria"
    assert "timestamp" in saida


def test_formatter_inclui_extras_e_excecao():
    try:
        raise ValueError("boom")
    except ValueError:
        import sys

        registro = logging.LogRecord(
            "x", logging.ERROR, __file__, 1, "erro", (), sys.exc_info()
        )
    registro.tenant_id = "t1"
    saida = json.loads(JsonFormatter().format(registro))

    assert saida["tenant_id"] == "t1"
    assert "ValueError: boom" in saida["exception"]


def test_configurar_logging_e_idempotente():
    configurar_logging()
    configurar_logging()
    marcados = [
        h for h in logging.getLogger().handlers if getattr(h, "_json_handler", False)
    ]
    assert len(marcados) == 1
