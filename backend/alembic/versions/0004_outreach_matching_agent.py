"""Add email suppression list and outreach messages for Phase 4 matching agent.

Revision ID: 0004_outreach_matching_agent
Revises: 0003_resumes_and_application_fields
Create Date: 2026-12-28
"""
from alembic import op
import sqlalchemy as sa


revision = "0004_outreach_matching_agent"
down_revision = "0003_resumes_and_application_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "email_suppressions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False, index=True),
        sa.Column("email", sa.String(length=255), nullable=False, index=True),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "email", name="uq_user_email_suppression"),
    )
    op.create_index(
        op.f("ix_email_suppressions_id"), "email_suppressions", ["id"], unique=False
    )

    op.create_table(
        "outreach_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False, index=True),
        sa.Column("application_id", sa.Integer(), nullable=True, index=True),
        sa.Column("resume_id", sa.Integer(), nullable=True, index=True),
        sa.Column("job_id", sa.Integer(), nullable=True, index=True),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False, unique=True, index=True),
        sa.Column("status", sa.String(length=20), nullable=False, index=True),
        sa.Column("recipient_email", sa.String(length=255), nullable=False, index=True),
        sa.Column("subject", sa.String(length=500), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("match_score", sa.Float(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider_message_id", sa.String(length=255), nullable=True),
        sa.Column("webhook_status", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["job_id"], ["job_opportunities.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_outreach_messages_id"), "outreach_messages", ["id"], unique=False
    )


def downgrade() -> None:
    op.drop_table("outreach_messages")
    op.drop_table("email_suppressions")