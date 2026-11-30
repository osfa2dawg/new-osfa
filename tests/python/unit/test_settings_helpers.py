"""Env parsing in new_osfa/settings.py — these gate DEBUG and the HTTPS/HSTS settings."""
import pytest

from new_osfa.settings import env_bool, env_int, env_list


@pytest.mark.parametrize("raw", ["1", "true", "TRUE", " yes ", "on"])
def test_env_bool_truthy(monkeypatch, raw):
    monkeypatch.setenv("X_FLAG", raw)
    assert env_bool("X_FLAG") is True


@pytest.mark.parametrize("raw", ["0", "false", "no", "off", "", "garbage"])
def test_env_bool_falsy(monkeypatch, raw):
    monkeypatch.setenv("X_FLAG", raw)
    assert env_bool("X_FLAG", default=True) is False


def test_env_bool_unset_uses_default(monkeypatch):
    monkeypatch.delenv("X_FLAG", raising=False)
    assert env_bool("X_FLAG", default=True) is True


def test_env_list_trims_and_drops_blanks(monkeypatch):
    monkeypatch.setenv("X_LIST", " a.com, ,b.com ,")
    assert env_list("X_LIST") == ["a.com", "b.com"]


def test_env_list_default(monkeypatch):
    monkeypatch.delenv("X_LIST", raising=False)
    assert env_list("X_LIST", "x,y") == ["x", "y"]


@pytest.mark.parametrize("raw,expected", [("42", 42), (" 7 ", 7), ("", 5)])
def test_env_int(monkeypatch, raw, expected):
    monkeypatch.setenv("X_INT", raw)
    assert env_int("X_INT", 5) == expected
