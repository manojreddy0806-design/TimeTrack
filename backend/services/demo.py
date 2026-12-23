"""Creates a demo company with made-up data, so the app can be tried without signing up."""
import os

from sqlalchemy.exc import SQLAlchemyError

from backend.auth import validate_password_strength
from backend.database import db
from backend.models import (Employee, Manager, Store, Tenant, create_employee, create_manager,
                            create_store, create_tenant, hash_password, update_manager, verify_password)

DEMO_EMAIL = "demo@example.com"
DEMO_ADMIN = "demoadmin"
DEMO_STORE = "demostore"


def ensure_demo_company():
    """Do nothing unless DEMO_PASSWORD is set. Safe to run on every start."""
    password = os.getenv("DEMO_PASSWORD", "").strip()
    if not password:
        return
    valid, message = validate_password_strength(password)
    if not valid:
        print(f"WARNING: Demo company not created. DEMO_PASSWORD: {message}")
        return
    try:
        _create_or_update(password)
    except (SQLAlchemyError, ValueError) as error:
        db.session.rollback()
        print(f"WARNING: Demo company not ready: {type(error).__name__}")


def _create_or_update(password):
    tenant = Tenant.query.filter_by(email=DEMO_EMAIL).first()
    if tenant is None:
        create_tenant("Demo Phones", DEMO_EMAIL, hash_password(password))
        tenant = Tenant.query.filter_by(email=DEMO_EMAIL).one()

    admin = Manager.query.filter_by(tenant_id=tenant.id, username=DEMO_ADMIN).first()
    if admin is None:
        create_manager(tenant.id, "Demo Admin", DEMO_ADMIN, password, is_super_admin=True)
    elif not verify_password(password, admin.password):
        update_manager(tenant.id, DEMO_ADMIN, password=password)
        tenant.password_hash = hash_password(password)
        Store.query.filter_by(tenant_id=tenant.id, username=DEMO_STORE).update(
            {Store.password: hash_password(password)})
        db.session.commit()

    store = Store.query.filter_by(tenant_id=tenant.id, username=DEMO_STORE).first()
    if store is None:
        create_store(tenant.id, "Demo Store", DEMO_STORE, password, total_boxes=20, manager_username=DEMO_ADMIN)
        store = Store.query.filter_by(tenant_id=tenant.id, username=DEMO_STORE).one()

    if Employee.query.filter_by(tenant_id=tenant.id).first() is None:
        for name, role in (("Alex Rivera", "Sales"), ("Jordan Lee", "Sales"), ("Sam Patel", "Lead")):
            create_employee(tenant.id, store.id, name, role=role, hourly_pay=16)
