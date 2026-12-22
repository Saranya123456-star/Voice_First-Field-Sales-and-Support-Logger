from datetime import date
from services.date_service import resolve_relative_date


def test_next_weekday_uses_first_weekday_after_reference():
    assert resolve_relative_date("next Tuesday", date(2026, 12, 22)) == date(2026, 12, 29)


def test_tomorrow():
    assert resolve_relative_date("tomorrow", date(2026, 12, 22)) == date(2026, 12, 23)


def test_missing_date():
    assert resolve_relative_date(None, date(2026, 12, 22)) is None


def test_spoken_number_relative_date():
    assert resolve_relative_date("in three days", date(2026, 12, 22)) == date(2026, 12, 25)
