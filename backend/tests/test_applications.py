from datetime import date

import pytest

from app.db import run

BASE = "/api/admin/applications"
TODAY = date(2026, 12, 20)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr("app.routes.applications.today_vn", lambda: TODAY)


def create(c, **fields):
    r = c.post(BASE, json={"title": "Job", **fields})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["id"]


def listing(c, query=""):
    r = c.get(BASE + query)
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def history(c, app_id):
    with c.application.app_context():
        return run("SELECT old_status, new_status, source FROM application_status_history "
                   "WHERE application_id = %s ORDER BY id", (app_id,))


@pytest.mark.parametrize("method,path", [
    ("get", BASE), ("post", BASE), ("put", BASE + "/1"), ("delete", BASE + "/1"),
])
def test_all_routes_require_login(client, method, path):
    call = getattr(client, method)
    r = call(path, json={}) if method in ("post", "put") else call(path)
    assert r.status_code == 401


def test_create_defaults_and_history_row(admin_client):
    app_id = create(admin_client, title="DevOps")
    item = listing(admin_client)[0]
    assert item["id"] == app_id and item["status"] == "Đã lưu" and item["company"] == ""
    assert history(admin_client, app_id) == [{"old_status": None, "new_status": "Đã lưu", "source": "manual"}]


def test_create_with_applied_status_fills_today(admin_client):
    create(admin_client, title="A", status="Đã nộp")
    assert listing(admin_client)[0]["applied_date"] == "2026-12-20"


def test_create_with_applied_status_keeps_given_date(admin_client):
    create(admin_client, title="A", status="Đã nộp", applied_date="2026-12-10")
    assert listing(admin_client)[0]["applied_date"] == "2026-12-10"


BAD_BODIES = [
    {"title": 5}, {"title": "x", "company": ["a"]}, {"title": "x", "deadline": "2026-02-30"},
    {"title": "x", "posted_date": "31/12/2026"}, {"title": "x", "link": "javascript:alert(1)"},
    {"title": "x", "status": "Lạ"}, ["not", "a", "dict"], "text",
]


@pytest.mark.parametrize("body", BAD_BODIES)
def test_invalid_input_is_400_on_create(admin_client, body):
    r = admin_client.post(BASE, json=body)
    assert r.status_code == 400 and r.get_json()["errors"]
    assert listing(admin_client) == []


@pytest.mark.parametrize("body", [b for b in BAD_BODIES if not (isinstance(b, dict) and b.get("title") == "x" and "status" in b)])
def test_invalid_input_is_400_on_update(admin_client, body):
    app_id = create(admin_client)
    r = admin_client.put(f"{BASE}/{app_id}", json=body)
    assert r.status_code == 400 and r.get_json()["errors"]
    assert listing(admin_client)[0]["title"] == "Job"


def test_put_updates_fields_but_not_status(admin_client):
    app_id = create(admin_client)
    r = admin_client.put(f"{BASE}/{app_id}", json={"title": "Mới", "company": "ABC", "deadline": "2026-12-25",
                                                    "link": "https://a.b", "notes": "ghi chú", "status": "Offer"})
    assert r.status_code == 200
    body = r.get_json()
    assert (body["title"], body["company"], body["deadline"], body["status"]) == ("Mới", "ABC", "2026-12-25", "Đã lưu")
    assert len(history(admin_client, app_id)) == 1


def test_put_partial_update_keeps_other_fields(admin_client):
    app_id = create(admin_client, company="ABC", notes="n")
    admin_client.put(f"{BASE}/{app_id}", json={"company": "XYZ"})
    item = listing(admin_client)[0]
    assert (item["title"], item["company"], item["notes"]) == ("Job", "XYZ", "n")


def test_put_can_clear_a_date(admin_client):
    app_id = create(admin_client, deadline="2026-12-25")
    admin_client.put(f"{BASE}/{app_id}", json={"deadline": ""})
    assert listing(admin_client)[0]["deadline"] is None


def test_delete_removes_application_and_history(admin_client):
    app_id = create(admin_client)
    assert admin_client.delete(f"{BASE}/{app_id}").status_code == 200
    assert listing(admin_client) == []
    assert history(admin_client, app_id) == []


