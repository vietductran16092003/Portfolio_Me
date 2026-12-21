from datetime import date

import pytest

BASE = "/api/admin/applications"


@pytest.fixture
def today(monkeypatch):
    """Cho phép đổi 'hôm nay' giữa test: today.value = date(...)."""
    class Clock:
        value = date(2026, 12, 20)
    monkeypatch.setattr("app.routes.applications.today_vn", lambda: Clock.value)
    return Clock


def create(c, **fields):
    r = c.post(BASE, json={"title": "Job", **fields})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["id"]


def set_status(c, app_id, status):
    return c.post(f"{BASE}/{app_id}/status", json={"status": status})


def history(c, app_id):
    r = c.get(f"{BASE}/{app_id}/history")
    assert r.status_code == 200
    return r.get_json()


@pytest.mark.parametrize("method,path", [("post", BASE + "/999/status"), ("get", BASE + "/999/history")])
def test_status_routes_require_login(client, method, path):
    r = client.post(path, json={"status": "Offer"}) if method == "post" else client.get(path)
    assert r.status_code == 401


def test_change_status_writes_one_history_row(admin_client, today):
    app_id = create(admin_client)
    r = set_status(admin_client, app_id, "Đang xét")
    assert r.status_code == 200 and r.get_json()["status"] == "Đang xét"
    rows = history(admin_client, app_id)
    assert len(rows) == 2
    assert (rows[0]["old_status"], rows[0]["new_status"], rows[0]["source"]) == ("Đã lưu", "Đang xét", "manual")
    assert set(rows[0]) == {"old_status", "new_status", "changed_at", "source"}


def test_same_status_writes_nothing(admin_client, today):
    app_id = create(admin_client)
    assert set_status(admin_client, app_id, "Đã lưu").status_code == 200
    assert len(history(admin_client, app_id)) == 1


def test_applied_status_fills_date_once(admin_client, today):
    app_id = create(admin_client)
    assert set_status(admin_client, app_id, "Đã nộp").get_json()["applied_date"] == "2026-12-20"
    set_status(admin_client, app_id, "Phỏng vấn")
    today.value = date(2026, 12, 25)
    assert set_status(admin_client, app_id, "Đã nộp").get_json()["applied_date"] == "2026-12-20"


def test_applied_status_keeps_existing_date(admin_client, today):
    app_id = create(admin_client, applied_date="2026-12-10")
    assert set_status(admin_client, app_id, "Đã nộp").get_json()["applied_date"] == "2026-12-10"


def test_status_change_returns_serialized_application_with_warning_state(admin_client, today):
    app_id = create(admin_client, deadline="2026-12-21", status="Đã nộp")
    body = set_status(admin_client, app_id, "Đã lưu").get_json()
    assert body["deadline_state"] == "soon" and body["id"] == app_id


@pytest.mark.parametrize("bad", ["Lạ", "", None, 5, ["Offer"]])
def test_invalid_status_400(admin_client, today, bad):
    app_id = create(admin_client)
    r = admin_client.post(f"{BASE}/{app_id}/status", json={"status": bad})
    assert r.status_code == 400 and r.get_json()["errors"]
    assert len(history(admin_client, app_id)) == 1


def test_missing_or_non_object_body_400(admin_client, today):
    app_id = create(admin_client)
    assert admin_client.post(f"{BASE}/{app_id}/status", json={}).status_code == 400
    assert admin_client.post(f"{BASE}/{app_id}/status", json=["Offer"]).status_code == 400


def test_unknown_id_404(admin_client, today):
    assert set_status(admin_client, 999, "Offer").status_code == 404
    assert admin_client.get(f"{BASE}/999/history").status_code == 404


def test_history_newest_first(admin_client, today):
    app_id = create(admin_client)
    for status in ("Đã nộp", "Đang xét", "Phỏng vấn"):
        set_status(admin_client, app_id, status)
    assert [r["new_status"] for r in history(admin_client, app_id)] == ["Phỏng vấn", "Đang xét", "Đã nộp", "Đã lưu"]
