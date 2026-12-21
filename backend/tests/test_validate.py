from app.validate import validate_info, validate_item

T = {"vi": "x", "en": ""}


def test_rejects_javascript_link():
    assert validate_item("project", {"title": T, "link": "javascript:alert(1)"})
    assert validate_item("project", {"title": T, "link": "data:text/html,x"})
    assert validate_item("project", {"title": T, "link": "https://a.b"}) == []
    assert validate_item("project", {"title": T, "link": ""}) == []


def test_link_checked_in_nested_levels():
    data = {"title": T, "extra": [{"link": "javascript:alert(1)"}]}
    assert validate_item("project", data)


def test_title_needs_one_language():
    assert validate_item("project", {"title": {"vi": "", "en": ""}})
    assert validate_item("project", {"title": {"vi": "", "en": "Only EN"}}) == []
    assert validate_item("project", {})


def test_education_uses_text_not_title():
    assert validate_item("education", {"text": T}) == []
    assert validate_item("education", {"text": {"vi": "", "en": ""}})


def test_unknown_kind_rejected():
    assert validate_item("hacker", {"title": T})


def test_oversize_rejected():
    assert validate_item("project", {"title": T, "text": "x" * 25000})


def test_non_dict_rejected():
    assert validate_item("project", ["not", "a", "dict"])


def test_featured_must_be_bool():
    assert validate_item("project", {"title": T, "featured": "yes"})
    assert validate_item("project", {"title": T, "featured": True}) == []


def test_info_email_github_rules():
    assert validate_info({"email": "a@b.c", "github": "https://github.com/x"}) == []
    assert validate_info({"email": "", "github": ""}) == []
    assert validate_info({"email": "no-at-sign"})
    assert validate_info({"github": "javascript:alert(1)"})
