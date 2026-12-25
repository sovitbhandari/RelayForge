from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from relayforge.config import get_settings
from relayforge.db import apply_rls_context
from relayforge.models import Membership, Organization, User
from relayforge.rbac import get_role_by_name
from relayforge.security import hash_password
from relayforge.services.slice_seed import (
    ensure_northstar_documents,
    ensure_northstar_integration,
    ensure_support_workflow,
)

DEMO_USERS = [
    ("olivia.t@example.org", "Avery Chen", "northstar", "Owner"),
    ("yuki.t@example.com", "Riley Okonkwo", "northstar", "Approver"),
    ("george.a@example.org", "Samira Patel", "northstar", "Viewer"),
    ("victor.l@example.com", "Jordan Hale", "meridian", "Owner"),
    ("victor.l@example.com", "Morgan Ellis", "both", "Administrator"),
]


def _get_or_create_user(session: Session, email: str, display_name: str, password: str) -> User:
    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            display_name=display_name,
            password_hash=hash_password(password),
            status="active",
        )
        session.add(user)
        session.flush()
    return user


def _get_or_create_org(session: Session, name: str, slug: str) -> Organization:
    organization = session.scalar(select(Organization).where(Organization.slug == slug))
    if organization is None:
        organization = Organization(name=name, slug=slug, status="active")
        session.add(organization)
        session.flush()
    return organization


def _ensure_membership(session: Session, organization: Organization, user: User, role_name: str) -> None:
    existing = session.scalar(
        select(Membership).where(
            Membership.organization_id == organization.id,
            Membership.user_id == user.id,
        )
    )
    if existing is None:
        role = get_role_by_name(session, role_name)
        session.add(
            Membership(
                organization_id=organization.id,
                user_id=user.id,
                role_id=role.id,
                status="active",
            )
        )
        session.flush()


def seed() -> None:
    settings = get_settings()
    engine = create_engine(settings.migration_database_url, pool_pre_ping=True)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = session_factory()
    try:
        session.begin()
        if not settings.seed_demo_data:
            session.commit()
            return
        northstar = _get_or_create_org(session, "Northstar Software", "northstar-software")
        meridian = _get_or_create_org(session, "Meridian Logistics", "meridian-logistics")
        users = {
            email: _get_or_create_user(session, email, display_name, settings.demo_password)
            for email, display_name, _, _ in DEMO_USERS
        }
        _ensure_membership(session, northstar, users["olivia.t@example.org"], "Owner")
        _ensure_membership(session, northstar, users["yuki.t@example.com"], "Approver")
        _ensure_membership(session, northstar, users["george.a@example.org"], "Viewer")
        _ensure_membership(session, meridian, users["victor.l@example.com"], "Owner")
        _ensure_membership(session, northstar, users["victor.l@example.com"], "Administrator")
        _ensure_membership(session, meridian, users["victor.l@example.com"], "Administrator")
        apply_rls_context(session, organization_id=northstar.id)
        ensure_support_workflow(session, northstar.id)
        ensure_northstar_documents(session, northstar)
        ensure_northstar_integration(session, northstar)
        apply_rls_context(session, organization_id=meridian.id)
        ensure_support_workflow(session, meridian.id)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        engine.dispose()


def main() -> None:
    seed()
    print("Seed completed.")


if __name__ == "__main__":
    main()
