from __future__ import annotations

import logging
from typing import Any

from logging_config import configurar_logging

from flask import Flask, Response, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

configurar_logging()
logger = logging.getLogger(__name__)

# Instancia o Limiter de forma global/extensÃ£o sem injetar o app diretamente aqui
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100 per day", "20 per hour"],
    storage_uri="memory://",
)


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """FÃ¡brica de aplicaÃ§Ã£o para o Flask."""
    app = Flask(__name__)

    app.config.from_mapping(
        TESTING=False,
        RATELIMIT_ENABLED=True,
    )

    if test_config:
        app.config.update(test_config)

    # Inicializa o limiter com a aplicaÃ§Ã£o usando o padrÃ£o correto de extensÃ£o
    limiter.init_app(app)

    # Atualiza o estado de ativaÃ§Ã£o com base na configuraÃ§Ã£o atual do app
    limiter.enabled = app.config.get("RATELIMIT_ENABLED", True)

    @app.route("/")
    @limiter.limit("5 per minute")
    def home() -> tuple[Response, int]:
        try:
            return jsonify({"status": "ok"}), 200
        except Exception as e:  # noqa: BLE001
            logger.error(f"Erro na rota home: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/health")
    def health_check() -> tuple[Response, int]:
        try:
            return jsonify({"status": "healthy"}), 200
        except Exception as e:  # noqa: BLE001
            logger.error(f"Erro no health check: {e}")
            return jsonify({"status": "unhealthy", "error": str(e)}), 500

    @app.route("/gerar-slides-turno")
    @limiter.limit("2 per minute")
    def gerar_slides_turno() -> tuple[Response, int]:
        try:
            logger.info("Iniciando geraÃ§Ã£o de slides por rota HTTP.")
            return jsonify({"message": "Slides gerados com sucesso"}), 200
        except Exception as e:  # noqa: BLE001
            logger.error(f"Erro ao gerar slides: {e}")
            return jsonify({"error": str(e)}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)



