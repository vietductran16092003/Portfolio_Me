from datetime import date, datetime, timezone

import pytest

from app.dates import deadline_state, today_vn

TODAY = date(2026, 12, 20)


def test_today_vn_uses_vietnam_timezone():
    assert today_vn(datetime(2026, 12, 31, 17, 30, tzinfo=timezone.utc)) == date(2027, 1, 1)
    assert today_vn(datetime(2026, 12, 31, 16, 59, tzinfo=timezone.utc)) == date(2026, 12, 31)


def test_today_vn_default_returns_a_date():
    assert isinstance(today_vn(), date)


@pytest.mark.parametrize("deadline,expected", [
    (date(2026, 12, 20), "soon"),     # hôm nay
    (date(2026, 12, 23), "soon"),     # +3 ngày
    (date(2026, 12, 24), None),       # +4 ngày
    (date(2026, 12, 19), "overdue"),  # hôm qua
    (None, None),
])
def test_deadline_state_for_saved_job(deadline, expected):
    assert deadline_state(deadline, "Đã lưu", TODAY) == expected


@pytest.mark.parametrize("status", ["Đã nộp", "Đang xét", "Phỏng vấn", "Offer", "Từ chối", "Rút"])
def test_no_warning_unless_saved(status):
    assert deadline_state(date(2026, 12, 19), status, TODAY) is None
    assert deadline_state(date(2026, 12, 20), status, TODAY) is None
