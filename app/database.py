"""MongoDB connection helpers for symptom log storage."""

import os
from pathlib import Path
from typing import Any

from pymongo import MongoClient
from pymongo.collection import Collection

_client: MongoClient[dict[str, Any]] | None = None
_client_uri: str | None = None


def load_local_environment() -> None:
    """Load MongoDB settings from the root .env file without overriding the shell."""
    environment_file = Path(__file__).resolve().parent.parent / ".env"
    if not environment_file.exists():
        return

    for line in environment_file.read_text(encoding="utf-8").splitlines():
        stripped_line = line.strip()
        if not stripped_line or stripped_line.startswith("#"):
            continue

        key, separator, value = stripped_line.partition("=")
        if not separator or key.strip() not in {
            "MONGODB_URI",
            "MONGODB_DATABASE",
            "HEALTHTRACK_PATIENT_ID",
        }:
            continue

        cleaned_value = value.strip()
        if len(cleaned_value) >= 2 and cleaned_value[0] == cleaned_value[-1]:
            if cleaned_value[0] in {"'", '"'}:
                cleaned_value = cleaned_value[1:-1]
        os.environ.setdefault(key.strip(), cleaned_value)


def get_symptom_collection() -> Collection[dict[str, Any]]:
    """Return the symptom collection configured for this application."""
    global _client, _client_uri

    load_local_environment()
    uri = os.getenv("MONGODB_URI")
    database_name = os.getenv("MONGODB_DATABASE")
    if not uri or not database_name:
        raise RuntimeError(
            "Set MONGODB_URI and MONGODB_DATABASE before using the symptom API."
        )

    if _client is None or _client_uri != uri:
        if _client is not None:
            _client.close()
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True)
        _client_uri = uri

    return _client[database_name]["symptom_logs"]


def get_patient_id() -> str:
    """Return the configured patient ID, using a stable default for the demo."""
    load_local_environment()
    return os.getenv("HEALTHTRACK_PATIENT_ID", "patient-001").strip() or "patient-001"


def close_mongo_connection() -> None:
    """Close the cached MongoDB client when the application shuts down."""
    global _client, _client_uri

    if _client is not None:
        _client.close()
        _client = None
        _client_uri = None
