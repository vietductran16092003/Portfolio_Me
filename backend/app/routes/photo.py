"""Ảnh chân dung: xem công khai, tải lên/xoá (cần đăng nhập)."""
import os

from flask import Blueprint, jsonify, request, send_file

from ..auth import login_required
from ..storage import photo_path

bp = Blueprint("photo", __name__)

MAX_BYTES = 2 * 1024 * 1024


def sniff_mime(data: bytes) -> str | None:
    """Nhận diện loại ảnh bằng vài byte đầu của nội dung (không tin tên file hay đuôi)."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@bp.get("/api/photo")
def get_photo():
    path = photo_path()
    if not path.exists():
        return jsonify(error="not_found"), 404
    mime = sniff_mime(path.read_bytes()[:12]) or "application/octet-stream"
    return send_file(path, mimetype=mime, max_age=0)


@bp.post("/api/admin/photo")
@login_required
def upload_photo():
    file = request.files.get("file")
    if file is None:
        return jsonify(errors=["Chưa chọn file ảnh"]), 400
    data = file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return jsonify(errors=["Ảnh quá lớn (tối đa 2 MB)"]), 400
    if sniff_mime(data) is None:
        return jsonify(errors=["Chỉ nhận ảnh JPG, PNG hoặc WebP"]), 400
    path = photo_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)  # thay nguyên khối: lỗi giữa chừng không làm hỏng ảnh cũ
    return jsonify(ok=True)


@bp.delete("/api/admin/photo")
@login_required
def delete_photo():
    photo_path().unlink(missing_ok=True)
    return jsonify(ok=True)
