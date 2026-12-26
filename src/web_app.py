from __future__ import annotations

from pathlib import Path

from flask import Flask

from src.blockchain import HealthcareBlockchain
from src.offchain_store import OffChainStore
from src.routes.api import api_bp
from src.routes.auth import auth_bp
from src.routes.pages import pages_bp

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app(data_dir: str | Path | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    app.secret_key = "g2-p6-local-demo-session-key"

    storage_root = Path(data_dir) if data_dir else BASE_DIR / "data"
    app.extensions["offchain_store"] = OffChainStore(storage_root / "offchain")
    app.extensions["blockchain"] = HealthcareBlockchain(storage_root / "blockchain.json")

    app.register_blueprint(auth_bp)
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    return app
