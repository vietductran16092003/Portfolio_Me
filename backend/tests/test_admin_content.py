import pytest

T = lambda vi, en="": {"vi": vi, "en": en}


def add(c, kind="project", title="A", **extra):
    r = c.post(f"/api/admin/items/{kind}", json={"title": T(title), **extra})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["id"]


def titles(c, group="projects"):
    return [p["title"]["vi"] for p in c.get("/api/admin/content").get_json()[group]]


@pytest.mark.parametrize("method,path", [
    ("get", "/api/admin/content"),
    ("put", "/api/admin/info"),
    ("post", "/api/admin/items/project"),
    ("put", "/api/admin/items/1"),
    ("delete", "/api/admin/items/1"),
    ("post", "/api/admin/items/1/move"),
])
def test_all_admin_routes_require_login(client, method, path):
    r = getattr(client, method)(path, json={}) if method in ("put", "post") else getattr(client, method)(path)
    assert r.status_code == 401


def test_add_update_delete_item_roundtrip(admin_client):
    c = admin_client
    item_id = add(c, title="Gốc")
    assert titles(c) == ["Gốc"]
    r = c.put(f"/api/admin/items/{item_id}", json={"title": T("Đã sửa", "Edited")})
    assert r.status_code == 200
    assert titles(c) == ["Đã sửa"]
    assert c.delete(f"/api/admin/items/{item_id}").status_code == 200
    assert titles(c) == []


@pytest.mark.parametrize("bad", ["javascript:alert(1)", "data:text/html,x"])
def test_invalid_link_rejected_400(admin_client, bad):
    c = admin_client
    r = c.post("/api/admin/items/project", json={"title": T("A"), "link": bad})
    assert r.status_code == 400 and r.get_json()["errors"]
    item_id = add(c, title="Ok", link="https://a.b")
    r = c.put(f"/api/admin/items/{item_id}", json={"title": T("Ok"), "link": bad})
    assert r.status_code == 400
    assert c.get("/api/admin/content").get_json()["projects"][0]["link"] == "https://a.b"


def test_move_up_and_down_swaps_neighbours(admin_client):
    c = admin_client
    a, b, d = add(c, title="A"), add(c, title="B"), add(c, title="C")
    assert c.post(f"/api/admin/items/{b}/move", json={"direction": "up"}).status_code == 200
    assert titles(c) == ["B", "A", "C"]
    c.post(f"/api/admin/items/{b}/move", json={"direction": "down"})
    assert titles(c) == ["A", "B", "C"]


def test_move_first_up_and_last_down_is_noop(admin_client):
    c = admin_client
    a, b = add(c, title="A"), add(c, title="B")
    assert c.post(f"/api/admin/items/{a}/move", json={"direction": "up"}).status_code == 200
    assert c.post(f"/api/admin/items/{b}/move", json={"direction": "down"}).status_code == 200
    assert titles(c) == ["A", "B"]


def test_move_rejects_bad_direction(admin_client):
    a = add(admin_client)
    assert admin_client.post(f"/api/admin/items/{a}/move", json={"direction": "sideways"}).status_code == 400


def test_delete_keeps_positions_contiguous(admin_client):
    from app.db import run
    c = admin_client
    ids = [add(c, title=t) for t in "ABCD"]
    c.delete(f"/api/admin/items/{ids[1]}")
    assert titles(c) == ["A", "C", "D"]
    with c.application.app_context():
        pos = [r["position"] for r in run("SELECT position FROM items ORDER BY position")]
    assert pos == [0, 1, 2]


def test_positions_are_per_kind(admin_client):
    c = admin_client
    add(c, "project", "P")
    add(c, "direction", "D")
    from app.db import run
    with c.application.app_context():
        rows = run("SELECT kind, position FROM items ORDER BY kind")
    assert all(r["position"] == 0 for r in rows)


def test_put_info_validates_and_persists(admin_client):
    c = admin_client
    assert c.put("/api/admin/info", json={"email": "khong-co-a-còng"}).status_code == 400
    ok = {"name": "Đức", "email": "a@b.c", "github": "https://github.com/x", "headline": T("Chào", "Hi")}
    assert c.put("/api/admin/info", json=ok).status_code == 200
    assert c.get("/api/admin/content").get_json()["info"]["name"] == "Đức"
    assert c.put("/api/admin/info", json={**ok, "name": "Mới"}).status_code == 200  # ghi đè, không lỗi trùng
    assert c.get("/api/admin/content").get_json()["info"]["name"] == "Mới"


def test_saved_content_appears_on_public_api_immediately(admin_client):
    c = admin_client
    add(c, title="Mới", text=T("Mô tả", "Description"))
    pub = c.get("/api/portfolio?lang=en").get_json()["projects"][0]
    assert pub["title"] == "Mới" and pub["text"] == "Description"


def test_admin_content_is_raw_both_languages(admin_client):
    add(admin_client, title="Việt")
    raw = admin_client.get("/api/admin/content").get_json()["projects"][0]
    assert raw["title"] == {"vi": "Việt", "en": ""}


def test_unknown_id_404(admin_client):
    assert admin_client.put("/api/admin/items/999", json={"title": T("A")}).status_code == 404
    assert admin_client.delete("/api/admin/items/999").status_code == 404
    assert admin_client.post("/api/admin/items/999/move", json={"direction": "up"}).status_code == 404


def test_unknown_kind_400(admin_client):
    assert admin_client.post("/api/admin/items/hacker", json={"title": T("A")}).status_code == 400
