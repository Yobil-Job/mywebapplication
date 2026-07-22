"""add order_index to report_media

Revision ID: 007
Revises: 006
Create Date: 2026-07-11
"""
from alembic import op
import sqlalchemy as sa

revision = "007"
down_revision = "006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "report_media",
        sa.Column("order_index", sa.Integer, nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("report_media", "order_index")
