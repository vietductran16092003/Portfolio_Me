import io
from datetime import date

import pytest

APPS = "/api/admin/applications"
CVS = "/api/admin/cv"
PDF = b"%PDF-1.4\nx"


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr("app.routes.applications.today_vn", lambda: date(2026, 12, 20))


def new_cv(c, name="CV"):
    r = c.post(CVS, data={"file": (io.BytesIO(PDF), "a.pdf"), "name": name}, content_type="multipart/form-data")
    return r.get_json()["id"]


def new_app(c, **fields):
    r = c.post(APPS, json={"title": "Job", **fields})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["id"]


def get_app(c, app_id):
    return next(a for a in c.get(APPS).get_json() if a["id"] == app_id)


def test_new_application_has_no_cv_by_default(admin_client):
    assert get_app(admin_client, new_app(admin_client))["cv_file_id"] is None


def test_create_with_cv(admin_client):
    cv = new_cv(admin_client)
    assert get_app(admin_client, new_app(admin_client, cv_file_id=cv))["cv_file_id"] == cv


def test_update_sets_and_clears_cv(admin_client):
    cv = new_cv(admin_client)
    app_id = new_app(admin_client)
    assert admin_client.put(f"{APPS}/{app_id}", json={"cv_file_id": cv}).get_json()["cv_file_id"] == cv
    assert admin_client.put(f"{APPS}/{app_id}", json={"cv_file_id": ""}).get_json()["cv_file_id"] is None
    admin_client.put(f"{APPS}/{app_id}", json={"cv_file_id": cv})
    assert admin_client.put(f"{APPS}/{app_id}", json={"cv_file_id": None}).get_json()["cv_file_id"] is None


@pytest.mark.parametrize("bad", [999999, "abc", -1, 0, True, 1.5, [1], {"a": 1}, "1", 2**40])
def test_bad_cv_id_400_on_create_and_update(admin_client, bad):
    new_cv(admin_client)
    r = admin_client.post(APPS, json={"title": "x", "cv_file_id": bad})
    assert r.status_code == 400 and r.get_json()["errors"]
    app_id = new_app(admin_client, title="giữ nguyên")
    r = admin_client.put(f"{APPS}/{app_id}", json={"title": "đổi", "cv_file_id": bad})
    assert r.status_code == 400
    assert get_app(admin_client, app_id)["title"] == "giữ nguyên"
    assert len(admin_client.get(APPS).get_json()) == 1


def test_delete_cv_nulls_job_reference_but_keeps_job(admin_client):
    cv = new_cv(admin_client)
    app_id = new_app(admin_client, cv_file_id=cv)
    assert admin_client.delete(f"{CVS}/{cv}").status_code == 200
    assert get_app(admin_client, app_id)["cv_file_id"] is None


def test_partial_put_without_cv_key_keeps_cv(admin_client):
    cv = new_cv(admin_client)
    app_id = new_app(admin_client, cv_file_id=cv)
    admin_client.put(f"{APPS}/{app_id}", json={"company": "ABC"})
    assert get_app(admin_client, app_id)["cv_file_id"] == cv


def test_status_change_keeps_cv(admin_client):
    cv = new_cv(admin_client)
    app_id = new_app(admin_client, cv_file_id=cv)
    r = admin_client.post(f"{APPS}/{app_id}/status", json={"status": "Đã nộp"})
    assert r.get_json()["cv_file_id"] == cv


def test_cv_deleted_between_check_and_save_is_not_500(admin_client, monkeypatch):
    """Lỗi khoá ngoại do CV vừa bị xoá ở tab khác phải thành 400, không phải 500."""
    cv = new_cv(admin_client)
    import app.routes.applications as mod
    real = mod._cv_exists
    monkeypatch.setattr(mod, "_cv_exists", lambda cv_id: (admin_client.delete(f"{CVS}/{cv_id}"), True)[1])
    r = admin_client.post(APPS, json={"title": "x", "cv_file_id": cv})
    monkeypatch.setattr(mod, "_cv_exists", real)
    assert r.status_code == 400
