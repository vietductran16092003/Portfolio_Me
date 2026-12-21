import json
import pathlib

import pytest

from app.db import run
from app.validate import validate_info, validate_item
from seed import load

SEED = pathlib.Path("/database/seed_content.json")


@pytest.fixture(scope="module")
def seed_data():
    return json.loads(SEED.read_text(encoding="utf-8"))


def _is_cell(v) -> bool:
    return isinstance(v, dict) and bool(v) and set(v) <= {"vi", "en"}


def _empty(x) -> bool:
    return not (x.strip() if isinstance(x, str) else x)


def _cells(value, path=""):
    if _is_cell(value):
        yield path, value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from _cells(v, f"{path}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _cells(v, f"{path}[{i}]")


def test_every_text_leaf_has_both_languages(seed_data):
    bad = [p for p, c in _cells(seed_data) if _empty(c.get("vi")) or _empty(c.get("en"))]
    assert bad == []


def test_seed_json_passes_validate(seed_data):
    assert validate_info(seed_data["info"]) == []
    for kind, items in seed_data["items"].items():
        for it in items:
            assert validate_item(kind, it) == [], (kind, it)


def test_item_counts(seed_data):
    counts = {k: len(v) for k, v in seed_data["items"].items()}
    assert counts == {"direction": 5, "intern_project": 4, "project": 6, "experience": 2, "education": 3}


def test_featured_projects_match_original(seed_data):
    feat = [p["title"]["vi"] for k in ("intern_project", "project") for p in seed_data["items"][k] if p.get("featured")]
    assert sorted(feat) == sorted(["Avatar Platform", "ECO ARCH – website công ty kiến trúc", "Security Pipeline Image"])


def test_tech_tags_are_plain_lists(seed_data):
    for k in ("direction", "intern_project", "project"):
        for it in seed_data["items"][k]:
            assert all(isinstance(t, str) for t in it["tags"])


def test_seed_loads_and_is_idempotent(app):
    with app.app_context():
        n = load(str(SEED))
        assert n == 20
        assert load(str(SEED)) == 0
        assert run("SELECT count(*) AS c FROM items", fetch="one")["c"] == 20
        assert load(str(SEED), reset=True) == 20
        assert run("SELECT count(*) AS c FROM items", fetch="one")["c"] == 20
        pos = [r["position"] for r in run("SELECT position FROM items WHERE kind='project' ORDER BY position")]
        assert pos == list(range(6))
