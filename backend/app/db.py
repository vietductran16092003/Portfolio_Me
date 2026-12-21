"""Truy cập PostgreSQL bằng SQL thuần. Mọi truy vấn đi qua hàm run()."""
import contextlib
import os

import psycopg
from flask import current_app, has_app_context
from psycopg.rows import dict_row


def _url() -> str:
    if has_app_context():
        return current_app.config["DATABASE_URL"]
    return os.environ["DATABASE_URL"]  # dùng cho script chạy ngoài Flask (seed.py)


def run(sql: str, params: tuple | dict = (), fetch: str = "all"):
    """Chạy một câu SQL rồi commit.

    fetch="all"  -> list[dict]
    fetch="one"  -> dict hoặc None
    fetch="none" -> None (cho INSERT/UPDATE/DELETE không cần kết quả)
    """
    with psycopg.connect(_url(), row_factory=dict_row) as conn:
        cur = conn.execute(sql, params)
        if fetch == "none":
            return None
        return cur.fetchone() if fetch == "one" else cur.fetchall()


@contextlib.contextmanager
def transaction():
    """Một kết nối, một giao dịch: nhiều câu SQL cùng thành công hoặc cùng bị huỷ.

    with transaction() as conn:
        conn.execute("...", params).fetchone()
    """
    with psycopg.connect(_url(), row_factory=dict_row) as conn:  # thoát bình thường = commit, có lỗi = rollback
        yield conn
