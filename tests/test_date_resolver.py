"""
Tests for the date resolver helpers: check_month, get_next_month and safe_date.
Expected values are typed by hand, never computed with the function's own logic.
"""

from datetime import date

import pytest

from app.ingestion.date_resolver import (
    check_month,
    date_interpreter,
    get_next_month,
    month_lookup,
    safe_date,
)
from app.schemas.models import DateResolverIn, DateResolverOut


@pytest.mark.parametrize(
    "args, expected",
    [
    ((2027, 2), 28),
    ((2028, 2), 29),
    ((1900, 2), 28),
    ((2000, 2), 29),
    ((2026, 4), 30),
    ((2026, 10), 31),
    ((2026, 12), 31),
    ],
)
def test_check_month_valid(args, expected):
    """check_month returns the number of days in a month."""
    assert check_month(*args) == expected


@pytest.mark.parametrize(
    "args",
    [
        ((2026, 13)),
        ((2026, 0)),
    ],
    )
def test_check_month_invalid(args):
    """check_month raises ValueError for a month outside 1 to 12."""
    with pytest.raises(ValueError):
        check_month(*args)

@pytest.mark.parametrize(
    "args, expected",
    [
        ((2026, 1),(2026, 2)),
        ((2026, 10),(2026, 11)),
        ((2026, 11),(2026, 12)),
        ((2026, 12),(2027, 1)),
    ],
)
def test_get_next_month(args, expected):
    """get_next_month returns the following (year, month), rolling December into January."""
    assert get_next_month(*args) == expected


@pytest.mark.parametrize(
    "args, expected",
    [
        ((2026, 10, 21), date(2026, 10, 21)),
        ((2027, 2, 28), date(2027, 2, 28)),
        ((2027, 12, 31), date(2027, 12, 31)),
        ((2028, 2, 29), date(2028, 2, 29)),
        ((2027, 2, 29), None),
        ((1900, 2, 29), None),
        ((2027, 2, 30), None),
        ((2027, 4, 31), None),
        ((2027, 13, 1), None),
        ((2027, 1, 0), None),
    ],
)
def test_safe_date(args, expected):
    """safe_date builds a real date, and returns None for any date that does not exist."""
    assert safe_date(*args) == expected


@pytest.mark.parametrize(
    "word, expected",
    [
        ("february", 2),
        ("feb", 2),
        ("sept", 9),
        ("sep", 9),
        ("may", 5),
        ("dec", 12),
        ("foo", None),
        ("", None),
        ("Feb", None),
    ],
)
def test_month_lookup(word, expected):
    """month_lookup maps a cleaned month name to 1-12, and returns None for anything else."""
    assert month_lookup(word) == expected
    
    
@pytest.mark.parametrize(
    "phrase, meeting_date, expected_date, has_note",
    [
        ("end of the month", date(2026, 10, 21), date(2026, 10, 31), True),
        ("next Friday", date(2026, 10, 21), date(2026, 10, 23), True),
        ("Wednesday", date(2026, 10, 21), date(2026, 10, 28), True),
        ("20 Feb 2027", date(2026, 10, 21), date(2027, 2, 20), False),
        ("the 25th", date(2026, 10, 21), date(2026, 10, 25), True),
        ("the 10th", date(2026, 10, 21), date(2026, 11, 10), True),
        ("20 Feb", date(2026, 10, 21), date(2027, 2, 20), True),
        ("end of the month", date(2028, 2, 10), date(2028, 2, 29), True),
        ("the 5th", date(2026, 12, 20), date(2027, 1, 5), True),
        ("30 Feb", date(2026, 10, 21), None, True),
        ("next week", date(2026, 10, 21), None, True),
        ("after 3eed", date(2026, 10, 21), None, True),
        ("soon", date(2026, 10, 21), None, True),
        ("next month", date(2026, 10, 21), None, True),
        ("end of next month", date(2026, 12, 20), date(2027, 1, 31), True),
        (None, date(2026, 10, 21), None, True),
        ("", date(2026, 10, 21), None, True),
        (" ", date(2026, 10, 21), None, True),
        ("29 Feb", date(2026, 10, 21), None, True),
        ("29 Feb", date(2027, 10, 21), date(2028, 2, 29), True),
        ("29 Feb 2027", date(2026, 10, 21), None, True),
        (" NEXT Friday ", date(2026, 10, 21), date(2026, 10, 23), True),
        ("20 feb", date(2026, 10, 21), date(2027, 2, 20), True),
        ("20 Feb", date(2027, 1, 10), date(2027, 2, 20), True),
        ("the 40th", date(2026, 10, 21), None, True),
        ("20 Foo", date(2026, 10, 21), None, True),
        ("gibberish", date(2026, 10, 21), None, True),
    ],
    ids=[
        "end_of_month_oct",
        "next_friday",
        "weekday_wednesday",
        "explicit_date_no_note",
        "day_of_month_25th",
        "day_of_month_10th_next_month",
        "month_day_rolls_next_year",
        "end_of_month_leap_feb",
        "day_of_month_5th_year_rollover",
        "invalid_date_30_feb",
        "vague_next_week",
        "unhandled_holiday_after_3eed",
        "vague_soon",
        "vague_next_month",
        "end_of_next_month_year_rollover",
        "phrase_none",
        "phrase_empty_string",
        "phrase_whitespace_only",
        "leap_day_non_leap_window",
        "leap_day_resolves_to_2028",
        "explicit_invalid_leap_day_2027",
        "dirty_whitespace_and_case",
        "lowercase_month_name",
        "month_day_same_year_upcoming",
        "invalid_day_40th",
        "unknown_month_token",
        "gibberish_input",
    ],
)
def test_date_interpreter(phrase, meeting_date, expected_date, has_note):
    """date_interpreter returns the expected due date, and a note exactly when it assumed or refused."""
    result = date_interpreter(DateResolverIn(date_phrase=phrase, meeting_date=meeting_date))
    assert result.due_date == expected_date
    assert (result.note is not None) == has_note
