"""API key lookup function and least-privilege grants.

Revision ID: 0003_phase1_hardening
Revises: 0002_audit_select_policy
Create Date: 2026-12-23
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_phase1_hardening"
down_revision: str | None = "0002_audit_select_policy"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS app")
    op.execute("GRANT USAGE ON SCHEMA app TO relayforge_app")
    op.execute(
        """
        CREATE OR REPLACE FUNCTION app.lookup_api_key(p_hash text)
        RETURNS TABLE (
          id uuid,
          organization_id uuid,
          name text,
          key_prefix text,
          key_hash text,
          scopes jsonb,
          role_id uuid,
          created_by_user_id uuid,
          service_account_id uuid,
          expires_at timestamptz,
          last_used_at timestamptz,
          revoked_at timestamptz,
          created_at timestamptz
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
          SELECT
            k.id,
            k.organization_id,
            k.name,
            k.key_prefix,
            k.key_hash,
            k.scopes,
            k.role_id,
            k.created_by_user_id,
            k.service_account_id,
            k.expires_at,
            k.last_used_at,
            k.revoked_at,
            k.created_at
          FROM api_keys k
          WHERE k.key_hash = p_hash
        $$;
        """
    )
    op.execute("ALTER FUNCTION app.lookup_api_key(text) OWNER TO relayforge_migrator")
    op.execute("REVOKE ALL ON FUNCTION app.lookup_api_key(text) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION app.lookup_api_key(text) TO relayforge_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS app.lookup_api_key(text)")
    op.execute("DROP SCHEMA IF EXISTS app")
