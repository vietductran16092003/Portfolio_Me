from app.i18n import localize


def test_picks_requested_language():
    assert localize({"vi": "Xin chào", "en": "Hello"}, "en") == "Hello"


def test_falls_back_to_vi_when_en_blank():
    assert localize({"vi": "Xin chào", "en": "  "}, "en") == "Xin chào"
    assert localize({"vi": "Xin chào"}, "en") == "Xin chào"


def test_unknown_lang_is_vi():
    assert localize({"vi": "Xin chào", "en": "Hello"}, "fr") == "Xin chào"


def test_lists_and_nesting():
    data = {"tags": ["Docker"], "highlights": {"vi": ["a"], "en": []}}
    assert localize(data, "en") == {"tags": ["Docker"], "highlights": ["a"]}


def test_neutral_dict_recurses():
    data = {"value": "8", "label": {"vi": "tháng", "en": "months"}}
    assert localize(data, "en") == {"value": "8", "label": "months"}


def test_both_empty_gives_empty():
    assert localize({"vi": "", "en": ""}, "en") == ""
    assert localize({"vi": [], "en": []}, "en") == []


def test_list_of_objects():
    data = [{"label": {"vi": "a", "en": "b"}}, {"label": {"vi": "c", "en": ""}}]
    assert localize(data, "en") == [{"label": "b"}, {"label": "c"}]


def test_english_only_cell_shows_on_vietnamese_page():
    assert localize({"vi": "", "en": "Hello"}, "vi") == "Hello"
    assert localize({"vi": [], "en": ["a"]}, "vi") == ["a"]
