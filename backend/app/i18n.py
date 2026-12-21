"""Chọn ngôn ngữ cho nội dung song ngữ.

Một "ô song ngữ" là dict chỉ có khoá vi và/hoặc en, ví dụ {"vi": "Chào", "en": "Hello"}.
Giá trị của ô là chuỗi hoặc danh sách chuỗi. Thiếu bản tiếng Anh thì dùng bản tiếng Việt.
"""

LANGS = ("vi", "en")


def _has_content(v) -> bool:
    return bool(v.strip()) if isinstance(v, str) else bool(v)


def _is_bilingual(v: dict) -> bool:
    return bool(v) and set(v) <= set(LANGS)


def localize(value, lang: str):
    lang = lang if lang in LANGS else "vi"
    if isinstance(value, list):
        return [localize(x, lang) for x in value]
    if isinstance(value, dict):
        if _is_bilingual(value):
            for code in (lang, "vi", "en"):  # ưu tiên ngôn ngữ chọn, rồi tiếng Việt, rồi tiếng Anh
                if _has_content(value.get(code)):
                    return value[code]
            sample = value.get("vi", value.get("en"))
            return [] if isinstance(sample, list) else ""
        return {k: localize(v, lang) for k, v in value.items()}
    return value
