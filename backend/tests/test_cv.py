import io
import pathlib
import zipfile

import pytest

from app.db import run

BASE = "/api/admin/cv"
MAX = 5 * 1024 * 1024
PDF = b"%PDF-1.4\nhello cv\n%%EOF"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def docx_bytes():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<x/>")
        z.writestr("word/document.xml", "<x/>")
    return buf.getvalue()


def upload(c, data=PDF, filename="cv.pdf", **form):
    return c.post(BASE, data={"file": (io.BytesIO(data), filename), **form}, content_type="multipart/form-data")


def listing(c):
    r = c.get(BASE)
    assert r.status_code == 200
    return r.get_json()


def cv_files(c):
    d = pathlib.Path(c.application.config["UPLOAD_DIR"]) / "cv"
    return sorted(d.iterdir()) if d.exists() else []


@pytest.mark.parametrize("method,path", [
    ("get", BASE), ("put", BASE + "/1"), ("delete", BASE + "/1"), ("get", BASE + "/999/download"),
])
def test_routes_require_login(client, method, path):
    r = getattr(client, method)(path, json={}) if method == "put" else getattr(client, method)(path)
    assert r.status_code == 401


def test_multipart_upload_requires_login(client):
    assert upload(client).status_code == 401


def test_upload_pdf_then_list_and_download(admin_client):
    r = upload(admin_client, name="CV DevOps", note="bản tiếng Việt")
    assert r.status_code == 200
    cv_id = r.get_json()["id"]
    item = listing(admin_client)[0]
    assert item["id"] == cv_id and item["kind"] == "pdf" and item["size"] == len(PDF)
    assert (item["name"], item["note"]) == ("CV DevOps", "bản tiếng Việt")
    assert set(item) == {"id", "name", "note", "kind", "size", "uploaded_at"}
    d = admin_client.get(f"{BASE}/{cv_id}/download")
    assert d.status_code == 200 and d.data == PDF and d.mimetype == "application/pdf"
    assert "attachment" in d.headers["Content-Disposition"] and "CV DevOps.pdf" in d.headers["Content-Disposition"]


def test_upload_docx(admin_client):
    data = docx_bytes()
    cv_id = upload(admin_client, data, "x.docx", name="Word").get_json()["id"]
    assert listing(admin_client)[0]["kind"] == "docx"
    d = admin_client.get(f"{BASE}/{cv_id}/download")
    assert d.mimetype == DOCX_MIME and d.data == data


def test_default_name_from_filename(admin_client):
    upload(admin_client, filename="cv-ban-1.pdf")
    assert listing(admin_client)[0]["name"] == "cv-ban-1"


def test_stored_file_is_not_named_after_user_input(admin_client):
    upload(admin_client, filename="../../evil.pdf", name="../../evil")
    names = [p.name for p in cv_files(admin_client)]
    assert len(names) == 1 and "evil" not in names[0] and ".." not in names[0]


def xlsx_bytes():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", "<x/>")
    return buf.getvalue()


@pytest.mark.parametrize("data,filename", [
    (b"chi la chu thuong", "a.pdf"), (xlsx_bytes(), "a.docx"), (b"", "a.pdf"), (b"PK\x03\x04broken", "a.docx"),
])
def test_fake_files_rejected_and_nothing_left_on_disk(admin_client, data, filename):
    r = upload(admin_client, data, filename)
    assert r.status_code == 400 and r.get_json()["errors"]
    assert listing(admin_client) == [] and cv_files(admin_client) == []


def test_missing_file_400(admin_client):
    r = admin_client.post(BASE, data={"name": "x"}, content_type="multipart/form-data")
    assert r.status_code == 400 and r.get_json()["errors"]


def test_too_big_400(admin_client):
    r = upload(admin_client, b"%PDF-" + b"0" * MAX)  # MAX + 5 byte
    assert r.status_code == 400 and "5 MB" in r.get_json()["errors"][0]
    assert listing(admin_client) == [] and cv_files(admin_client) == []


def test_exactly_max_size_ok(admin_client):
    r = upload(admin_client, b"%PDF-" + b"0" * (MAX - 5))
    assert r.status_code == 200
    assert listing(admin_client)[0]["size"] == MAX


@pytest.mark.parametrize("form", [
    {"name": "a\x00b"}, {"name": "a" * 101}, {"note": "a" * 1001}, {"name": "x", "note": "\x00"},
])
def test_bad_meta_400_never_500(admin_client, form):
    r = upload(admin_client, **form)
    assert r.status_code == 400 and cv_files(admin_client) == []
    cv_id = upload(admin_client, name="ok").get_json()["id"]
    body = {k: v for k, v in form.items() if k in ("name", "note")}
    assert admin_client.put(f"{BASE}/{cv_id}", json=body).status_code == 400


