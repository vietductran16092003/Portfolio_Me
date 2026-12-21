"""Kho CV (chỉ chủ trang): tải lên, danh sách, sửa tên/ghi chú, xoá, tải về."""
import os
import pathlib
import uuid

from flask import Blueprint, jsonify, request, send_file

from ..auth import login_required
from ..cvfiles import safe_download_name, sniff_cv_kind, validate_cv_meta
from ..db import run
from ..storage import cv_dir

bp = Blueprint("cv", __name__, url_prefix="/api/admin/cv")

MAX_BYTES = 5 * 1024 * 1024
REQUEST_LIMIT = MAX_BYTES + 1024 * 1024  # chừa chỗ cho phần còn lại của form multipart
MIMETYPES = {"pdf": "application/pdf",
             "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
COLUMNS = "id, name, note, kind, size, uploaded_at"


def _serialize(row: dict) -> dict:
    return {**row, "uploaded_at": row["uploaded_at"].isoformat()}


def _errors(errors: list[str]):
    return jsonify(errors=errors), 400


def _get(cv_id: int):
    return run(f"SELECT {COLUMNS} FROM cv_files WHERE id = %s", (cv_id,), fetch="one")


@bp.get("")
@login_required
def list_cv():
    rows = run(f"SELECT {COLUMNS} FROM cv_files ORDER BY uploaded_at DESC, id DESC")
    return jsonify([_serialize(r) for r in rows])


@bp.post("")
@login_required
def upload_cv():
    request.max_content_length = REQUEST_LIMIT  # cấu hình chung chỉ cho 3 MB
    file = request.files.get("file")
    if file is None:
        return _errors(["Chưa chọn file CV"])
    data = file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return _errors(["CV quá lớn (tối đa 5 MB)"])
    kind = sniff_cv_kind(data)
    if kind is None:
        return _errors(["Chỉ nhận file PDF hoặc Word (.docx)"])
    meta = {"name": request.form.get("name") or pathlib.PurePath(file.filename or "").stem[:100] or "CV",
            "note": request.form.get("note", "")}
    errors = validate_cv_meta(meta, creating=True)
    if errors:
        return _errors(errors)

    stored_name = uuid.uuid4().hex  # tên file thật không bao giờ lấy từ dữ liệu người dùng gửi
    path = cv_dir() / stored_name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)  # ghi file trước, rồi mới ghi DB
    try:
        row = run("INSERT INTO cv_files (name, note, kind, size, stored_name) VALUES (%s, %s, %s, %s, %s) RETURNING id",
                  (meta["name"].strip(), meta["note"].strip(), kind, len(data), stored_name), fetch="one")
    except BaseException:
        path.unlink(missing_ok=True)  # DB lỗi thì không để file mồ côi
        raise
    return jsonify(id=row["id"])


@bp.put("/<int:cv_id>")
@login_required
def update_cv(cv_id):
    data = request.get_json(silent=True)
    errors = validate_cv_meta(data, creating=False)
    if errors:
        return _errors(errors)
    if not _get(cv_id):
        return jsonify(error="not_found"), 404
    for field in ("name", "note"):  # chỉ hai trường này sửa được; tên cột cố định, không lấy từ người dùng
        if field in data:
            run(f"UPDATE cv_files SET {field} = %s WHERE id = %s", (data[field].strip(), cv_id), fetch="none")
    return jsonify(_serialize(_get(cv_id)))


@bp.delete("/<int:cv_id>")
@login_required
def delete_cv(cv_id):
    row = run("DELETE FROM cv_files WHERE id = %s RETURNING stored_name", (cv_id,), fetch="one")
    if not row:
        return jsonify(error="not_found"), 404
    (cv_dir() / row["stored_name"]).unlink(missing_ok=True)  # xoá dòng DB trước, rồi mới xoá file
    return jsonify(ok=True)


@bp.get("/<int:cv_id>/download")
@login_required
def download_cv(cv_id):
    row = run("SELECT name, kind, stored_name FROM cv_files WHERE id = %s", (cv_id,), fetch="one")
    path = cv_dir() / row["stored_name"] if row else None
    if not row or not path.exists():
        return jsonify(error="not_found"), 404
    return send_file(path, mimetype=MIMETYPES[row["kind"]], as_attachment=True,
                     download_name=safe_download_name(row["name"], row["kind"]), max_age=0)
