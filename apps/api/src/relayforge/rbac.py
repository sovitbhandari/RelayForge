from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from relayforge.errors import AppError
from relayforge.models import Membership, Permission, Role, RolePermission

PHASE1_PERMISSIONS: dict[str, str] = {
    "organization.read": "View organization profile and settings",
    "organization.update": "Update organization settings",
    "memberships.read": "List organization members",
    "memberships.manage": "Add, update, or remove organization members",
    "roles.read": "View roles and permission assignments",
    "api_keys.read": "List organization API keys",
    "api_keys.manage": "Create, rotate, or revoke API keys",
    "service_accounts.manage": "Manage organization service accounts",
    "audit.read": "Read organization audit records",
}

RESERVED_PERMISSIONS: dict[str, str] = {
    "integrations.read": "View integrations",
    "integrations.manage": "Configure integrations",
    "documents.read": "Read knowledge documents",
    "documents.manage": "Ingest or delete knowledge documents",
    "workflows.read": "View workflow definitions",
    "workflows.manage": "Create or publish workflows",
    "workflows.execute": "Start workflow executions",
    "executions.read": "View execution history",
    "approvals.read": "View approval requests",
    "approvals.decide": "Approve, reject, or request changes",
    "agents.execute": "Run approved agents",
    "evaluations.read": "View evaluation results",
    "evaluations.manage": "Create evaluation runs",
}

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "Owner": set(PHASE1_PERMISSIONS) | set(RESERVED_PERMISSIONS),
    "Administrator": set(PHASE1_PERMISSIONS) | set(RESERVED_PERMISSIONS),
    "Workflow Developer": {
        "organization.read",
        "memberships.read",
        "roles.read",
        "integrations.read",
        "integrations.manage",
        "documents.read",
        "documents.manage",
        "workflows.read",
        "workflows.manage",
        "workflows.execute",
        "executions.read",
        "approvals.read",
        "agents.execute",
        "evaluations.read",
        "evaluations.manage",
    },
    "Operator": {
        "organization.read",
        "memberships.read",
        "roles.read",
        "integrations.read",
        "documents.read",
        "workflows.read",
        "workflows.execute",
        "executions.read",
        "approvals.read",
        "agents.execute",
        "evaluations.read",
    },
    "Approver": {
        "organization.read",
        "memberships.read",
        "roles.read",
        "integrations.read",
        "documents.read",
        "workflows.read",
        "executions.read",
        "approvals.read",
        "approvals.decide",
    },
    "Viewer": {
        "organization.read",
        "memberships.read",
        "roles.read",
        "integrations.read",
        "documents.read",
        "workflows.read",
        "executions.read",
        "approvals.read",
        "evaluations.read",
    },
}

ROLE_DESCRIPTIONS = {
    "Owner": "Full organization control",
    "Administrator": "Manage members, settings, and security configuration",
    "Workflow Developer": "Build and publish workflows",
    "Operator": "Run and inspect operational workflows",
    "Approver": "Review and decide approval requests",
    "Viewer": "Read permitted operational information",
}


def seed_rbac(session: Session) -> None:
    permissions = {**PHASE1_PERMISSIONS, **RESERVED_PERMISSIONS}
    existing_permissions = {row.code: row for row in session.scalars(select(Permission)).all()}
    for code, description in permissions.items():
        if code not in existing_permissions:
            permission = Permission(code=code, description=description)
            session.add(permission)
            existing_permissions[code] = permission
    session.flush()

    existing_roles = {row.name: row for row in session.scalars(select(Role)).all()}
    for name, description in ROLE_DESCRIPTIONS.items():
        if name not in existing_roles:
            role = Role(name=name, description=description, is_system=True)
            session.add(role)
            existing_roles[name] = role
    session.flush()

    existing_links = {
        (row.role_id, row.permission_id) for row in session.scalars(select(RolePermission)).all()
    }
    for role_name, codes in ROLE_PERMISSIONS.items():
        role = existing_roles[role_name]
        for code in codes:
            permission = existing_permissions[code]
            key = (role.id, permission.id)
            if key not in existing_links:
                session.add(RolePermission(role_id=role.id, permission_id=permission.id))
    session.flush()


def get_role_by_name(session: Session, name: str) -> Role:
    role = session.scalar(select(Role).where(Role.name == name))
    if role is None:
        raise AppError("invalid_role", f"Unknown role '{name}'.", 400)
    return role


def role_permissions(session: Session, role_id: UUID) -> set[str]:
    rows = session.scalars(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == role_id)
    ).all()
    return set(rows)


def membership_permissions(session: Session, membership: Membership) -> set[str]:
    return role_permissions(session, membership.role_id)


def require_permission(session: Session, membership: Membership, permission: str) -> None:
    if permission not in membership_permissions(session, membership):
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)


def get_active_membership(session: Session, user_id: UUID, organization_id: UUID) -> Membership | None:
    return session.scalar(
        select(Membership)
        .options(joinedload(Membership.role))
        .where(
            Membership.user_id == user_id,
            Membership.organization_id == organization_id,
            Membership.status == "active",
        )
    )
