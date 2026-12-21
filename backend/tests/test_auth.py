import pytest
from werkzeug.security import generate_password_hash

from app.auth import login_required

PW = "mat-khau-thu"


@pytest.fixture
def auth_client(make_app):
    app = make_app(ADMIN_PASSWORD_HASH=generate_password_hash(PW))

    @app.get("/_protected")
    @login_required
    def _protected():
        return {"secret": 1}

    return app.test_client()


def login(c, password):
    return c.post("/api/login", json={"password": password})


def test_login_ok_sets_session(auth_client):
    assert login(auth_client, PW).status_code == 200
    assert auth_client.get("/api/me").get_json() == {"admin": True}


def test_me_false_when_anonymous(auth_client):
    assert auth_client.get("/api/me").get_json() == {"admin": False}


def test_login_wrong_password_401(auth_client):
    assert login(auth_client, "sai").status_code == 401
    assert auth_client.get("/api/me").get_json() == {"admin": False}


def test_empty_hash_rejects_everyone(client):
    assert login(client, "").status_code == 401
    assert login(client, "x").status_code == 401


def test_throttle_after_five_failures(auth_client):
    for _ in range(5):
        assert login(auth_client, "sai").status_code == 401
    assert login(auth_client, "sai").status_code == 429
    assert login(auth_client, PW).status_code == 429  # đúng mật khẩu cũng bị chặn tạm


def test_logout_clears_session(auth_client):
    login(auth_client, PW)
    assert auth_client.post("/api/logout", json={}).status_code == 200
    assert auth_client.get("/api/me").get_json() == {"admin": False}


def test_cookie_flags(auth_client):
    cookie = login(auth_client, PW).headers["Set-Cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=Strict" in cookie


def test_login_requires_json_content_type(auth_client):
    r = auth_client.post("/api/login", data="password=x", content_type="application/x-www-form-urlencoded")
    assert r.status_code == 415


def test_login_required_decorator(auth_client):
    assert auth_client.get("/_protected").status_code == 401
    assert auth_client.get("/_protected").get_json() == {"error": "unauthorized"}
    login(auth_client, PW)
    assert auth_client.get("/_protected").status_code == 200
