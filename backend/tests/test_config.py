import pytest

from app import create_app


@pytest.mark.parametrize("key", ["", "doi-thanh-chuoi-ngau-nhien-dai", "ngan-qua"])
def test_refuses_weak_secret_key(key):
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app({"SECRET_KEY": key})


def test_accepts_long_random_secret_key():
    assert create_app({"SECRET_KEY": "a" * 32 + "xyz"}) is not None
