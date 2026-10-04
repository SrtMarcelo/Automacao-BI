from __future__ import annotations

import json
import logging
import os
import sys
from datetime import UTC, datetime

# Atributos padrão do LogRecord: tudo que não estiver aqui veio de `extra=`
_PADRAO = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}

# Campos que só atrapalham em log estruturado (o uvicorn manda a versão com cores ANSI)
_IGNORADOS = {"color_message"}


class JsonFormatter(logging.Formatter):
    """Uma linha JSON por registro, pronta para Loki, ELK, CloudWatch etc."""

    def format(self, record: logging.LogRecord) -> str:
        dados = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            dados["exception"] = self.formatException(record.exc_info)
        for chave, valor in vars(record).items():
            if (
                chave not in _PADRAO
                and chave not in _IGNORADOS
                and not chave.startswith("_")
            ):
                dados[chave] = valor
        return json.dumps(dados, ensure_ascii=False, default=str)


class _StderrHandler(logging.StreamHandler):
    """Resolve sys.stderr a cada escrita (evita stream fechado sob pytest)."""

    def __init__(self) -> None:
        logging.Handler.__init__(self)

    @property
    def stream(self):
        return sys.stderr


_MARCA = "_json_handler"


def configurar_logging(nivel: str | None = None) -> None:
    """Troca os handlers de texto do root por um único handler JSON (idempotente)."""
    root = logging.getLogger()
    root.setLevel((nivel or os.getenv("LOG_LEVEL", "INFO")).upper())

    # Remove só StreamHandlers puros (os de basicConfig); preserva os do pytest
    for h in list(root.handlers):
        if type(h) is logging.StreamHandler or getattr(h, _MARCA, False):
            root.removeHandler(h)

    handler = _StderrHandler()
    handler.setFormatter(JsonFormatter())
    setattr(handler, _MARCA, True)
    root.addHandler(handler)

    # O uvicorn instala handlers próprios de texto; faz eles passarem pelo root
    for nome in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(nome)
        lg.handlers.clear()
        lg.propagate = True
