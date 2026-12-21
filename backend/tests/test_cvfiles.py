import io
import zipfile

import pytest

from app.cvfiles import safe_download_name, sniff_cv_kind, validate_cv_meta


def make_zip(*names):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in names:
            z.writestr(n, "<x/>")
    return buf.getvalue()


def test_sniff_pdf():
    assert sniff_cv_kind(b"%PDF-1.7\n...") == "pdf"


def test_sniff_real_docx():
    assert sniff_cv_kind(make_zip("[Content_Types].xml", "word/document.xml")) == "docx"


def test_sniff_rejects_other_zip():
    assert sniff_cv_kind(make_zip("[Content_Types].xml", "xl/workbook.xml")) is None


@pytest.mark.parametrize("data", [b"", b"hello", b"PK\x03\x04broken", b"%PDF", b"%PDF-"[:4]])
def test_sniff_rejects_garbage(data):
    assert sniff_cv_kind(data) is None


@pytest.mark.parametrize("name,kind,expected", [
    ("CV DevOps", "pdf", "CV DevOps.pdf"),
    ("   ", "docx", "CV.docx"),
    ("", "pdf", "CV.pdf"),
    ("...", "pdf", "CV.pdf"),
])
def test_safe_download_name_exact(name, kind, expected):
    assert safe_download_name(name, kind) == expected


@pytest.mark.parametrize("name", ["../../etc/passwd", 'a"b\r\nSet-Cookie: x', "a\\b/c", "x;y:z", "a\x00b", "\x1b[31m"])
def test_safe_download_name_has_no_dangerous_characters(name):
    out = safe_download_name(name, "pdf")
    assert not any(c in out for c in '/\\";:\r\n\x00\x1b')
    assert not out.startswith(".")
    assert out.endswith(".pdf")


def test_safe_download_name_truncates_and_keeps_vietnamese():
    out = safe_download_name("Đức" * 100, "docx")
    assert len(out) <= 80 + len(".docx") and out.endswith(".docx") and out.startswith("Đức")


def test_validate_cv_meta_ok():
    assert validate_cv_meta({"name": "CV", "note": "ghi chú"}, creating=True) == []
    assert validate_cv_meta({"note": "x"}, creating=False) == []


@pytest.mark.parametrize("bad", [
    {}, {"name": ""}, {"name": "   "}, {"name": 5}, {"name": None}, {"name": "a\x00b"}, {"name": "\ud800"},
    {"name": "a" * 101}, {"name": "x", "note": 5}, {"name": "x", "note": "a" * 1001}, {"name": "x", "note": "\x00"},
])
def test_validate_cv_meta_rejects(bad):
    assert validate_cv_meta(bad, creating=True)


def test_validate_cv_meta_partial_blank_name_rejected():
    assert validate_cv_meta({"name": ""}, creating=False)


def test_validate_cv_meta_limits_ok_at_boundary():
    assert validate_cv_meta({"name": "a" * 100, "note": "b" * 1000}, creating=True) == []
