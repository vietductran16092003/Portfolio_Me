from app.db import run


def test_health_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json() == {"ok": True}


def test_db_roundtrip(app):
    with app.app_context():
        assert run("SELECT 1 AS n", fetch="one") == {"n": 1}
