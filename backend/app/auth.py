"""Đăng nhập chủ trang: kiểm tra mật khẩu, chặn thử sai nhiều lần, decorator bảo vệ route."""
import time
from functools import wraps

from flask import current_app, jsonify, session
from werkzeug.security import check_password_hash

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60


class Throttle:
    """Đếm số lần đăng nhập sai theo từng IP (trong bộ nhớ, mất khi khởi động lại)."""

    def __init__(self):
        self._fails: dict[str, list[float]] = {}

    def _recent(self, ip: str) -> list[float]:
        now = time.time()
        self._fails[ip] = [t for t in self._fails.get(ip, []) if now - t < WINDOW_SECONDS]
        return self._fails[ip]

    def is_blocked(self, ip: str) -> bool:
        return len(self._recent(ip)) >= MAX_FAILURES

    def record_failure(self, ip: str) -> None:
        self._recent(ip).append(time.time())

    def clear(self, ip: str) -> None:
        self._fails.pop(ip, None)

    def reset(self) -> None:
        self._fails.clear()


throttle = Throttle()


def check_password(password: str) -> bool:
    hashed = current_app.config.get("ADMIN_PASSWORD_HASH", "")
    if not hashed:  # chưa đặt mật khẩu thì không ai đăng nhập được
        return False
    return check_password_hash(hashed, password)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return jsonify(error="unauthorized"), 401
        return view(*args, **kwargs)
    return wrapper
