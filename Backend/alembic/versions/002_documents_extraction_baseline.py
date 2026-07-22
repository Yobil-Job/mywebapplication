"""add documents, project_extractions, wbs_phases, schedule_milestones, baselines

Revision ID: 002
Revises: 001
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("file_url", sa.String(1024), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_size", sa.Integer, nullable=False),
        sa.Column("uploaded_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("extraction_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("extraction_error", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_documents_project_id", "documents", ["project_id"])

    op.create_table(
        "project_extractions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("raw_ai_output", sa.JSON, nullable=False),
        sa.Column("extracted_project_info", sa.JSON, nullable=False),
        sa.Column("extraction_model", sa.String(100), nullable=False, server_default="gpt-4o"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "wbs_phases",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("extraction_id", sa.String(36), sa.ForeignKey("project_extractions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("order_index", sa.Integer, nullable=False),
        sa.Column("planned_duration_weeks", sa.Integer, nullable=False),
        sa.Column("planned_budget", sa.Numeric(12, 2), nullable=False),
        sa.Column("planned_start_offset_weeks", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_wbs_phases_project_id", "wbs_phases", ["project_id"])

    op.create_table(
        "schedule_milestones",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("wbs_phase_id", sa.String(36), sa.ForeignKey("wbs_phases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("period_type", sa.String(10), nullable=False),
        sa.Column("period_label", sa.String(50), nullable=False),
        sa.Column("expected_percent_complete", sa.Numeric(5, 2), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_schedule_milestones_project_id", "schedule_milestones", ["project_id"])
    op.create_index("ix_schedule_milestones_wbs_phase_id", "schedule_milestones", ["wbs_phase_id"])

    op.create_table(
        "baselines",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("baselines")
    op.drop_table("schedule_milestones")
    op.drop_table("wbs_phases")
    op.drop_table("project_extractions")
    op.drop_table("documents")
