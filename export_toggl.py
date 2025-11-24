from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from toggl_export.config import load_config
from toggl_export.client_reports import fetch_time_entries_reports_range, build_auth

# ============================
# Date utilities
# ============================

def generate_month_ranges_local(start_local: datetime, end_local: datetime):
    """
    Generate [start, end) month ranges in the given local timezone.

    Both start_local and end_local must be timezone-aware datetimes.
    """
    if start_local.tzinfo is None or end_local.tzinfo is None:
        raise ValueError("start_local and end_local must be timezone-aware datetimes.")

    ranges = []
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


# ============================
# Main
# ============================

def main():
    config = load_config()

    tz = ZoneInfo(config["timezone"])

    # Parse start_date as a local date at midnight
    start_local = datetime.strptime(config["start_date"], "%Y-%m-%d").replace(
        tzinfo=tz,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    now_local = datetime.now(tz)

    print("Configuration loaded successfully.")
    print(f"- Workspace ID: {config['workspace_id']}")
    print(f"- Start date (local): {start_local}")
    print(f"- Now (local):        {now_local}")
    print(f"- Timezone:           {config['timezone']}")
    print("\nBuilding monthly ranges from start_date to now...")

    month_ranges_local = generate_month_ranges_local(start_local, now_local)
    print(f"Number of month ranges: {len(month_ranges_local)}")

    all_entries = []

    for idx, (range_start_local, range_end_local) in enumerate(month_ranges_local, start=1):
        # convert local range boundaries to UTC for the API
        start_utc = range_start_local.astimezone(timezone.utc).replace(microsecond=0)
        end_utc = range_end_local.astimezone(timezone.utc).replace(microsecond=0)

        print(
            f"\nRange {idx}/{len(month_ranges_local)}:"
            f" {start_utc.date().isoformat()} to {end_utc.date().isoformat()} (local month: {range_start_local.date()}–{range_end_local.date()})"
        )

        entries = fetch_time_entries_reports_range(
            api_token=config["api_token"],
            workspace_id=config["workspace_id"],
            start_utc=start_utc,
            end_utc=end_utc,
            page_size=200,
        )
        all_entries.extend(entries)

    print("\n==============================")
    print(f"Total entries fetched overall: {len(all_entries)}")

    if all_entries:
        starts = [e.get("start") for e in all_entries if e.get("start")]
        try:
            earliest = min(starts)
            latest = max(starts)
            print(f"Earliest entry start: {earliest}")
            print(f"Latest entry start:   {latest}")
        except ValueError:
            print("Could not determine earliest/latest start (no valid 'start' fields).")

    print("Full-range fetch via Reports API complete. Next: DataFrame + CSV export.")


if __name__ == "__main__":
    main()
