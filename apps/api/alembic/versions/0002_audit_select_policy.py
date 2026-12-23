"""Allow SELECT of authentication audit rows required by INSERT RETURNING.

Revision ID: 0002_audit_select_policy
Revises: 0001_phase1_identity
Create Date: 2026-12-21
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_audit_select_policy"
down_revision: str | None = "0001_phase1_identity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("DROP POLICY IF EXISTS audit_select ON audit_records")
    op.execute(
        """
        CREATE POLICY audit_select ON audit_records FOR SELECT TO relayforge_app
          USING (
            organization_id IS NULL
            OR organization_id::text = current_setting('app.current_organization_id', true)
          )
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS audit_select ON audit_records")
    op.execute(
        """
        CREATE POLICY audit_select ON audit_records FOR SELECT TO relayforge_app
          USING (organization_id::text = current_setting('app.current_organization_id', true))
        """
    )
