"""
Flask application factory for IntelDrop.

Owner: Hamiz Ahmed Khan (Backend Infrastructure Engineer).

Using the application-factory pattern keeps configuration explicit and makes
the app easy to instantiate inside tests with a temporary database.
"""
from __future__ import annotations

import os

from flask import Flask

from app import database
from app.routes import api, main


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")

    # --- configuration ---------------------------------------------------- #
    app.config.update(
        DATABASE_PATH=os.environ.get(
            "INTELDROP_DB",
            os.path.join(app.instance_path, "inteldrop.sqlite3"),
        ),
        GROQ_API_KEY=os.environ.get("GROQ_API_KEY", ""),
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        JSON_SORT_KEYS=False,
    )
    if config_overrides:
        app.config.update(config_overrides)

    # --- wiring ----------------------------------------------------------- #
    database.register(app)
    app.register_blueprint(main.bp)
    app.register_blueprint(api.bp)

    # Ensure the schema exists on startup so a fresh clone "just works".
    with app.app_context():
        database.init_db()

    return app
