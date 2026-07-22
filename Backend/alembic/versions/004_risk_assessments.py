"""add risk_assessments

Revision ID: 004
Revises: 003
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("report_id", sa.String(36), sa.ForeignKey("progress_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("wbs_phase_id", sa.String(36), sa.ForeignKey("wbs_phases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expected_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("reported_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("variance", sa.Numeric(5, 2), nullable=False),
        sa.Column("consistency_flag", sa.String(20), nullable=False),
        sa.Column("consistency_note", sa.Text, nullable=False, server_default=""),
        sa.Column("risk_level", sa.String(10), nullable=False),
        sa.Column("risk_reason", sa.Text, nullable=False, server_default=""),
        sa.Column("recommended_action", sa.Text, nullable=False, server_default=""),
        sa.Column("cascading_impact", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_risk_assessments_report_id", "risk_assessments", ["report_id"])
    op.create_index("ix_risk_assessments_project_id", "risk_assessments", ["project_id"])
    op.create_index("ix_risk_assessments_wbs_phase_id", "risk_assessments", ["wbs_phase_id"])


def downgrade() -> None:
    op.drop_table("risk_assessments")
