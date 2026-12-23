"""Phase 1 identity, tenancy, and row-level security.

Revision ID: 0001_phase1_identity
Revises:
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_phase1_identity"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "relayforge_app"

PHASE1_PERMISSIONS = {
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

RESERVED_PERMISSIONS = {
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

ROLE_DESCRIPTIONS = {
    "Owner": "Full organization control",
    "Administrator": "Manage members, settings, and security configuration",
    "Workflow Developer": "Build and publish workflows",
    "Operator": "Run and inspect operational workflows",
    "Approver": "Review and decide approval requests",
    "Viewer": "Read permitted operational information",
}

ROLE_PERMISSIONS = {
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


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "organizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("slug", sa.String(80), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"])

    op.create_table(
        "permissions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("description", sa.String(255), nullable=False),
        sa.UniqueConstraint("code"),
    )
    op.create_table(
        "roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "role_permissions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("roles.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "permission_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("permissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.UniqueConstraint("role_id", "permission_id"),
    )
    op.create_table(
        "memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "user_id"),
    )
    op.create_index("ix_memberships_organization_id", "memberships", ["organization_id"])
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"])

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("user_agent", sa.String(255), nullable=True),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_family_id", "refresh_tokens", ["family_id"])

    op.create_table(
        "service_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "name"),
    )
    op.create_index("ix_service_accounts_organization_id", "service_accounts", ["organization_id"])

    op.create_table(
        "api_keys",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("key_prefix", sa.String(16), nullable=False),
        sa.Column("key_hash", sa.String(64), nullable=False),
        sa.Column("scopes", postgresql.JSONB(), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column(
            "service_account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("service_accounts.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("key_hash"),
    )
    op.create_index("ix_api_keys_organization_id", "api_keys", ["organization_id"])
    op.create_index("ix_api_keys_key_prefix", "api_keys", ["key_prefix"])

    op.create_table(
        "audit_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("actor_type", sa.String(32), nullable=False),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("resource_type", sa.String(80), nullable=False),
        sa.Column("resource_id", sa.String(80), nullable=True),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("correlation_id", sa.String(64), nullable=True),
        sa.Column("metadata", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index("ix_audit_records_organization_id", "audit_records", ["organization_id"])
    op.create_index("ix_audit_records_action", "audit_records", ["action"])

    bind = op.get_bind()
    permissions = {**PHASE1_PERMISSIONS, **RESERVED_PERMISSIONS}
    permission_ids: dict[str, str] = {}
    for code, description in permissions.items():
        permission_id = bind.execute(sa.text("SELECT gen_random_uuid()")).scalar_one()
        permission_ids[code] = str(permission_id)
        bind.execute(
            sa.text("INSERT INTO permissions (id, code, description) VALUES (:id, :code, :description)"),
            {"id": permission_id, "code": code, "description": description},
        )

    role_ids: dict[str, str] = {}
    for name, description in ROLE_DESCRIPTIONS.items():
        role_id = bind.execute(sa.text("SELECT gen_random_uuid()")).scalar_one()
        role_ids[name] = str(role_id)
        bind.execute(
            sa.text(
                "INSERT INTO roles (id, name, description, is_system) VALUES (:id, :name, :description, true)"
            ),
            {"id": role_id, "name": name, "description": description},
        )

    for role_name, codes in ROLE_PERMISSIONS.items():
        for code in codes:
            bind.execute(
                sa.text(
                    """
                    INSERT INTO role_permissions (id, role_id, permission_id)
                    VALUES (gen_random_uuid(), :role_id, :permission_id)
                    """
                ),
                {"role_id": role_ids[role_name], "permission_id": permission_ids[code]},
            )

    tables_with_rls = [
        "users",
        "organizations",
        "permissions",
        "roles",
        "role_permissions",
        "memberships",
        "refresh_tokens",
        "service_accounts",
        "api_keys",
        "audit_records",
    ]
    for table in tables_with_rls:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")

    op.execute(
        """
        CREATE POLICY users_select ON users FOR SELECT TO relayforge_app USING (true);
        CREATE POLICY users_insert ON users FOR INSERT TO relayforge_app WITH CHECK (true);
        CREATE POLICY users_update_self ON users FOR UPDATE TO relayforge_app
          USING (id::text = current_setting('app.current_user_id', true))
          WITH CHECK (id::text = current_setting('app.current_user_id', true));

        CREATE POLICY organizations_select ON organizations FOR SELECT TO relayforge_app
          USING (
            id::text = current_setting('app.current_organization_id', true)
            OR EXISTS (
              SELECT 1 FROM memberships m
              WHERE m.organization_id = organizations.id
                AND m.user_id::text = current_setting('app.current_user_id', true)
                AND m.status = 'active'
            )
          );
        CREATE POLICY organizations_insert ON organizations FOR INSERT TO relayforge_app
          WITH CHECK (current_setting('app.current_user_id', true) <> '');
        CREATE POLICY organizations_update ON organizations FOR UPDATE TO relayforge_app
          USING (id::text = current_setting('app.current_organization_id', true))
          WITH CHECK (id::text = current_setting('app.current_organization_id', true));

        CREATE POLICY permissions_select ON permissions FOR SELECT TO relayforge_app USING (true);
        CREATE POLICY roles_select ON roles FOR SELECT TO relayforge_app USING (true);
        CREATE POLICY role_permissions_select ON role_permissions FOR SELECT TO relayforge_app USING (true);

        CREATE POLICY memberships_select ON memberships FOR SELECT TO relayforge_app
          USING (
            user_id::text = current_setting('app.current_user_id', true)
            OR organization_id::text = current_setting('app.current_organization_id', true)
          );
        CREATE POLICY memberships_insert ON memberships FOR INSERT TO relayforge_app
          WITH CHECK (organization_id::text = current_setting('app.current_organization_id', true));
        CREATE POLICY memberships_update ON memberships FOR UPDATE TO relayforge_app
          USING (organization_id::text = current_setting('app.current_organization_id', true))
          WITH CHECK (organization_id::text = current_setting('app.current_organization_id', true));
        CREATE POLICY memberships_delete ON memberships FOR DELETE TO relayforge_app
          USING (organization_id::text = current_setting('app.current_organization_id', true));

        CREATE POLICY refresh_tokens_all ON refresh_tokens FOR ALL TO relayforge_app
          USING (true) WITH CHECK (true);

        CREATE POLICY service_accounts_all ON service_accounts FOR ALL TO relayforge_app
          USING (organization_id::text = current_setting('app.current_organization_id', true))
          WITH CHECK (organization_id::text = current_setting('app.current_organization_id', true));

        CREATE POLICY api_keys_all ON api_keys FOR ALL TO relayforge_app
          USING (organization_id::text = current_setting('app.current_organization_id', true))
          WITH CHECK (organization_id::text = current_setting('app.current_organization_id', true));

        CREATE POLICY audit_select ON audit_records FOR SELECT TO relayforge_app
          USING (organization_id::text = current_setting('app.current_organization_id', true));
        CREATE POLICY audit_insert ON audit_records FOR INSERT TO relayforge_app
          WITH CHECK (
            organization_id IS NULL
            OR organization_id::text = current_setting('app.current_organization_id', true)
            OR current_setting('app.current_user_id', true) <> ''
          );
        """
    )

    grants = {
        "users": "SELECT, INSERT, UPDATE",
        "organizations": "SELECT, INSERT, UPDATE",
        "permissions": "SELECT",
        "roles": "SELECT",
        "role_permissions": "SELECT",
        "memberships": "SELECT, INSERT, UPDATE, DELETE",
        "refresh_tokens": "SELECT, INSERT, UPDATE",
        "service_accounts": "SELECT, INSERT, UPDATE",
        "api_keys": "SELECT, INSERT, UPDATE",
        "audit_records": "SELECT, INSERT",
    }
    op.execute(f"GRANT USAGE ON SCHEMA public TO {APP_ROLE}")
    for table, privileges in grants.items():
        op.execute(f"GRANT {privileges} ON TABLE {table} TO {APP_ROLE}")


def downgrade() -> None:
    for table in [
        "audit_records",
        "api_keys",
        "service_accounts",
        "refresh_tokens",
        "memberships",
        "role_permissions",
        "roles",
        "permissions",
        "organizations",
        "users",
    ]:
        op.drop_table(table)
