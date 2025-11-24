from datetime import timezone

from .date_ranges import get_local_start_and_now, generate_month_ranges_local
from .client_reports import fetch_time_entries_reports_range


def fetch_all_time_entries(config: dict) -> list[dict]:
    """
    Orchestrate fetching ALL time entries from the start_date in config
    up to now, chunked month-by-month in the local timezone.
    """

    start_local, now_local, tz = get_local_start_and_now(config)

    print("Configuration loaded successfully.")
    print(f"- Workspace ID: {config['workspace_id']}")
    print(f"- Start date (local): {start_local}")
    print(f"- Now (local):        {now_local}")
    print(f"- Timezone:           {config['timezone']}")

    print("\nBuilding monthly ranges from start_date to now...")
    month_ranges_local = generate_month_ranges_local(start_local, now_local)
    print(f"Number of month ranges: {len(month_ranges_local)}")

    all_entries: list[dict] = []

    for idx, (range_start_local, range_end_local) in enumerate(month_ranges_local, start=1):
        # Convert local range boundaries to UTC for the API
        start_utc = range_start_local.astimezone(timezone.utc).replace(microsecond=0)
        end_utc = range_end_local.astimezone(timezone.utc).replace(microsecond=0)

        print(
            f"\nRange {idx}/{len(month_ranges_local)}:"
            f" {start_utc.date().isoformat()} to {end_utc.date().isoformat()}"
            f" (local month: {range_start_local.date()}–{range_end_local.date()})"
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
            valid_starts = [s for s in starts if s is not None]
            earliest = min(valid_starts)
            latest = max(valid_starts)
            print(f"Earliest entry start: {earliest}")
            print(f"Latest entry start:   {latest}")
        except ValueError:
            print("Could not determine earliest/latest start (no valid 'start' fields).")

    print("\nFull-range fetch via Reports API complete.")

    return all_entries
