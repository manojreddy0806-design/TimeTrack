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
        return jsonify({"app": "ok", "database": kind, "status": "unreachable", "reason": _reason(error)}), 503
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"app": "ok", "database": kind, "status": "needs an update"}), 503
    return jsonify({"app": "ok", "database": kind, "status": "ok"})


def _reason(error):
    text = str(error).lower()
    if "translate host name" in text:
        return "address not found"
    if "password authentication" in text or "role" in text:
        return "login refused"
    if "timeout" in text or "timed out" in text:
        return "timed out"
    if "refused" in text or "closed the connection" in text:
        return "connection refused"
    if "unable to open database file" in text:
        return "no database configured"
    return "other"
