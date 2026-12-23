"""Checks that secrets stay private and protected routes need a login."""
import pytest

from backend.config import Config


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
    monkeypatch.setattr(Config, "SQLALCHEMY_ENGINE_OPTIONS", {})
    monkeypatch.setattr(Config, "SECRET_KEY", "test-only-key-that-is-long-enough-1234")
    monkeypatch.delenv("FLASK_ENV", raising=False)
    from backend.app import create_app
    return create_app()


def test_debug_config_is_hidden_outside_development(app):
    assert app.test_client().get("/api/tenants/config/debug").status_code == 404


def test_debug_config_never_shows_the_key(app, monkeypatch):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "example-not-a-real-key")
    response = app.test_client().get("/api/tenants/config/debug")
    assert response.status_code == 200
    assert "example" not in response.get_data(as_text=True)


@pytest.mark.parametrize("path", ["/api/managers/", "/api/employees/", "/api/eod/", "/api/timeclock/today"])
def test_company_data_needs_a_login(app, path):
    assert app.test_client().get(path).status_code == 401


def test_reset_admin_password(app):
    from backend.models import create_manager, create_tenant, hash_password, verify_password
    with app.app_context():
        create_tenant("Demo", "owner@example.com", hash_password("Old-pass1"))
        from backend.models import Tenant
        tenant_id = Tenant.query.one().id
        create_manager(tenant_id, "Owner", "owner", "Old-pass1", is_super_admin=True)
        runner = app.test_cli_runner()
        weak = runner.invoke(args=["reset-admin-password", "owner@example.com", "--password", "weak"])
        assert weak.exit_code != 0
        done = runner.invoke(args=["reset-admin-password", "owner@example.com", "--password", "New-pass2"])
        assert done.exit_code == 0, done.output
        from backend.models import Manager
        assert verify_password("New-pass2", Manager.query.filter_by(username="owner").one().password)


@pytest.mark.parametrize("path", [
    "/api/stores/login",
    "/api/stores/manager/login",
    "/api/managers/super-admin/login",
    "/api/admins/login",
    "/api/tenants/login",
])
def test_repeated_logins_are_blocked(app, path):
    client = app.test_client()
    body = {"username": "x", "password": "y", "email": "x@example.com", "tenant_email": "x@example.com"}
    codes = [client.post(path, json=body).status_code for _ in range(6)]
    assert 429 not in codes[:5]
    assert codes[5] == 429


def test_app_starts_when_postgres_is_unreachable(app, monkeypatch):
    """Also catches a SQLAlchemy version that does not match the installed driver."""
    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", "postgresql://user:pass@localhost:1/none")
    from backend.app import create_app
    assert create_app().test_client().get("/").status_code == 200
