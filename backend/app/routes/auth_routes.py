"""Đăng nhập / đăng xuất / hỏi trạng thái đăng nhập."""
from flask import Blueprint, jsonify, request, session

from ..auth import check_password, throttle

bp = Blueprint("auth", __name__)


def client_ip() -> str:
    # nginx đặt X-Real-IP; backend không mở cổng ra ngoài nên không giả mạo được từ internet
    return request.headers.get("X-Real-IP") or request.remote_addr or "?"


@bp.post("/api/login")
def login():
    ip = client_ip()
    if throttle.is_blocked(ip):
        return jsonify(error="too_many_attempts"), 429
    password = (request.get_json(silent=True) or {}).get("password", "")
    if not isinstance(password, str) or not check_password(password):
        throttle.record_failure(ip)
        return jsonify(error="wrong_password"), 401
    throttle.clear(ip)
    session.clear()
    session["admin"] = True
    session.permanent = True
    return jsonify(ok=True)


@bp.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@bp.get("/api/me")
def me():
    return jsonify(admin=bool(session.get("admin")))
