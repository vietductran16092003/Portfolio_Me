import json

from app.db import run

T = lambda vi, en="": {"vi": vi, "en": en}


def add_item(app, kind, position, data):
    with app.app_context():
        run("INSERT INTO items (kind, position, data) VALUES (%s, %s, %s::jsonb)",
            (kind, position, json.dumps(data)), fetch="none")


def test_empty_db_returns_valid_structure(client):
    r = client.get("/api/portfolio")
    assert r.status_code == 200
    body = r.get_json()
    assert body["directions"] == []
    assert isinstance(body["info"], dict)


def test_localizes_to_requested_lang(app, client):
    add_item(app, "direction", 0, {"title": T("Thợ", "Tester")})
    assert client.get("/api/portfolio?lang=en").get_json()["directions"][0]["title"] == "Tester"
    assert client.get("/api/portfolio?lang=vi").get_json()["directions"][0]["title"] == "Thợ"


def test_missing_english_falls_back_to_vietnamese(app, client):
    add_item(app, "project", 0, {"title": T("Dự án", "")})
    assert client.get("/api/portfolio?lang=en").get_json()["projects"][0]["title"] == "Dự án"


def test_items_sorted_by_position(app, client):
    add_item(app, "project", 1, {"title": T("B")})
    add_item(app, "project", 0, {"title": T("A")})
    titles = [p["title"] for p in client.get("/api/portfolio").get_json()["projects"]]
    assert titles == ["A", "B"]


def test_unknown_lang_defaults_to_vi(app, client):
    add_item(app, "direction", 0, {"title": T("Thợ", "Tester")})
    assert client.get("/api/portfolio?lang=fr").get_json()["directions"][0]["title"] == "Thợ"


def test_public_payload_has_only_public_groups(client):
    body = client.get("/api/portfolio").get_json()
    assert set(body) == {"info", "directions", "intern_projects", "projects", "experience", "education"}


def test_item_includes_id_and_info_is_localized(app, client):
    with app.app_context():
        run("INSERT INTO site_info (id, data) VALUES (1, %s::jsonb)",
            (json.dumps({"name": "Đức", "headline": T("Xin chào", "Hello")}),), fetch="none")
    add_item(app, "education", 0, {"text": T("Duy Tân")})
    body = client.get("/api/portfolio?lang=en").get_json()
    assert body["info"]["headline"] == "Hello"
    assert body["info"]["hasPhoto"] is False
    assert isinstance(body["education"][0]["id"], int)
