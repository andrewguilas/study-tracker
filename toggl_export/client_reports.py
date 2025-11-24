import requests
from datetime import datetime


def build_auth(api_token: str):
    """
    Build Basic Auth tuple for Toggl Track.
    Toggl requires (token, "api_token").
    """
    return (api_token, "api_token")


def fetch_time_entries_reports_range(
    api_token: str,
    workspace_id: int | str,
    start_utc: datetime,
    end_utc: datetime,
    page_size: int = 200,
):
    """
    Fetch ALL time entries for a given [start_utc, end_utc] range from the
    Toggl Reports API v3, handling pagination via X-Next-ID / X-Next-Row-Number
    headers (sent back as first_id / first_row_number).

    - start_utc, end_utc: timezone-aware UTC datetimes
    - Returns: list of time entry dicts
    """
    if start_utc.tzinfo is None or end_utc.tzinfo is None:
        raise ValueError("start_utc and end_utc must be timezone-aware UTC datetimes.")

    url = f"https://api.track.toggl.com/reports/api/v3/workspace/{workspace_id}/search/time_entries"

    all_entries: list[dict] = []
    page_index = 0

    # date-only strings (YYYY-MM-DD)
    start_date_str = start_utc.date().isoformat()
    end_date_str = end_utc.date().isoformat()

    first_id: int | None = None
    first_row_number: int | None = None

    while True:
        page_index += 1

        payload: dict = {
            "start_date": start_date_str,
            "end_date": end_date_str,
            "page_size": page_size,
            "enrich_response": True,
        }

        if first_id is not None and first_row_number is not None:
            payload["first_id"] = first_id
            payload["first_row_number"] = first_row_number

        response = requests.post(url, auth=build_auth(api_token), json=payload)

        if response.status_code != 200:
            raise RuntimeError(
                f"Reports API error {response.status_code}: {response.text}"
            )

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
