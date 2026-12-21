"""Fixture dùng chung cho mọi test. Test chạy trên database `portfolio_test`."""
import os
import pathlib

import psycopg
import pytest

from app import create_app

TEST_URL = os.environ.get("TEST_DATABASE_URL", "postgresql://portfolio:portfolio@db:5432/portfolio_test")
SCHEMA = pathlib.Path(os.environ.get("SCHEMA_PATH", "/database/schema.sql"))


@pytest.fixture(scope="session", autouse=True)
def _schema():
    with psycopg.connect(TEST_URL, autocommit=True) as conn:
        conn.execute(SCHEMA.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def _reset_throttle():
    from app.auth import throttle
    throttle.reset()


@pytest.fixture
def clean_db():
    with psycopg.connect(TEST_URL, autocommit=True) as conn:
        conn.execute("TRUNCATE items, site_info, applications, application_status_history, cv_files RESTART IDENTITY CASCADE")


@pytest.fixture
def make_app(tmp_path, clean_db):
    """Tạo app với cấu hình test; truyền thêm cấu hình để ghi đè."""
    def _make(**overrides):
        cfg = {
            "TESTING": True,
            "DATABASE_URL": TEST_URL,
            "SECRET_KEY": "test-secret",
            "ADMIN_PASSWORD_HASH": "",
            "UPLOAD_DIR": str(tmp_path / "uploads"),
        }
        cfg.update(overrides)
        return create_app(cfg)
    return _make


@pytest.fixture
def app(make_app):
    return make_app()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_client(make_app):
    """Client đã đăng nhập với mật khẩu "mat-khau-thu"."""
    from werkzeug.security import generate_password_hash
    c = make_app(ADMIN_PASSWORD_HASH=generate_password_hash("mat-khau-thu")).test_client()
    assert c.post("/api/login", json={"password": "mat-khau-thu"}).status_code == 200
    return c
