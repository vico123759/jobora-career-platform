"""Add multi-source attribution, dedupe key, and cache TTL columns to job_opportunities.

Revision ID: 0002_job_cache_and_attribution
Revises: 0001_initial_baseline
Create Date: 2026-12-28
"""
from alembic import op
import sqlalchemy as sa


revision = "0002_job_cache_and_attribution"
down_revision = "0001_initial_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("job_opportunities", sa.Column("source_slug", sa.String(length=40), nullable=True))
    op.add_column("job_opportunities", sa.Column("external_id", sa.String(length=255), nullable=True))
    op.add_column("job_opportunities", sa.Column("dedupe_key", sa.String(length=64), nullable=True))
    op.add_column("job_opportunities", sa.Column("attribution_text", sa.String(length=255), nullable=True))
    op.add_column("job_opportunities", sa.Column("attribution_url", sa.String(length=500), nullable=True))
    op.add_column("job_opportunities", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("job_opportunities", sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("job_opportunities", sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))

    op.create_index(op.f("ix_job_opportunities_source_slug"), "job_opportunities", ["source_slug"], unique=False)
    op.create_index(op.f("ix_job_opportunities_external_id"), "job_opportunities", ["external_id"], unique=False)
    op.create_index(op.f("ix_job_opportunities_dedupe_key"), "job_opportunities", ["dedupe_key"], unique=True)
    op.create_index(op.f("ix_job_opportunities_fetched_at"), "job_opportunities", ["fetched_at"], unique=False)
    op.create_index(op.f("ix_job_opportunities_expires_at"), "job_opportunities", ["expires_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_job_opportunities_expires_at"), table_name="job_opportunities")
    op.drop_index(op.f("ix_job_opportunities_fetched_at"), table_name="job_opportunities")
    op.drop_index(op.f("ix_job_opportunities_dedupe_key"), table_name="job_opportunities")
    op.drop_index(op.f("ix_job_opportunities_external_id"), table_name="job_opportunities")
    op.drop_index(op.f("ix_job_opportunities_source_slug"), table_name="job_opportunities")

    op.drop_column("job_opportunities", "expires_at")
    op.drop_column("job_opportunities", "fetched_at")
    op.drop_column("job_opportunities", "description")
    op.drop_column("job_opportunities", "attribution_url")
    op.drop_column("job_opportunities", "attribution_text")
    op.drop_column("job_opportunities", "dedupe_key")
    op.drop_column("job_opportunities", "external_id")
    op.drop_column("job_opportunities", "source_slug")
