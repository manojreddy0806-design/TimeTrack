"""Visitors get a clear message when the database is down or they try too often."""
import pytest

from backend.config import Config


@pytest.fixture
def client_for(monkeypatch):
    monkeypatch.setattr(Config, "SQLALCHEMY_ENGINE_OPTIONS", {})
    monkeypatch.setattr(Config, "SECRET_KEY", "test-only-key-that-is-long-enough-1234")
    monkeypatch.delenv("FLASK_ENV", raising=False)
    from backend.app import create_app

    def make(url):
        monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", url)
        return create_app().test_client()
    return make


def test_health_is_ok_with_a_working_database(client_for):
    response = client_for("sqlite:///:memory:").get("/api/health")
    assert (response.status_code, response.json["status"]) == (200, "ok")


def test_database_down_is_explained_without_private_details(client_for):
    client = client_for("postgresql://someuser:hidden-pass@localhost:1/none")
    response = client.get("/api/health")
    assert response.status_code == 503
    assert response.json["reason"] == "connection refused"
    assert "someuser" not in response.get_data(as_text=True)
    login = client.post("/api/stores/login", json={"username": "x", "password": "y"})
    assert login.status_code == 503 and "database is offline" in login.json["error"]


def test_too_many_logins_is_explained(client_for):
    client = client_for("sqlite:///:memory:")
    for _ in range(6):
        last = client.post("/api/stores/login", json={"username": "x", "password": "y"})
    assert "Too many login attempts" in last.json["error"]
