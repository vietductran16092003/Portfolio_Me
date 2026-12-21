"""API công khai: trả toàn bộ nội dung portfolio theo ngôn ngữ."""
from flask import Blueprint, jsonify, request

from ..db import run
from ..i18n import localize
from ..storage import photo_path

bp = Blueprint("portfolio", __name__)

# kind trong DB -> tên nhóm trong JSON trả về
GROUPS = {
    "direction": "directions",
    "intern_project": "intern_projects",
    "project": "projects",
    "experience": "experience",
    "education": "education",
}


def load_content() -> dict:
    """Nội dung THÔ (đủ hai ngôn ngữ), dùng cho cả API công khai và trang quản lý."""
    row = run("SELECT data FROM site_info WHERE id = 1", fetch="one")
    info = dict(row["data"]) if row else {}
    info["hasPhoto"] = photo_path().exists()
    content = {"info": info, **{name: [] for name in GROUPS.values()}}
    for r in run("SELECT id, kind, data FROM items ORDER BY kind, position"):
        content[GROUPS[r["kind"]]].append({"id": r["id"], **r["data"]})
    return content


@bp.get("/api/portfolio")
def portfolio():
    lang = request.args.get("lang", "vi")
    return jsonify(localize(load_content(), lang))
