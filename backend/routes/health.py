"""Says whether the app can reach its database, without showing any private settings."""
from flask import Blueprint, jsonify
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from backend.database import db
from backend.models import Employee, Manager, Store, Tenant

bp = Blueprint("health", __name__)


@bp.get("")
def health():
    if db.engine.dialect.name == "sqlite":
        kind = "local file"
    else:
        kind = "postgresql"
    try:
        for model in (Tenant, Manager, Store, Employee):
            model.query.first()
    except OperationalError as error:
        db.session.rollback()
        return jsonify({"app": "ok", "database": kind, "status": "unreachable", "reason": _reason(error),
                        "provider": _provider()}), 503
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"app": "ok", "database": kind, "status": "needs an update"}), 503
    return jsonify({"app": "ok", "database": kind, "status": "ok"})


# Known driver messages and what they mean. Unknown ones stay "other" so nothing private leaks.
REASONS = (
    ("translate host name", "address not found"),
    ("tenant or user not found", "database paused or deleted"),
    ("endpoint", "database paused or disabled"),
    ("quota", "usage limit reached"),
    ("password authentication", "login refused"),
    ("does not exist", "database or user does not exist"),
    ("timeout", "timed out"),
    ("timed out", "timed out"),
    ("ssl connection has been closed", "host closed the connection"),
    ("closed the connection", "host closed the connection"),
    ("does not support ssl", "ssl not supported"),
    ("too many", "too many connections"),
    ("refused", "connection refused"),
    ("unable to open database file", "no database configured"),
)
HOSTS = ("render.com", "neon.tech", "supabase.co", "supabase.com", "railway", "amazonaws.com", "aivencloud.com")


def _reason(error):
    text = str(error.orig).lower()
    return next((meaning for phrase, meaning in REASONS if phrase in text), "other")


def _provider():
    host = db.engine.url.host or ""
    return next((name for name in HOSTS if name in host), "other")
