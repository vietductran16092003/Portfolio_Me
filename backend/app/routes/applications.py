"""API theo dõi ứng tuyển (chỉ chủ trang): danh sách, thêm, sửa, xoá, đổi tình trạng, lịch sử."""
import datetime

import psycopg
from flask import Blueprint, jsonify, request

from ..auth import login_required
from ..dates import deadline_state, today_vn
from ..db import run, transaction
from ..statuses import DEFAULT_STATUS, STATUSES
from ..validate import clean_application, validate_application

bp = Blueprint("applications", __name__, url_prefix="/api/admin/applications")

COLUMNS = "id, title, company, link, posted_date, deadline, applied_date, status, notes, created_at, cv_file_id"
DATE_FIELDS = ("posted_date", "deadline", "applied_date")
SORTS = {
    # job không có hạn nộp nằm cuối
    "deadline": "deadline ASC NULLS LAST, created_at DESC, id DESC",
    "created": "created_at DESC, id DESC",
}


def _serialize(row: dict) -> dict:
    out = {k: (v.isoformat() if isinstance(v, (datetime.date, datetime.datetime)) else v) for k, v in row.items()}
    out["deadline_state"] = deadline_state(row["deadline"], row["status"], today_vn())
    return out


def _params(cleaned: dict) -> dict:
    """Đổi chuỗi ngày sang kiểu date để psycopg gửi đúng kiểu."""
    return {k: (datetime.date.fromisoformat(v) if k in DATE_FIELDS and v else v) for k, v in cleaned.items()}


def _apply_status(conn, application_id: int, old: str | None, new: str) -> None:
    """Đổi tình trạng, ghi một dòng lịch sử, và điền ngày nộp (nếu còn trống) khi chuyển sang Đã nộp.
    Dùng chung một kết nối `conn` nên cả ba việc cùng thành công hoặc cùng bị huỷ."""
    applied_date = today_vn() if new == "Đã nộp" else None
    conn.execute("UPDATE applications SET status = %s, applied_date = COALESCE(applied_date, %s) WHERE id = %s",
                 (new, applied_date, application_id))
    conn.execute("INSERT INTO application_status_history (application_id, old_status, new_status, source) "
                 "VALUES (%s, %s, %s, 'manual')", (application_id, old, new))


def _get(application_id: int):
    return run(f"SELECT {COLUMNS} FROM applications WHERE id = %s", (application_id,), fetch="one")


def _errors(errors: list[str]):
    return jsonify(errors=errors), 400


def _cv_exists(cv_id: int) -> bool:
    return run("SELECT 1 AS ok FROM cv_files WHERE id = %s", (cv_id,), fetch="one") is not None


def _check_cv(fields: dict):
    """Trả (lỗi 400) nếu job được gắn với một CV không tồn tại."""
    if fields.get("cv_file_id") is not None and not _cv_exists(fields["cv_file_id"]):
        return _errors(["CV không tồn tại"])
    return None


@bp.get("")
@login_required
def list_applications():
    status, sort = request.args.get("status"), request.args.get("sort", "deadline")
    if sort not in SORTS:
        return _errors(["sort phải là deadline hoặc created"])
    if status is not None and status not in STATUSES:
        return _errors(["Tình trạng không hợp lệ"])
    where, params = ("WHERE status = %s", (status,)) if status else ("", ())
    rows = run(f"SELECT {COLUMNS} FROM applications {where} ORDER BY {SORTS[sort]}", params)
    return jsonify([_serialize(r) for r in rows])


@bp.post("")
@login_required
def create_application():
    data = request.get_json(silent=True)
    errors = validate_application(data, creating=True)
    if errors:
        return _errors(errors)
    fields = _params(clean_application(data))
    status = fields.pop("status", DEFAULT_STATUS)
    bad_cv = _check_cv(fields)
    if bad_cv:
        return bad_cv
    columns = list(fields)
    try:
        with transaction() as conn:
            row = conn.execute(f"INSERT INTO applications ({', '.join(columns)}) "
                               f"VALUES ({', '.join('%(' + c + ')s' for c in columns)}) RETURNING id", fields).fetchone()
            _apply_status(conn, row["id"], None, status)
    except psycopg.errors.ForeignKeyViolation:  # CV vừa bị xoá ở nơi khác
        return _errors(["CV không tồn tại"])
    return jsonify(id=row["id"])


@bp.put("/<int:application_id>")
@login_required
def update_application(application_id):
    data = request.get_json(silent=True)
    if isinstance(data, dict):
        data = {k: v for k, v in data.items() if k != "status"}  # tình trạng chỉ đổi qua route /status
    errors = validate_application(data)
    if errors:
        return _errors(errors)
    if not _get(application_id):
        return jsonify(error="not_found"), 404
    fields = _params(clean_application(data))
    bad_cv = _check_cv(fields)
    if bad_cv:
        return bad_cv
    if fields:  # tên cột lấy từ danh sách cố định trong clean_application, không phải từ người dùng
        sets = ", ".join(f"{c} = %({c})s" for c in fields)
        try:
            run(f"UPDATE applications SET {sets} WHERE id = %(id)s", {**fields, "id": application_id}, fetch="none")
        except psycopg.errors.ForeignKeyViolation:
            return _errors(["CV không tồn tại"])
    return jsonify(_serialize(_get(application_id)))


@bp.delete("/<int:application_id>")
@login_required
def delete_application(application_id):
    if not run("DELETE FROM applications WHERE id = %s RETURNING id", (application_id,), fetch="one"):
        return jsonify(error="not_found"), 404
    return jsonify(ok=True)


@bp.post("/<int:application_id>/status")
@login_required
def change_status(application_id):
    data = request.get_json(silent=True)
    new = data.get("status") if isinstance(data, dict) else None
    if not isinstance(new, str) or new not in STATUSES:
        return _errors(["Tình trạng không hợp lệ"])
    with transaction() as conn:
        # khoá dòng này để hai lần bấm gần nhau không cùng đọc một tình trạng cũ
        current = conn.execute("SELECT status FROM applications WHERE id = %s FOR UPDATE", (application_id,)).fetchone()
        if not current:
            return jsonify(error="not_found"), 404
        if new != current["status"]:  # đặt lại đúng tình trạng hiện tại thì không ghi gì
            _apply_status(conn, application_id, current["status"], new)
    return jsonify(_serialize(_get(application_id)))


@bp.get("/<int:application_id>/history")
@login_required
def history(application_id):
    if not _get(application_id):
        return jsonify(error="not_found"), 404
    rows = run("SELECT old_status, new_status, changed_at, source FROM application_status_history "
               "WHERE application_id = %s ORDER BY changed_at DESC, id DESC", (application_id,))
    return jsonify([{**r, "changed_at": r["changed_at"].isoformat()} for r in rows])
