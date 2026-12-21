from flask import Flask, jsonify

from .config import load_config


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(load_config())
    if test_config:
        app.config.update(test_config)

    @app.get("/api/health")
    def health():
        return jsonify(ok=True)

    from .routes import portfolio
    app.register_blueprint(portfolio.bp)

    return app
