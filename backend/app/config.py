"""Đọc cấu hình từ biến môi trường (xem .env.example)."""
import os


def load_config() -> dict:
    return {
        "DATABASE_URL": os.environ.get("DATABASE_URL", "postgresql://portfolio:portfolio@db:5432/portfolio"),
        "SECRET_KEY": os.environ.get("SECRET_KEY", ""),
        "ADMIN_PASSWORD_HASH": os.environ.get("ADMIN_PASSWORD_HASH", ""),
        "UPLOAD_DIR": os.environ.get("UPLOAD_DIR", "/data/uploads"),
    }
