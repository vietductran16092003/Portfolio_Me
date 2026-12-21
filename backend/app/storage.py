"""Đường dẫn file do chủ trang tải lên (nằm trong volume uploads)."""
import pathlib

from flask import current_app


def photo_path() -> pathlib.Path:
    return pathlib.Path(current_app.config["UPLOAD_DIR"]) / "photo.jpg"


def cv_dir() -> pathlib.Path:
    return pathlib.Path(current_app.config["UPLOAD_DIR"]) / "cv"
