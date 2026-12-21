"""API quản lý nội dung (cần đăng nhập): thêm, sửa, xoá, đổi thứ tự."""
import json

from flask import Blueprint, jsonify, request

from ..auth import login_required
from ..db import run
from ..validate import validate_info, validate_item
from .portfolio import load_content

bp = Blueprint("admin_content", __name__, url_prefix="/api/admin")


def _body():
    return request.get_json(silent=True)


def _clean(data, drop: tuple[str, ...]):
    """Bỏ các khoá do server tự thêm khi trả về (id, hasPhoto) trước khi lưu lại."""
    return {k: v for k, v in data.items() if k not in drop} if isinstance(data, dict) else data


def _errors(errors: list[str]):
    return jsonify(errors=errors), 400


def _item(item_id: int):
    return run("SELECT id, kind, position FROM items WHERE id = %s", (item_id,), fetch="one")


@bp.get("/content")
@login_required
def content():
    return jsonify(load_content())


@bp.put("/info")
@login_required
def put_info():
    data = _clean(_body(), ("hasPhoto",))
    errors = validate_info(data)
    if errors:
        return _errors(errors)
    run("INSERT INTO site_info (id, data) VALUES (1, %s::jsonb) "
        "ON CONFLICT (id) DO UPDATE SET data = EXCLUDED.data", (json.dumps(data),), fetch="none")
    return jsonify(ok=True)


@bp.post("/items/<kind>")
@login_required
def add_item(kind):
    data = _clean(_body(), ("id",))
    errors = validate_item(kind, data)
    if errors:
        return _errors(errors)
    row = run("INSERT INTO items (kind, position, data) "
              "VALUES (%s, (SELECT COALESCE(MAX(position), -1) + 1 FROM items WHERE kind = %s), %s::jsonb) "
              "RETURNING id", (kind, kind, json.dumps(data)), fetch="one")
    return jsonify(id=row["id"])


@bp.put("/items/<int:item_id>")
@login_required
def update_item(item_id):
    item = _item(item_id)
    if not item:
        return jsonify(error="not_found"), 404
    data = _clean(_body(), ("id",))
    errors = validate_item(item["kind"], data)
    if errors:
        return _errors(errors)
    run("UPDATE items SET data = %s::jsonb WHERE id = %s", (json.dumps(data), item_id), fetch="none")
    return jsonify(ok=True)


@bp.delete("/items/<int:item_id>")
@login_required
def delete_item(item_id):
    item = _item(item_id)
    if not item:
        return jsonify(error="not_found"), 404
    run("DELETE FROM items WHERE id = %s", (item_id,), fetch="none")
    # đánh lại thứ tự liền mạch 0..n-1 trong cùng loại
    run("UPDATE items SET position = s.rn - 1 FROM ("
        " SELECT id, row_number() OVER (ORDER BY position) AS rn FROM items WHERE kind = %s) s "
        "WHERE items.id = s.id", (item["kind"],), fetch="none")
    return jsonify(ok=True)


@bp.post("/items/<int:item_id>/move")
@login_required
def move_item(item_id):
    item = _item(item_id)
    if not item:
        return jsonify(error="not_found"), 404
    direction = (_body() or {}).get("direction")
    if direction not in ("up", "down"):
        return _errors(["direction phải là up hoặc down"])
    cmp, order = ("<", "DESC") if direction == "up" else (">", "ASC")
    neighbour = run(f"SELECT id, position FROM items WHERE kind = %s AND position {cmp} %s "
                    f"ORDER BY position {order} LIMIT 1", (item["kind"], item["position"]), fetch="one")
    if neighbour:  # ở biên (đầu/cuối) thì không đổi gì
        run("UPDATE items SET position = CASE id WHEN %s THEN %s WHEN %s THEN %s END WHERE id IN (%s, %s)",
            (item_id, neighbour["position"], neighbour["id"], item["position"], item_id, neighbour["id"]),
            fetch="none")
    return jsonify(ok=True)
