"""Tests for MongoDB connection configuration."""

from typing import Any

import pytest

from app import database


class FakeMongoClient:
    """Capture MongoClient options without opening a network connection."""

    def __init__(self, uri: str, **options: Any) -> None:
        """Store connection options and collection selections."""
        self.uri = uri
        self.options = options
        self.selections: list[str] = []
        self.closed = False

    def __getitem__(self, name: str) -> "FakeMongoClient":
        """Record a database or collection selection."""
        self.selections.append(name)
        return self

    def close(self) -> None:
        """Record that this client was closed."""
        self.closed = True


def reset_client(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clear the cached Mongo client before a database test."""
    monkeypatch.setattr(database, "_client", None)
    monkeypatch.setattr(database, "_client_uri", None)


def test_mongodb_client_uses_timezone_aware_collection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use timezone-aware datetimes and select symptom_logs."""
    reset_client(monkeypatch)
    monkeypatch.setattr(database, "load_local_environment", lambda: None)
    monkeypatch.setattr(database, "MongoClient", FakeMongoClient)
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGODB_DATABASE", "healthtrack")

    database.get_symptom_collection()

    assert isinstance(database._client, FakeMongoClient)
    assert database._client.options["tz_aware"] is True
    assert database._client.selections == ["healthtrack", "symptom_logs"]


def test_database_configuration_is_required(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Raise a clear error if MongoDB settings are missing."""
    reset_client(monkeypatch)
    monkeypatch.setattr(database, "load_local_environment", lambda: None)
    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.delenv("MONGODB_DATABASE", raising=False)

    with pytest.raises(RuntimeError, match="MONGODB_URI and MONGODB_DATABASE"):
        database.get_symptom_collection()


def test_get_patient_id_uses_default_and_environment_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use a stable default ID and accept an explicit environment value."""
    monkeypatch.setattr(database, "load_local_environment", lambda: None)
    monkeypatch.delenv("HEALTHTRACK_PATIENT_ID", raising=False)
    assert database.get_patient_id() == "patient-001"

    monkeypatch.setenv("HEALTHTRACK_PATIENT_ID", "single-user")
    assert database.get_patient_id() == "single-user"


def test_close_mongo_connection_closes_and_clears_cached_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Close the cached client and reset its connection URI."""
    client = FakeMongoClient("mongodb://localhost:27017")
    monkeypatch.setattr(database, "_client", client)
    monkeypatch.setattr(database, "_client_uri", client.uri)

    database.close_mongo_connection()

    assert client.closed is True
    assert database._client is None
    assert database._client_uri is None
