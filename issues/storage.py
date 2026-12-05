"""Small JSON-file persistence helpers for the DevTrack API."""
import json
from pathlib import Path

from django.conf import settings


def load_records(filename):
    """Load a list of records from a JSON file in the project directory."""
    path = Path(settings.BASE_DIR) / filename
    if not path.exists():
        return []

    with path.open("r", encoding="utf-8") as file:
        try:
            records = json.load(file)
        except json.JSONDecodeError:
            return []

    return records if isinstance(records, list) else []


def save_records(filename, records):
    """Write a list of records to a JSON file."""
    path = Path(settings.BASE_DIR) / filename
    with path.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2, ensure_ascii=False)
        file.write("\n")