def test_lone_surrogate_in_put_is_400(admin_client):
    cv_id = upload(admin_client, name="ok").get_json()["id"]
    assert admin_client.put(f"{BASE}/{cv_id}", json={"name": "\ud800"}).status_code == 400
    assert admin_client.put(f"{BASE}/{cv_id}", json={"note": "\ud83d"}).status_code == 400


def test_blank_name_on_put_400(admin_client):
    cv_id = upload(admin_client, name="ok").get_json()["id"]
    assert admin_client.put(f"{BASE}/{cv_id}", json={"name": "  "}).status_code == 400


def test_download_name_is_sanitized(admin_client):
    cv_id = upload(admin_client, name='../x"\r\nSet-Cookie: a=b').get_json()["id"]
    d = admin_client.get(f"{BASE}/{cv_id}/download")
    assert d.status_code == 200
    disposition = d.headers["Content-Disposition"]
    assert "\r" not in disposition and "\n" not in disposition
    assert "a=b" not in " ".join(d.headers.getlist("Set-Cookie"))  # không chèn được header
    assert "/" not in disposition.split("filename", 1)[1]


def test_vietnamese_name_in_download_header(admin_client):
    cv_id = upload(admin_client, name="CV Trần Việt Đức").get_json()["id"]
    d = admin_client.get(f"{BASE}/{cv_id}/download")
    assert d.status_code == 200 and "attachment" in d.headers["Content-Disposition"]


def test_put_updates_name_note_only(admin_client):
    cv_id = upload(admin_client, name="a", note="b").get_json()["id"]
    r = admin_client.put(f"{BASE}/{cv_id}", json={"name": "Mới", "note": "n", "kind": "docx", "size": 1})
    assert r.status_code == 200
    body = r.get_json()
    assert (body["name"], body["note"], body["kind"], body["size"]) == ("Mới", "n", "pdf", len(PDF))
    assert admin_client.put(f"{BASE}/{cv_id}", json={"note": "chỉ ghi chú"}).get_json()["name"] == "Mới"


def test_put_unknown_404(admin_client):
    assert admin_client.put(f"{BASE}/999", json={"name": "x"}).status_code == 404


def test_delete_removes_row_and_file(admin_client):
    cv_id = upload(admin_client).get_json()["id"]
    assert admin_client.delete(f"{BASE}/{cv_id}").status_code == 200
    assert listing(admin_client) == [] and cv_files(admin_client) == []


def test_delete_twice_second_is_404(admin_client):
    cv_id = upload(admin_client).get_json()["id"]
    assert admin_client.delete(f"{BASE}/{cv_id}").status_code == 200
    assert admin_client.delete(f"{BASE}/{cv_id}").status_code == 404


def test_delete_when_file_already_gone_still_ok(admin_client):
    cv_id = upload(admin_client).get_json()["id"]
    cv_files(admin_client)[0].unlink()
    assert admin_client.delete(f"{BASE}/{cv_id}").status_code == 200


def test_download_when_file_missing_404(admin_client):
    cv_id = upload(admin_client).get_json()["id"]
    cv_files(admin_client)[0].unlink()
    assert admin_client.get(f"{BASE}/{cv_id}/download").status_code == 404
    assert admin_client.get(f"{BASE}/999/download").status_code == 404


def test_db_failure_after_write_removes_file(admin_client, monkeypatch):
    import app.routes.cv as cv_module

    def boom(*a, **k):
        raise RuntimeError("DB hỏng")
    monkeypatch.setattr(cv_module, "run", boom)
    with pytest.raises(RuntimeError):
        upload(admin_client)
    assert cv_files(admin_client) == []


def test_list_newest_first(admin_client):
    upload(admin_client, name="cũ")
    upload(admin_client, name="mới")
    assert [i["name"] for i in listing(admin_client)] == ["mới", "cũ"]


def test_no_public_route_to_cv(client, admin_client):
    cv_id = upload(admin_client).get_json()["id"]
    anonymous = admin_client.application.test_client()
    assert anonymous.get(f"{BASE}/{cv_id}/download").status_code == 401
    for path in (f"/api/cv/{cv_id}", f"/cv/{cv_id}", "/uploads/cv", "/api/portfolio"):
        r = anonymous.get(path)
        assert r.status_code in (401, 404) or PDF not in r.data
