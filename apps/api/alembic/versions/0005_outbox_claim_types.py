"""Fix outbox claim function return types.

Revision ID: 0005_outbox_claim_types
Revises: 0004_phase2_vertical_slice
Create Date: 2026-12-23
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005_outbox_claim_types"
down_revision: str | None = "0004_phase2_vertical_slice"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS app.claim_outbox(integer)")
    op.execute(
        """
        CREATE FUNCTION app.claim_outbox(p_limit integer)
        RETURNS TABLE (
          id uuid,
          organization_id uuid,
          event_id uuid,
          topic character varying,
          payload jsonb,
          attempts integer
        )
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
          RETURN QUERY
          WITH claimed AS (
            SELECT o.id
            FROM outbox_messages o
            WHERE o.status IN ('pending', 'dispatching') AND o.available_at <= now()
            ORDER BY o.created_at
            FOR UPDATE SKIP LOCKED
            LIMIT p_limit
          )
          UPDATE outbox_messages o
          SET attempts = o.attempts + 1,
              status = 'dispatching',
              available_at = now() + interval '30 seconds'
          FROM claimed
          WHERE o.id = claimed.id
          RETURNING o.id, o.organization_id, o.event_id, o.topic, o.payload, o.attempts;
        END;
        $$;
        """
    )
    op.execute("ALTER FUNCTION app.claim_outbox(integer) OWNER TO relayforge_migrator")
    op.execute("REVOKE ALL ON FUNCTION app.claim_outbox(integer) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION app.claim_outbox(integer) TO relayforge_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS app.claim_outbox(integer)")
