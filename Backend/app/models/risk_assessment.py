import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Numeric, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id: Mapped[str] = mapped_column(String(36), ForeignKey("progress_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    wbs_phase_id: Mapped[str] = mapped_column(String(36), ForeignKey("wbs_phases.id", ondelete="CASCADE"), nullable=False, index=True)
    expected_percent: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    reported_percent: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    variance: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    consistency_flag: Mapped[str] = mapped_column(String(20), nullable=False)
    consistency_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    risk_level: Mapped[str] = mapped_column(String(10), nullable=False)
    risk_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cascading_impact: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
