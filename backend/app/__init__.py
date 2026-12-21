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

    # Khoá ký cookie yếu hoặc còn là chữ mẫu trong .env.example thì ai đọc repo cũng giả được phiên đăng nhập
    key = app.config.get("SECRET_KEY", "")
    if not app.config.get("TESTING") and (len(key) < 32 or key.startswith("doi-thanh")):
        raise RuntimeError("SECRET_KEY trong .env phải là chuỗi ngẫu nhiên dài từ 32 ký tự trở lên (xem README)")

    @app.before_request
    def require_json_body():
        # POST/PUT phải là JSON (riêng tải ảnh và tải CV dùng multipart)
        if request.method in ("POST", "PUT") and not (
            request.is_json or request.path in ("/api/admin/photo", "/api/admin/cv")
        ):
            return jsonify(error="unsupported_media_type"), 415

    @app.get("/api/health")
    def health():
        return jsonify(ok=True)

    from .routes import admin_content, applications, auth_routes, cv, photo, portfolio
    app.register_blueprint(portfolio.bp)
    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(admin_content.bp)
    app.register_blueprint(photo.bp)
    app.register_blueprint(applications.bp)
    app.register_blueprint(cv.bp)

    return app
