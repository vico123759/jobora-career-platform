"""Add resumes table and expand applications with outreach fields.

Revision ID: 0003_resumes_and_application_fields
Revises: 0002_job_cache_and_attribution
Create Date: 2026-12-28
"""
from alembic import op
import sqlalchemy as sa


revision = "0003_resumes_and_application_fields"
down_revision = "0002_job_cache_and_attribution"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "resumes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False, index=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("source_type", sa.String(length=20), nullable=False),
        sa.Column("parsed_text", sa.Text(), nullable=True),
        sa.Column("structured_json", sa.JSON(), nullable=True),
        sa.Column(
            "work_mode_preference", sa.String(length=20), nullable=True
        ),
        sa.Column("preferred_locations", sa.JSON(), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, default=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    with op.batch_alter_table("applications") as batch_op:
        batch_op.add_column(sa.Column("match_score", sa.Float(), nullable=True))
        batch_op.add_column(
            sa.Column("recruiter_email", sa.String(length=255), nullable=True)
        )
        batch_op.add_column(
            sa.Column("email_subject", sa.String(length=500), nullable=True)
        )
        batch_op.add_column(
            sa.Column("email_draft", sa.Text(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("resume_id", sa.Integer(), nullable=True, index=True)
        )
        batch_op.create_foreign_key(
            "fk_applications_resume_id_resumes",
            "resumes",
            ["resume_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("applications") as batch_op:
        batch_op.drop_constraint(
            "fk_applications_resume_id_resumes",
            type_="foreignkey",
        )
        batch_op.drop_column("resume_id")
        batch_op.drop_column("email_draft")
        batch_op.drop_column("email_subject")
        batch_op.drop_column("recruiter_email")
        batch_op.drop_column("match_score")

    op.drop_table("resumes")