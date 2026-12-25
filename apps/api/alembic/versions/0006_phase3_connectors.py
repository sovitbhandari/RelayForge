"""Phase 3 connector credentials, integrations, mappings, and synchronization.

Revision ID: 0006_phase3_connectors
Revises: 0005_outbox_claim_types
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006_phase3_connectors"
down_revision: str | None = "0005_outbox_claim_types"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TENANT_TABLES = [
    "credential_references",
    "integrations",
    "field_mappings",
    "sync_jobs",
    "sync_checkpoints",
    "normalized_records",
    "connector_metrics",
]


def upgrade() -> None:
    op.create_table(
        "credential_references",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("backend", sa.String(32), nullable=False),
        sa.Column("auth_type", sa.String(32), nullable=False),
        sa.Column("encrypted_payload", sa.Text(), nullable=True),
        sa.Column("env_mapping", postgresql.JSONB(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("last_health_status", sa.String(32), nullable=True),
        sa.Column("last_health_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_credential_references_organization_id", "credential_references", ["organization_id"])

    op.create_table(
        "integrations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("connector_type", sa.String(80), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("config", postgresql.JSONB(), nullable=False),
        sa.Column("credential_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("credential_references.id"), nullable=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("simulated", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("last_test_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_test_status", sa.String(32), nullable=True),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("verified_live", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "name"),
    )
    op.create_index("ix_integrations_organization_id", "integrations", ["organization_id"])

    op.create_table(
        "field_mappings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("integration_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("integrations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("domain", sa.String(80), nullable=False),
        sa.Column("mapping", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "integration_id", "domain"),
    )
    op.create_index("ix_field_mappings_organization_id", "field_mappings", ["organization_id"])
    op.create_index("ix_field_mappings_integration_id", "field_mappings", ["integration_id"])

    op.create_table(
        "sync_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("integration_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("integrations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mode", sa.String(32), nullable=False),
        sa.Column("resource", sa.String(80), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("records_read", sa.Integer(), nullable=False),
        sa.Column("records_written", sa.Integer(), nullable=False),
        sa.Column("records_failed", sa.Integer(), nullable=False),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("correlation_id", sa.String(64), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_sync_jobs_organization_id", "sync_jobs", ["organization_id"])
    op.create_index("ix_sync_jobs_integration_id", "sync_jobs", ["integration_id"])

    op.create_table(
        "sync_checkpoints",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("integration_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("integrations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("resource", sa.String(80), nullable=False),
        sa.Column("cursor", sa.String(400), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "integration_id", "resource"),
    )
    op.create_index("ix_sync_checkpoints_organization_id", "sync_checkpoints", ["organization_id"])
    op.create_index("ix_sync_checkpoints_integration_id", "sync_checkpoints", ["integration_id"])

    op.create_table(
        "normalized_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("integration_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("integrations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("domain", sa.String(80), nullable=False),
        sa.Column("source_id", sa.String(200), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("provenance", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "integration_id", "source_id"),
    )
    op.create_index("ix_normalized_records_organization_id", "normalized_records", ["organization_id"])
    op.create_index("ix_normalized_records_integration_id", "normalized_records", ["integration_id"])

    op.create_table(
        "connector_metrics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("integration_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("integrations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("operation", sa.String(80), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("error_category", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_connector_metrics_organization_id", "connector_metrics", ["organization_id"])

    for table in TENANT_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY {table}_tenant ON {table} FOR ALL TO relayforge_app
              USING (organization_id::text = current_setting('app.current_organization_id', true))
              WITH CHECK (organization_id::text = current_setting('app.current_organization_id', true))
            """
        )

    grants = {
        "credential_references": "SELECT, INSERT, UPDATE",
        "integrations": "SELECT, INSERT, UPDATE",
        "field_mappings": "SELECT, INSERT, UPDATE, DELETE",
        "sync_jobs": "SELECT, INSERT, UPDATE",
        "sync_checkpoints": "SELECT, INSERT, UPDATE",
        "normalized_records": "SELECT, INSERT, UPDATE",
        "connector_metrics": "SELECT, INSERT",
    }
    for table, privileges in grants.items():
        op.execute(f"GRANT {privileges} ON TABLE {table} TO relayforge_app")

    op.execute(
        """
        CREATE FUNCTION app.claim_sync_jobs(p_limit integer)
        RETURNS TABLE (
          id uuid,
          organization_id uuid,
          integration_id uuid,
          mode character varying,
          resource character varying,
          correlation_id character varying
        )
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
          RETURN QUERY
          WITH claimed AS (
            SELECT s.id
            FROM sync_jobs s
            WHERE s.status = 'pending'
            ORDER BY s.created_at
            FOR UPDATE SKIP LOCKED
            LIMIT p_limit
          )
          UPDATE sync_jobs s
          SET status = 'dispatching'
          FROM claimed
          WHERE s.id = claimed.id
          RETURNING s.id, s.organization_id, s.integration_id, s.mode, s.resource, s.correlation_id;
        END;
        $$;
        """
    )
    op.execute("ALTER FUNCTION app.claim_sync_jobs(integer) OWNER TO relayforge_migrator")
    op.execute("REVOKE ALL ON FUNCTION app.claim_sync_jobs(integer) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION app.claim_sync_jobs(integer) TO relayforge_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS app.claim_sync_jobs(integer)")
    for table in reversed(TENANT_TABLES):
        op.drop_table(table)
