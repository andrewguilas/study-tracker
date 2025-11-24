from datetime import datetime
from zoneinfo import ZoneInfo


def get_local_start_and_now(config: dict):
    """
    From the config, compute:
      - timezone object
      - start_local: start_date at local midnight
      - now_local:   current local datetime

    Returns (start_local, now_local, tz).
    """
    tz = ZoneInfo(config["timezone"])

    start_local = datetime.strptime(config["start_date"], "%Y-%m-%d").replace(
        tzinfo=tz,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    now_local = datetime.now(tz)

    return start_local, now_local, tz


def generate_month_ranges_local(start_local: datetime, end_local: datetime):
    """
    Generate [start, end) month ranges in the given local timezone.

    Both start_local and end_local must be timezone-aware datetimes.
    """
    if start_local.tzinfo is None or end_local.tzinfo is None:
        raise ValueError("start_local and end_local must be timezone-aware datetimes.")

    ranges: list[tuple[datetime, datetime]] = []
    current_start = start_local.replace(hour=0, minute=0, second=0, microsecond=0)

    while current_start < end_local:
        year = current_start.year
        month = current_start.month

        if month == 12:
            next_month = current_start.replace(
                year=year + 1,
                month=1,
                day=1,
                hour=0,
                minute=0,
                second=0,
                microsecond=0,
            )
        else:
            next_month = current_start.replace(
                year=year,
                month=month + 1,
                day=1,
                hour=0,
                minute=0,
                second=0,
                microsecond=0,
            )

        current_end = min(next_month, end_local)
        ranges.append((current_start, current_end))
        current_start = next_month

    return ranges
