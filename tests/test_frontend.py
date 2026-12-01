"""Tests for static frontend delivery."""

from fastapi.testclient import TestClient

from app.main import app


def test_homepage_serves_symptom_and_history_views() -> None:
    """Serve the symptom form first and provide a separate history view."""
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "HealthTrack | Symptom tracker" in response.text
    assert 'id="patient-form"' not in response.text
    assert 'id="create-patient-button"' not in response.text
    assert "Copy patient ID" not in response.text
    assert response.text.index('id="symptom-nav"') < response.text.index('id="history-nav"')
    assert 'id="sidebar-toggle"' in response.text
    assert 'id="symptom-form"' in response.text
    assert 'id="save-button"' in response.text
    assert 'id="history-panel"' in response.text
    assert 'id="trend-card"' in response.text


def test_dashboard_assets_are_served() -> None:
    """Serve the JavaScript and stylesheet for the tracker."""
    with TestClient(app) as client:
        script = client.get("/dashboard.js")
        stylesheet = client.get("/style.css")

    assert script.status_code == 200
    assert "textContent" in script.text
    assert "renderSeverityTrend" in script.text
    assert "setSidebarCollapsed" in script.text
    assert stylesheet.status_code == 200
    assert ".dashboard.sidebar-collapsed" in stylesheet.text
    assert ".save-button" in stylesheet.text
