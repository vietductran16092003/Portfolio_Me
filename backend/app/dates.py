"""Ngày giờ theo múi giờ Việt Nam và cảnh báo hạn nộp."""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from .statuses import DEFAULT_STATUS

VN = ZoneInfo("Asia/Ho_Chi_Minh")
SOON_DAYS = 3


def today_vn(now: datetime | None = None) -> date:
    """Ngày hôm nay ở Việt Nam. `now` là datetime có múi giờ (mặc định: bây giờ)."""
    return (now or datetime.now(timezone.utc)).astimezone(VN).date()


def deadline_state(deadline: date | None, status: str, today: date) -> str | None:
    """"soon" nếu hạn trong 0..3 ngày tới, "overdue" nếu đã qua; chỉ áp cho job chưa nộp (Đã lưu)."""
    if deadline is None or status != DEFAULT_STATUS:
        return None
    if deadline < today:
        return "overdue"
    return "soon" if (deadline - today).days <= SOON_DAYS else None
