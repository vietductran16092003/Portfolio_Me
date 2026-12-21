from datetime import timedelta

from flask import Flask, jsonify, request

from .config import load_config


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(load_config())
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",  # chống CSRF: cookie không gửi kèm request từ trang khác
        PERMANENT_SESSION_LIFETIME=timedelta(days=7),
        MAX_CONTENT_LENGTH=3 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    @app.before_request
    def require_json_body():
        # POST/PUT phải là JSON (riêng tải ảnh dùng multipart)
        if request.method in ("POST", "PUT") and not (
            request.is_json or request.path == "/api/admin/photo"
        ):
            return jsonify(error="unsupported_media_type"), 415

    @app.get("/api/health")
    def health():
        return jsonify(ok=True)

    from .routes import admin_content, auth_routes, photo, portfolio
    app.register_blueprint(portfolio.bp)
    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(admin_content.bp)
    app.register_blueprint(photo.bp)

    return app
