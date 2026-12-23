"""The demo company exists only when asked for, and its logins work."""
import pytest

from backend.config import Config


@pytest.fixture
def start(monkeypatch, tmp_path):
    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setattr(Config, "SQLALCHEMY_ENGINE_OPTIONS", {})
    monkeypatch.setattr(Config, "SECRET_KEY", "test-only-key-that-is-long-enough-1234")
    from backend.app import create_app

    def run(password=None):
        if password is None:
            monkeypatch.delenv("DEMO_PASSWORD", raising=False)
        else:
            monkeypatch.setenv("DEMO_PASSWORD", password)
        return create_app()
    return run


def login(app, path, username, password):
    return app.test_client().post(path, json={"username": username, "password": password})


def counts(app):
    from backend.models import Employee, Manager, Store, Tenant
    with app.app_context():
        return [model.query.count() for model in (Tenant, Manager, Store, Employee)]


def test_nothing_is_created_by_default_or_with_a_weak_password(start):
    assert counts(start()) == [0, 0, 0, 0]
    assert counts(start("weak")) == [0, 0, 0, 0]


def test_demo_logins_work_and_restarts_do_not_duplicate(start):
    start("First-pass1")
    app = start("First-pass1")
    assert counts(app) == [1, 1, 1, 3]
    admin = login(app, "/api/stores/manager/login", "demoadmin", "First-pass1")
    assert admin.status_code == 200 and admin.json["role"] == "super-admin"
    assert login(app, "/api/stores/login", "demostore", "First-pass1").status_code == 200
    headers = {"Authorization": f"Bearer {admin.json['token']}"}
    assert len(app.test_client().get("/api/stores/", headers=headers).json) == 1


def test_changing_the_password_replaces_the_old_one(start):
    start("First-pass1")
    app = start("Second-pass2")
    for path, user in (("/api/stores/manager/login", "demoadmin"), ("/api/stores/login", "demostore")):
        assert login(app, path, user, "First-pass1").status_code == 401
        assert login(app, path, user, "Second-pass2").status_code == 200
