"""Kiểm tra dữ liệu chủ trang gửi lên trước khi lưu. Trả về danh sách lỗi (rỗng = hợp lệ)."""
import json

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
    github = data.get("github", "")
    if github and not github.startswith("https://"):
        errors.append("Link GitHub phải bắt đầu bằng https://")
    return errors
