import json
import os
from pathlib import Path
from datetime import datetime, timedelta, timezone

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
# Basic Toggl API Client
# ============================

def build_auth(api_token):
    # Toggl Track requires Basic Auth: (token, "api_token")
    return (api_token, "api_token")


def fetch_time_entries_page(api_token, start_iso, end_iso, page=1, page_size=200):
    """
    Fetch ONE page of time entries from Toggl v9 "me" endpoint.
    """
    url = "https://api.track.toggl.com/api/v9/me/time_entries"

    params = {
        "start_date": start_iso,
        "end_date": end_iso,
        "page": page,
        "page_size": page_size,
    }

    response = requests.get(url, auth=build_auth(api_token), params=params)

    if response.status_code != 200:
        raise RuntimeError(
            f"Toggl API error {response.status_code}: {response.text}"
        )

    return response.json()


def fetch_time_entries_range(api_token, start_iso, end_iso, page_size=200):
    """
    Fetch ALL time entries for a given [start_iso, end_iso] range,
    handling pagination until no more pages remain.
    """
    all_entries = []
    page = 1

    while True:
        entries = fetch_time_entries_page(
            api_token=api_token,
            start_iso=start_iso,
            end_iso=end_iso,
            page=page,
            page_size=page_size,
        )

        batch_count = len(entries)
        print(f"Fetched page {page} with {batch_count} entries.")

        if not entries:
            break

        all_entries.extend(entries)

        if batch_count < page_size:
            # Last page
            break

        page += 1

    print(f"Total entries fetched for range: {len(all_entries)}")
    return all_entries


# ============================
# Main
# ============================

def main():
    config = load_config()

    print("Configuration loaded successfully.")
    print("Testing Toggl API connection using paginated range fetch...")

    # Use a recent 7-day window to avoid any historical limits on the test.
    now_utc = datetime.now(timezone.utc)
    seven_days_ago = now_utc - timedelta(days=7)

    start_iso = seven_days_ago.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    end_iso = now_utc.replace(microsecond=0).isoformat()

    print(f"- Test start_date (UTC): {start_iso}")
    print(f"- Test end_date (UTC):   {end_iso}")

    entries = fetch_time_entries_range(
        api_token=config["api_token"],
        start_iso=start_iso,
        end_iso=end_iso,
        page_size=200,
    )

    print(f"Paginated fetch returned {len(entries)} entries in total.")
    if entries:
        sample = entries[0]
        print("Sample entry keys:", list(sample.keys()))

    print("Pagination logic works. Next steps: chunked fetching from Aug 2023 to today and DataFrame creation.")


if __name__ == "__main__":
    main()
