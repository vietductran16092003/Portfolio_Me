"""Kho CV: nhận diện loại file bằng nội dung, làm sạch tên tải về, kiểm tra thông tin đi kèm."""
import io
import re
import zipfile

from .validate import _storable

NAME_MAX, NOTE_MAX, DOWNLOAD_NAME_MAX = 100, 1000, 80


def sniff_cv_kind(data: bytes) -> str | None:
    """"pdf" hoặc "docx" theo nội dung file; không đúng thì None. Không bao giờ ném ngoại lệ."""
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if "word/document.xml" in z.namelist():
                    return "docx"
        except (zipfile.BadZipFile, OSError, ValueError, NotImplementedError, RuntimeError, EOFError):
            return None
    return None


def safe_download_name(name: str, kind: str) -> str:
    """Tên file tải về: bỏ ký tự điều khiển và / \\ " ; :, bỏ dấu chấm đầu, gộp khoảng trắng, tối đa 80 ký tự."""
    cleaned = "".join(c for c in name if c.isprintable() and c not in '/\\";:')
    cleaned = re.sub(r"\s+", " ", cleaned).strip().lstrip(".").strip()[:DOWNLOAD_NAME_MAX].rstrip()
    return f"{cleaned or 'CV'}.{kind}"


def validate_cv_meta(data, *, creating: bool) -> list[str]:
    """Kiểm tra tên và ghi chú của một CV. Trả danh sách lỗi, không bao giờ ném ngoại lệ."""
    if not isinstance(data, dict):
        return ["Dữ liệu phải là một đối tượng"]
    errors = []
    for field, limit in (("name", NAME_MAX), ("note", NOTE_MAX)):
        if field not in data:
            continue
        value = data[field]
        if not isinstance(value, str):
            errors.append(f"{field} phải là chữ")
        elif not _storable(value):
            errors.append(f"{field} chứa ký tự không hợp lệ")
        elif len(value.strip()) > limit:
            errors.append(f"{field} quá dài (tối đa {limit} ký tự)")
    if ("name" in data or creating) and not (isinstance(data.get("name"), str) and data["name"].strip()):
        errors.append("Tên CV không được để trống")
    return errors
