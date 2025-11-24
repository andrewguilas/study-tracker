from toggl_export.config import load_config
from toggl_export.pipeline import fetch_all_time_entries


def main():
    config = load_config()
    all_entries = fetch_all_time_entries(config)

    print("\n================================")
    print(f"Pipeline finished. Entries fetched: {len(all_entries)}")
    print("Next step: convert entries to a pandas DataFrame and export CSV for Tableau.")


if __name__ == "__main__":
    main()