def test_unknown_id_404(admin_client):
    assert admin_client.put(f"{BASE}/999", json={"title": "x"}).status_code == 404
    assert admin_client.delete(f"{BASE}/999").status_code == 404


def test_list_filter_by_status(admin_client):
    create(admin_client, title="A")
    create(admin_client, title="B", status="Offer")
    assert [i["title"] for i in listing(admin_client, "?status=Offer")] == ["B"]
    assert len(listing(admin_client)) == 2


@pytest.mark.parametrize("query", ["?status=Lạ", "?sort=random"])
def test_list_bad_filter_or_sort_400(admin_client, query):
    assert admin_client.get(BASE + query).status_code == 400


def test_sort_by_deadline_puts_null_last(admin_client):
    create(admin_client, title="muộn", deadline="2026-12-25")
    create(admin_client, title="không hạn")
    create(admin_client, title="sớm", deadline="2026-12-21")
    assert [i["title"] for i in listing(admin_client)] == ["sớm", "muộn", "không hạn"]


def test_sort_by_created_is_newest_first(admin_client):
    create(admin_client, title="cũ")
    create(admin_client, title="mới")
    assert [i["title"] for i in listing(admin_client, "?sort=created")] == ["mới", "cũ"]


def test_deadline_state_in_list(admin_client):
    create(admin_client, title="hôm nay", deadline="2026-12-20")
    create(admin_client, title="hôm qua", deadline="2026-12-19")
    create(admin_client, title="xa", deadline="2026-12-24")
    create(admin_client, title="đã nộp", deadline="2026-12-19", status="Đã nộp")
    states = {i["title"]: i["deadline_state"] for i in listing(admin_client)}
    assert states == {"hôm nay": "soon", "hôm qua": "overdue", "xa": None, "đã nộp": None}


def test_item_shape(admin_client):
    create(admin_client, title="A", company="B", link="https://a.b", posted_date="2026-12-01",
           deadline="2026-12-31", notes="n")
    item = listing(admin_client)[0]
    assert set(item) == {"id", "title", "company", "link", "posted_date", "deadline", "applied_date",
                         "status", "notes", "created_at", "deadline_state", "cv_file_id"}
    assert item["posted_date"] == "2026-12-01" and item["applied_date"] is None and isinstance(item["created_at"], str)


def test_public_api_has_no_applications(admin_client):
    create(admin_client, title="Bí mật công ty X")
    anonymous = admin_client.application.test_client()
    body = anonymous.get("/api/portfolio").get_data(as_text=True)
    assert "Bí mật" not in body and "applications" not in body
    assert anonymous.get(BASE).status_code == 401


@pytest.mark.parametrize("bad", ["a\x00b", "\ud800", "\ud83d"])
@pytest.mark.parametrize("field", ["title", "company", "link", "notes"])
def test_nul_and_lone_surrogate_are_400_not_500(admin_client, field, bad):
    value = "https://a.b/" + bad if field == "link" else bad
    body = {"title": "ok", field: value}
    r = admin_client.post(BASE, json=body)
    assert r.status_code == 400
    app_id = create(admin_client)
    assert admin_client.put(f"{BASE}/{app_id}", json={field: value}).status_code == 400


def test_failed_create_leaves_no_row(admin_client, monkeypatch):
    def boom():
        raise RuntimeError("giữa chừng")
    monkeypatch.setattr("app.routes.applications.today_vn", boom)
    with pytest.raises(RuntimeError):
        admin_client.post(BASE, json={"title": "A", "status": "Đã nộp"})
    monkeypatch.undo()
    assert listing(admin_client) == []


def test_failed_status_change_changes_nothing(admin_client, monkeypatch):
    app_id = create(admin_client)

    def boom():
        raise RuntimeError("giữa chừng")
    monkeypatch.setattr("app.routes.applications.today_vn", boom)
    with pytest.raises(RuntimeError):
        admin_client.post(f"{BASE}/{app_id}/status", json={"status": "Đã nộp"})
    monkeypatch.undo()
    assert listing(admin_client)[0]["status"] == "Đã lưu"
    assert len(history(admin_client, app_id)) == 1
