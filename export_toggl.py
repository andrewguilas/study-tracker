import json
import os
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
import requests

CONFIG_PATH = Path("config.json")


# ============================
# Config Loading
# ============================

def load_env_variables():
    load_dotenv()
    api_token = os.getenv("TOGGL_API_TOKEN")

    if not api_token:
        raise ValueError("Missing TOGGL_API_TOKEN. Add it to your .env file.")

    return {"api_token": api_token}


def load_config_file():
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Missing {CONFIG_PATH}. Copy config_example.json to config.json."
        )

    with open(CONFIG_PATH, "r") as f:
        data = json.load(f)

    required = ["workspace_id", "start_date", "timezone", "output_csv"]
    for r in required:
        if r not in data:
            raise ValueError(f"Missing required config field: {r}")

    return data


def load_config():
    env = load_env_variables()
    cfg = load_config_file()
    return {**cfg, **env}  # merge


# ============================
# Toggl Auth
# ============================

def build_auth(api_token):
    # Toggl Track requires Basic Auth: (token, "api_token")
    return (api_token, "api_token")


# ============================
# Reports API v3 client
# ============================

def fetch_time_entries_reports_range(
    api_token,
    workspace_id,
    start_utc: datetime,
    end_utc: datetime,
    page_size: int = 200,
):
    """
    Fetch ALL time entries for a given [start_utc, end_utc] range from the
    Toggl Reports API v3, handling pagination via X-Next-ID / X-Next-Row-Number
    headers (sent back as first_id / first_row_number).

    Response body is a LIST of time entry objects.
    """
    if start_utc.tzinfo is None or end_utc.tzinfo is None:
        raise ValueError("start_utc and end_utc must be timezone-aware UTC datetimes.")

    url = f"https://api.track.toggl.com/reports/api/v3/workspace/{workspace_id}/search/time_entries"

    all_entries = []
    page_index = 0

    # date-only strings
    start_date_str = start_utc.date().isoformat()
    end_date_str = end_utc.date().isoformat()

    first_id = None
    first_row_number = None

    while True:
        page_index += 1

        payload = {
            "start_date": start_date_str,
            "end_date": end_date_str,
            "page_size": page_size,
            "enrich_response": True,  # get as much detail as possible
        }

        if first_id is not None and first_row_number is not None:
            payload["first_id"] = first_id
            payload["first_row_number"] = first_row_number

        response = requests.post(url, auth=build_auth(api_token), json=payload)

        if response.status_code != 200:
            raise RuntimeError(
                f"Reports API error {response.status_code}: {response.text}"
            )

        # Response is a plain list of time entries
        data = response.json()
        if not isinstance(data, list):
            raise RuntimeError(
                f"Unexpected response type from Reports API: {type(data)}"
            )

        entries = data
        batch_count = len(entries)
        print(f"  Page {page_index}: fetched {batch_count} entries.")

        if not entries:
            break

        all_entries.extend(entries)

        # Pagination via headers
        headers = response.headers
        next_id = headers.get("X-Next-ID") or headers.get("X-Next-Id")
        next_row_number = headers.get("X-Next-Row-Number")

        if not next_id or not next_row_number:
            # No more pages
            break

        try:
            first_id = int(next_id)
            first_row_number = int(next_row_number)
        except ValueError:
            # If headers aren't parseable, stop to avoid looping forever
            break

    print(f"  Total entries for this range: {len(all_entries)}")
    return all_entries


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
