"""add progress_reports, report_media

Revision ID: 003
Revises: 002
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "progress_reports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("wbs_phase_id", sa.String(36), sa.ForeignKey("wbs_phases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("submitted_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("period_label", sa.String(50), nullable=False),
        sa.Column("completed_text", sa.Text, nullable=False, server_default=""),
        sa.Column("not_completed_text", sa.Text, nullable=False, server_default=""),
        sa.Column("reason_text", sa.Text, nullable=False, server_default=""),
        sa.Column("reported_percent_complete", sa.Numeric(5, 2), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_progress_reports_project_id", "progress_reports", ["project_id"])
    op.create_index("ix_progress_reports_wbs_phase_id", "progress_reports", ["wbs_phase_id"])

    op.create_table(
        "report_media",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("report_id", sa.String(36), sa.ForeignKey("progress_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_url", sa.String(1024), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_size", sa.Integer, nullable=False),
        sa.Column("media_type", sa.String(20), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_report_media_report_id", "report_media", ["report_id"])


def downgrade() -> None:
    op.drop_table("report_media")
    op.drop_table("progress_reports")
