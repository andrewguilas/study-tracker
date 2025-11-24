import json
import os
from pathlib import Path

from dotenv import load_dotenv

CONFIG_PATH = Path("config.json")


def load_env_variables():
    """
    Load environment variables from .env and return a dict with the API token.
    """
    load_dotenv()
    api_token = os.getenv("TOGGL_API_TOKEN")

    if not api_token:
        raise ValueError("Missing TOGGL_API_TOKEN. Add it to your .env file.")

    return {"api_token": api_token}


def load_config_file():
    """
    Load JSON config from config.json and validate required fields.
    """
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
    """
    Merge env-based secrets and file-based config into a single dict.
    """
    env = load_env_variables()
    cfg = load_config_file()
    return {**cfg, **env}
