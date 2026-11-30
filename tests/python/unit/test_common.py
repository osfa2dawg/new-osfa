"""library/common.py — parsing helpers the request API relies on for form input."""
import pytest

from library import common


class TestParseIds:
    """The front end sends ids as a JSON string inside multipart form data,
    while JSON API clients send real lists. Both must come out as ints."""

    @pytest.mark.parametrize("value", [None, "", [], 0])
    def test_empty_values_give_empty_list(self, value):
        assert common.parse_ids(value) == []

    def test_json_string_list_from_form_data(self):
        assert common.parse_ids('["3", "17"]') == [3, 17]

    def test_json_number_list(self):
        assert common.parse_ids("[3, 17]") == [3, 17]

    def test_python_list_of_digit_strings(self):
        assert common.parse_ids(["3", "17"]) == [3, 17]

    def test_python_list_of_ints(self):
        assert common.parse_ids([3, 17]) == [3, 17]

    def test_single_digit_string(self):
        assert common.parse_ids("42") == [42]

    def test_json_quoted_single_id(self):
        assert common.parse_ids('"42"') == [42]

    def test_bare_int(self):
        assert common.parse_ids(42) == [42]

    def test_non_json_non_digit_string_is_passed_through(self):
        # Not an id; returned unchanged so the ORM filter simply matches nothing.
        assert common.parse_ids("abc") == ["abc"]


class TestNullableDate:
    @pytest.mark.parametrize("value", [None, ""])
    def test_blank_becomes_none(self, value):
        assert common.nullable_date(value) is None

    def test_value_passes_through(self):
        assert common.nullable_date("2026-03-01") == "2026-03-01"


def test_format_request_number_inserts_dash_after_year():
    assert common.format_request_number("20260042") == "2026-0042"


class TestGetNextRequestNumber:
    def test_increments_highest_number_for_year(self, make_request):
        make_request(number=20260007)
        make_request(number=20260012)
        make_request(number=20250099)  # other year is ignored

        assert common.get_next_request_number("2026") == "2026-0013"

    def test_highest_is_numeric_not_lexical(self, make_request):
        make_request(number=20260009)
        make_request(number=202600010)  # longer number sorts first lexically

        assert common.get_next_request_number("2026") == "2026-00011"

    @pytest.mark.xfail(strict=True, reason=(
        "BUG: with no requests for the year, max is 0 so the result is '1-' "
        "instead of a year-prefixed number like '2026-0001'."
    ))
    def test_first_request_of_year(self, db):
        assert common.get_next_request_number("2026") == "2026-0001"
