"""Aplicação Flask do Estoque Fácil (factory pattern)."""

import os

from flask import Flask

from .observability import configure_logging, init_metrics
from .routes import bp

VERSION = os.environ.get("APP_VERSION", "dev")


def create_app() -> Flask:
    app = Flask(__name__)
    configure_logging()
    init_metrics(app)
    app.register_blueprint(bp)
    return app
