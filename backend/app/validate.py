"""Kiểm tra dữ liệu chủ trang gửi lên trước khi lưu. Trả về danh sách lỗi (rỗng = hợp lệ)."""
import datetime
import re
import json

from .statuses import STATUSES

KINDS = ("direction", "intern_project", "project", "experience", "education")
MAX_JSON_CHARS = 20000


def _has_text(cell) -> bool:
    """Ô song ngữ có ít nhất một ngôn ngữ không rỗng."""
    return isinstance(cell, dict) and any(isinstance(v, str) and v.strip() for v in cell.values())


def _check_links(value, errors: list[str]) -> None:
    """Mọi khoá tên "link" ở mọi cấp phải rỗng hoặc bắt đầu bằng http(s)://."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k == "link" and v not in ("", None):
                if not (isinstance(v, str) and v.startswith(("http://", "https://"))):
                    errors.append("Link phải bắt đầu bằng http:// hoặc https://")
            else:
                _check_links(v, errors)
    elif isinstance(value, list):
        for x in value:
            _check_links(x, errors)


def _base_errors(data) -> list[str]:
    if not isinstance(data, dict):
        return ["Dữ liệu phải là một đối tượng"]
    if len(json.dumps(data, ensure_ascii=False)) > MAX_JSON_CHARS:
        return ["Dữ liệu quá dài"]
    return []


def validate_item(kind: str, data) -> list[str]:
    if kind not in KINDS:
        return ["Loại mục không hợp lệ"]
    errors = _base_errors(data)
    if errors:
        return errors
    field = "text" if kind == "education" else "title"
    if not _has_text(data.get(field)):
        errors.append("Thiếu nội dung chính (cần ít nhất một ngôn ngữ)")
    if "featured" in data and not isinstance(data["featured"], bool):
        errors.append("featured phải là đúng/sai")
    _check_links(data, errors)
    return errors


def validate_info(data) -> list[str]:
    errors = _base_errors(data)
    if errors:
        return errors
    email = data.get("email", "")
    if email and "@" not in email:
        errors.append("Email không hợp lệ")
    phone = data.get("phone", "")
    if phone and not (isinstance(phone, str) and re.fullmatch(r"\+?[0-9 ]{8,20}", phone)):
        errors.append("Số điện thoại chỉ gồm chữ số, khoảng trắng và dấu + ở đầu")
    github = data.get("github", "")
    if github and not github.startswith("https://"):
        errors.append("Link GitHub phải bắt đầu bằng https://")
    return errors


# ---- Theo dõi ứng tuyển ----
APP_TEXT_LIMITS = {"title": 200, "company": 200, "link": 2000, "notes": 5000}
APP_DATE_FIELDS = ("posted_date", "deadline", "applied_date")


def _valid_date(value) -> bool:
    """None hoặc "" là để trống; còn lại phải là chuỗi YYYY-MM-DD của một ngày có thật."""
    if value is None or value == "":
        return True
    if not isinstance(value, str) or len(value) != 10:
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _storable(text: str) -> bool:
    """PostgreSQL không lưu được ký tự NUL, và ký tự surrogate lẻ không mã hoá được sang UTF-8."""
    if "\x00" in text:
        return False
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def validate_application(data, *, creating: bool = False) -> list[str]:
    """Kiểm tra dữ liệu một lần ứng tuyển. Luôn trả danh sách lỗi, không bao giờ ném ngoại lệ."""
    if not isinstance(data, dict):
        return ["Dữ liệu phải là một đối tượng"]
    errors: list[str] = []
    for field, limit in APP_TEXT_LIMITS.items():
        if field not in data:
            continue
        value = data[field]
        if not isinstance(value, str):
            errors.append(f"{field} phải là chữ")
        elif not _storable(value):
            errors.append(f"{field} chứa ký tự không hợp lệ")
        elif len(value.strip()) > limit:
            errors.append(f"{field} quá dài (tối đa {limit} ký tự)")
    title = data.get("title")
    if ("title" in data or creating) and not (isinstance(title, str) and title.strip()):
        errors.append("Tên job không được để trống")
    link = data.get("link")
    if isinstance(link, str) and link.strip() and not link.strip().startswith(("http://", "https://")):
        errors.append("Link phải bắt đầu bằng http:// hoặc https://")
    for field in APP_DATE_FIELDS:
        if field in data and not _valid_date(data[field]):
            errors.append(f"{field} phải là ngày dạng YYYY-MM-DD")
    if "status" in data and data["status"] not in STATUSES:
        errors.append("Tình trạng không hợp lệ")
    cv = data.get("cv_file_id")
    if cv not in (None, "") and not (isinstance(cv, int) and not isinstance(cv, bool) and 1 <= cv <= 2**31 - 1):
        errors.append("CV không hợp lệ")
    return errors


def clean_application(data: dict) -> dict:
    """Chuẩn hoá dữ liệu đã qua validate_application: cắt khoảng trắng, ngày rỗng thành None, bỏ khoá lạ."""
    out = {}
    for key in (*APP_TEXT_LIMITS, *APP_DATE_FIELDS, "status", "cv_file_id"):
        if key not in data:
            continue
        value = data[key]
        if isinstance(value, str):
            value = value.strip()
        if (key in APP_DATE_FIELDS or key == "cv_file_id") and value == "":
            value = None
        out[key] = value
    return out
