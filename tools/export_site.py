"""Xuất riêng trang portfolio công khai ra thư mục site/ (chỉ file tĩnh, để đưa lên Vercel).

    python tools/export_site.py                               # nội dung lấy từ database/seed_content.json
    python tools/export_site.py --from http://localhost:8080  # nội dung và ảnh lấy từ trang đang chạy

Thư mục site/ được tạo lại từ đầu mỗi lần: đừng sửa tay trong đó, hãy sửa ở frontend/ rồi xuất lại.
"""
import argparse
import importlib.util
import json
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Liệt kê từng file để trang quản lý, đăng nhập... không bao giờ lọt ra ngoài.
PUBLIC_FILES = ["index.html", "css/site.css", "js/i18n.js", "js/render.js", "js/theme.js", "js/ui.json"]
# kind trong seed -> tên nhóm mà render.js đọc (giống backend/app/routes/portfolio.py)
GROUPS = {"direction": "directions", "intern_project": "intern_projects", "project": "projects",
          "experience": "experience", "education": "education"}
PHOTO = ROOT / "frontend" / "photo.jpg"  # ảnh đại diện khi xuất không dùng --from
PHOTO_EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


def _from_seed(lang: str) -> dict:
    spec = importlib.util.spec_from_file_location("i18n", ROOT / "backend" / "app" / "i18n.py")
    i18n = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(i18n)
    seed = json.loads((ROOT / "database" / "seed_content.json").read_text(encoding="utf-8"))
    content = {"info": {**seed["info"], "hasPhoto": PHOTO.exists()}}
    content.update({name: seed["items"].get(kind, []) for kind, name in GROUPS.items()})
    return i18n.localize(content, lang)


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_bytes().decode("utf-8")
    if old not in text:
        raise SystemExit(f"Không tìm thấy {old!r} trong {path.name}, cần cập nhật tools/export_site.py")
    path.write_bytes(text.replace(old, new).encode("utf-8"))


def export(out: Path, fetch=None) -> None:
    """fetch(path) -> (bytes, content_type) của trang đang chạy; None thì dùng file seed."""
    shutil.rmtree(out, ignore_errors=True)
    for name in PUBLIC_FILES:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "frontend" / name, out / name)
    _replace(out / "index.html", '"/api/portfolio?lang=" + lang', '"/data/" + lang + ".json"')

    if (ROOT / "frontend" / "img").is_dir():  # ảnh chụp dự án
        shutil.copytree(ROOT / "frontend" / "img", out / "img")

    (out / "data").mkdir()
    has_photo = False
    for lang in ("vi", "en"):
        data = json.loads(fetch("/api/portfolio?lang=" + lang)[0]) if fetch else _from_seed(lang)
        has_photo = data["info"]["hasPhoto"]
        (out / "data" / f"{lang}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    photo_url = "/photo.jpg"
    if has_photo and not fetch:
        shutil.copyfile(PHOTO, out / "photo.jpg")
    elif has_photo:
        body, content_type = fetch("/api/photo")
        photo_url = "/photo." + PHOTO_EXT.get(content_type, "jpg")
        (out / photo_url[1:]).write_bytes(body)
    _replace(out / "js" / "render.js", '"/api/photo"', f'"{photo_url}"')


def _http(base: str):
    def fetch(path):
        with urllib.request.urlopen(base.rstrip("/") + path, timeout=15) as res:
            return res.read(), res.headers.get_content_type()
    return fetch


if __name__ == "__main__":
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="source", help="địa chỉ trang đang chạy, ví dụ http://localhost:8080")
    sys.stdout.reconfigure(encoding="utf-8")  # cửa sổ lệnh Windows mặc định không in được tiếng Việt
    args = parser.parse_args()
    export(ROOT / "site", _http(args.source) if args.source else None)
    print("Đã xuất vào", ROOT / "site")
