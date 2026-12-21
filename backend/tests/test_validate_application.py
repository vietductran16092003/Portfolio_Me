import pytest

from app.validate import clean_application, validate_application


def test_valid_minimal_application():
    assert validate_application({"title": "DevOps"}, creating=True) == []


def test_title_required_on_create():
    assert validate_application({}, creating=True)
    assert validate_application({"title": "   "}, creating=True)
    assert validate_application({"company": "ABC"}, creating=False) == []  # sửa một phần thì không bắt buộc


def test_blank_title_rejected_when_present():
    assert validate_application({"title": ""})


@pytest.mark.parametrize("bad", [
    {"title": 5}, {"title": None}, {"title": "x", "company": ["a"]},
    {"title": "x", "notes": {}}, {"title": "x", "link": 3},
])
def test_non_string_fields_rejected(bad):
    assert validate_application(bad, creating=True)  # có lỗi, không ném ngoại lệ


@pytest.mark.parametrize("bad", ["2026-02-30", "31/12/2026", "2026-1-5", 20261231, "abc", "2026-13-01"])
@pytest.mark.parametrize("field", ["posted_date", "deadline", "applied_date"])
def test_bad_dates_rejected(field, bad):
    assert validate_application({"title": "x", field: bad}, creating=True)


def test_empty_and_null_dates_ok():
    data = {"title": "x", "posted_date": "", "deadline": None, "applied_date": "2026-12-31"}
    assert validate_application(data, creating=True) == []


@pytest.mark.parametrize("link,ok", [
    ("javascript:alert(1)", False), ("data:text/html,x", False), ("ftp://x.y", False),
    ("https://a.b", True), ("http://a.b/c?d=1", True), ("", True),
])
def test_link_rules(link, ok):
    assert (validate_application({"title": "x", "link": link}, creating=True) == []) is ok


def test_unknown_status_rejected():
    assert validate_application({"title": "x", "status": "Lạ"}, creating=True)
    assert validate_application({"title": "x", "status": "Offer"}, creating=True) == []


def test_length_limits():
    assert validate_application({"title": "a" * 201}, creating=True)
    assert validate_application({"title": "x", "company": "a" * 201}, creating=True)
    assert validate_application({"title": "x", "link": "https://" + "a" * 2000}, creating=True)
    assert validate_application({"title": "x", "notes": "a" * 5001}, creating=True)
    assert validate_application({"title": "a" * 200, "notes": "a" * 5000}, creating=True) == []


@pytest.mark.parametrize("bad", [["x"], "x", None, 5])
def test_non_dict_rejected(bad):
    assert validate_application(bad, creating=True)


def test_clean_application_normalizes():
    out = clean_application({"title": "  DevOps ", "company": " ABC", "deadline": "", "posted_date": "2026-12-01",
                             "id": 9, "created_at": "x", "status": "Offer", "hack": 1})
    assert out == {"title": "DevOps", "company": "ABC", "deadline": None, "posted_date": "2026-12-01", "status": "Offer"}
