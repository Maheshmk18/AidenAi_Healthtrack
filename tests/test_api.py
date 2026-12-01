"""Tests for the single-patient symptom API."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from pymongo.errors import PyMongoError

from app import routes
from app.main import app


class FakeCursor:
    """Provide the cursor sorting interface used by the history endpoint."""

    def __init__(self, documents: list[dict[str, Any]]) -> None:
        """Store documents before sorting."""
        self.documents = documents

    def sort(self, field: str, direction: int) -> "FakeCursor":
        """Sort documents by the requested field and direction."""
        self.documents.sort(
            key=lambda document: document[field],
            reverse=direction < 0,
        )
        return self

    def __iter__(self):
        """Iterate through documents in their sorted order."""
        return iter(self.documents)


class FakeCollection:
    """Store symptom documents in memory for API tests."""

    def __init__(self) -> None:
        """Initialize an empty in-memory collection."""
        self.documents: list[dict[str, Any]] = []
        self.fail_requests = False

    def insert_one(self, document: dict[str, Any]) -> None:
        """Store a copy of a symptom log."""
        if self.fail_requests:
            raise PyMongoError("Database is unavailable.")
        self.documents.append(document.copy())

    def find(self, query: dict[str, Any]) -> FakeCursor:
        """Return symptom documents matching a patient ID."""
        if self.fail_requests:
            raise PyMongoError("Database is unavailable.")
        documents = [
            document.copy()
            for document in self.documents
            if document["patient_id"] == query["patient_id"]
        ]
        return FakeCursor(documents)


@pytest.fixture
def api_client(monkeypatch: pytest.MonkeyPatch):
    """Provide a test client using an isolated symptom collection."""
    collection = FakeCollection()
    monkeypatch.setattr(routes, "get_symptom_collection", lambda: collection)
    monkeypatch.setattr(routes, "get_patient_id", lambda: "patient-001")
    with TestClient(app) as client:
        yield client, collection


def symptom_payload(
    description: str = "Headache",
    severity: int = 4,
    timestamp: str = "2026-12-01T08:00:00Z",
) -> dict[str, object]:
    """Return a valid JSON symptom payload."""
    return {
        "patient_id": "patient-001",
        "symptom_description": description,
        "severity": severity,
        "timestamp": timestamp,
    }


def test_get_patient_config_returns_single_patient_id(api_client: Any) -> None:
    """Expose the ID configured for this single-patient tracker."""
    client, _ = api_client

    response = client.get("/api/patient")

    assert response.status_code == 200
    assert response.json() == {"patient_id": "patient-001"}


def test_create_symptom_returns_success_message(api_client: Any) -> None:
    """Save a valid symptom and return a confirmation."""
    client, collection = api_client

    response = client.post("/api/symptoms", json=symptom_payload())

    assert response.status_code == 201
    assert response.json()["symptom_description"] == "Headache"
    assert response.json()["severity"] == 4
    assert response.json()["message"] == "Symptom log created successfully."
    assert len(collection.documents) == 1


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (symptom_payload(description=" "), "blank"),
        (symptom_payload(severity=11), "less than or equal to 10"),
    ],
)
def test_create_symptom_returns_validation_error(
    api_client: Any,
    payload: dict[str, object],
    message: str,
) -> None:
    """Return a validation error and do not store invalid data."""
    client, collection = api_client

    response = client.post("/api/symptoms", json=payload)

    assert response.status_code == 422
    assert message in str(response.json()["detail"])
    assert collection.documents == []


def test_create_symptom_rejects_different_patient_id(api_client: Any) -> None:
    """Prevent logging symptoms for a patient other than the configured one."""
    client, collection = api_client
    payload = symptom_payload()
    payload["patient_id"] = "another-patient"

    response = client.post("/api/symptoms", json=payload)

    assert response.status_code == 404
    assert collection.documents == []


def test_history_returns_five_logs_in_timestamp_order(api_client: Any) -> None:
    """Retrieve five entries oldest-first even when saved out of order."""
    client, collection = api_client
    timestamps = [
        f"2026-12-01T{hour:02d}:00:00Z"
        for hour in range(8, 13)
    ]

    for index, timestamp in enumerate(reversed(timestamps), start=1):
        response = client.post(
            "/api/symptoms",
            json=symptom_payload(
                description=f"Symptom {index}",
                severity=index,
                timestamp=timestamp,
            ),
        )
        assert response.status_code == 201

    response = client.get("/api/patients/patient-001/symptoms")

    assert response.status_code == 200
    logs = response.json()
    returned_timestamps = [log["timestamp"] for log in logs]
    assert len(collection.documents) == 5
    assert len(logs) == 5
    assert len(set(returned_timestamps)) == 5
    assert returned_timestamps == sorted(returned_timestamps)
    assert [log["symptom_description"] for log in logs] == [
        f"Symptom {index}" for index in range(5, 0, -1)
    ]


def test_history_rejects_different_patient_id(api_client: Any) -> None:
    """Return not found for a patient ID outside this tracker."""
    client, _ = api_client

    response = client.get("/api/patients/another-patient/symptoms")

    assert response.status_code == 404


@pytest.mark.parametrize("method", ["POST", "GET"])
def test_database_failure_returns_service_unavailable(
    api_client: Any,
    method: str,
) -> None:
    """Report database errors clearly for both API operations."""
    client, collection = api_client
    collection.fail_requests = True

    if method == "POST":
        response = client.post("/api/symptoms", json=symptom_payload())
    else:
        response = client.get("/api/patients/patient-001/symptoms")

    assert response.status_code == 503
    assert "Symptom storage is unavailable" in response.json()["detail"]
