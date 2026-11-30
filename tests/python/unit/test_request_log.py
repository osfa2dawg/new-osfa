"""Audit log formatting in library/views.py."""
import re
from types import SimpleNamespace

from library.views import _append_request_log, _format_log_entry

TIMESTAMP = r"\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\]"


def test_entry_uses_uppercased_first_name():
    entry = _format_log_entry(SimpleNamespace(first_name="ada", username="alove"), ["status: C"])
    assert re.fullmatch(rf"ADA {TIMESTAMP}: status: C", entry)


def test_entry_falls_back_to_username():
    entry = _format_log_entry(SimpleNamespace(first_name="", username="alove"), ["x"])
    assert entry.startswith("ALOVE [")


def test_entry_without_user_is_system():
    assert _format_log_entry(None, ["x"]).startswith("SYSTEM [")


def test_multiple_changes_joined_and_empty_changes_described():
    assert _format_log_entry(None, ["a: 1", "b: 2"]).endswith(": a: 1, b: 2")
    assert _format_log_entry(None, []).endswith(": no changes")


def test_append_creates_then_appends_on_new_line(make_request):
    req = make_request()

    _append_request_log(req, None, ["first"])
    _append_request_log(req, None, ["second"])

    req.refresh_from_db()
    lines = req.log.splitlines()
    assert len(lines) == 2
    assert lines[0].endswith("first")
    assert lines[1].endswith("second")
