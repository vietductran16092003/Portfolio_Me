import io

PNG = b"\x89PNG\r\n\x1a\n" + b"fake-image-body"
JPG = b"\xff\xd8\xff\xe0" + b"fake-jpeg-body"
MB = 1024 * 1024


def upload(c, data, name="a.png"):
    return c.post("/api/admin/photo", data={"file": (io.BytesIO(data), name)}, content_type="multipart/form-data")


def test_upload_requires_login(client):
    assert upload(client, PNG).status_code == 401
    assert client.delete("/api/admin/photo").status_code == 401


def test_get_photo_404_when_none(client):
    assert client.get("/api/photo").status_code == 404


def test_upload_png_then_get_returns_same_bytes(admin_client):
    assert upload(admin_client, PNG).status_code == 200
    r = admin_client.get("/api/photo")
    assert r.status_code == 200 and r.data == PNG
    assert r.mimetype == "image/png"


def test_upload_jpeg_served_as_jpeg(admin_client):
    upload(admin_client, JPG, "x.jpg")
    assert admin_client.get("/api/photo").mimetype == "image/jpeg"


def test_upload_text_file_renamed_png_rejected_400(admin_client):
    r = upload(admin_client, b"not an image", "a.png")
    assert r.status_code == 400 and r.get_json()["errors"]
    assert admin_client.get("/api/photo").status_code == 404


def test_upload_over_2mb_rejected_and_old_kept(admin_client):
    upload(admin_client, PNG)
    r = upload(admin_client, PNG + b"x" * (2 * MB))
    assert r.status_code == 400
    assert admin_client.get("/api/photo").data == PNG


def test_upload_over_request_limit_rejected_and_old_kept(admin_client):
    upload(admin_client, PNG)
    r = upload(admin_client, PNG + b"x" * (4 * MB))
    assert r.status_code == 413
    assert admin_client.get("/api/photo").data == PNG


def test_missing_file_field_400(admin_client):
    r = admin_client.post("/api/admin/photo", data={}, content_type="multipart/form-data")
    assert r.status_code == 400


def test_delete_photo(admin_client):
    upload(admin_client, PNG)
    assert admin_client.delete("/api/admin/photo").status_code == 200
    assert admin_client.get("/api/photo").status_code == 404
    assert admin_client.delete("/api/admin/photo").status_code == 200  # xoá lần nữa cũng không lỗi


def test_portfolio_hasPhoto_reflects_file(admin_client):
    assert admin_client.get("/api/portfolio").get_json()["info"]["hasPhoto"] is False
    upload(admin_client, PNG)
    assert admin_client.get("/api/portfolio").get_json()["info"]["hasPhoto"] is True
    admin_client.delete("/api/admin/photo")
    assert admin_client.get("/api/portfolio").get_json()["info"]["hasPhoto"] is False


def test_saving_info_does_not_persist_hasPhoto(admin_client):
    upload(admin_client, PNG)
    info = admin_client.get("/api/admin/content").get_json()["info"]
    assert info["hasPhoto"] is True
    admin_client.put("/api/admin/info", json=info)
    admin_client.delete("/api/admin/photo")
    assert admin_client.get("/api/portfolio").get_json()["info"]["hasPhoto"] is False
