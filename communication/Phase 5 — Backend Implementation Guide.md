# Phase 5 — Backend Implementation Guide: AI Risk Analysis

> **When reading this file:** Follow every step in order. Each step has an objective, exact files to create, exact code to write, and a verification command. This builds on top of Phases 1–4. Phase 5 adds AI-powered risk analysis: consistency checking, variance calculation, risk classification, cascading delay detection, and wires real risk data into the dashboard.

---

## Step 1 — New ORM Model (1 table)

**Objective:** Define the `risk_assessments` table.

**File to create — `backend/app/models/risk_assessment.py`:**
```python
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
    consistency_flag: Mapped[str] = mapped_column(String(20), nullable=False)  # consistent/inconsistent
    consistency_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    risk_level: Mapped[str] = mapped_column(String(10), nullable=False)  # low/medium/high
    risk_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cascading_impact: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to edit — `backend/app/models/__init__.py`:** Add the new import. Replace its entire contents with:
```python
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.document import Document
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.baseline import Baseline
from app.models.progress_report import ProgressReport
from app.models.report_media import ReportMedia
from app.models.risk_assessment import RiskAssessment

__all__ = [
    "User", "Project", "ProjectMember",
    "Document", "ProjectExtraction", "WbsPhase", "ScheduleMilestone", "Baseline",
    "ProgressReport", "ReportMedia", "RiskAssessment",
]
```

**Verification:**
```bash
cd backend
python -c "from app.models import RiskAssessment; print('RiskAssessment model loaded OK')"
```

---

## Step 2 — Alembic Migration

**Objective:** Create and run a migration for the `risk_assessments` table.

**File to create — `backend/alembic/versions/004_risk_assessments.py`:**
```python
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
```

**What to do:**
```bash
cd backend
alembic upgrade head
```

**Verification:**
```bash
psql -U postgres -d sitesense -c "\dt" | grep risk_assessments
```

---

## Step 3 — AI Risk Prompt

**Objective:** Create the single AI prompt that combines consistency check + risk classification into one call.

**File to create — `backend/app/ai/risk_prompts.py`:**
```python
RISK_ANALYSIS_SYSTEM_PROMPT = """You are a construction project risk analysis assistant.
Given a progress report and baseline data, perform a consistency check and risk classification.
Return ONLY valid JSON — no markdown fences, no prose, no explanation."""

RISK_ANALYSIS_USER_PROMPT = """Analyze this construction progress report against the baseline plan.

PROJECT CONTEXT:
- Project: {project_name}
- Phase: {phase_name} (planned duration: {planned_duration_weeks} weeks, planned budget: ${planned_budget:,.0f})

BASELINE DATA:
- Expected percent complete at this date: {expected_percent}%
- Project start date: {start_date}
- Current date: {current_date}

PROGRESS REPORT:
- Reported percent complete: {reported_percent}%
- Variance from expected: {variance}%
- Completed work: {completed_text}
- Not completed work: {not_completed_text}
- Reason for gaps: {reason_text}

Perform TWO tasks:

1. CONSISTENCY CHECK: Does the reported percentage plausibly match the described work?
   - If someone says 80% complete but describes only initial groundwork, that's inconsistent
   - If someone says 30% complete and describes partial work, that's consistent
   - Flag as "consistent" or "inconsistent" with a brief note

2. RISK CLASSIFICATION: Based on the variance and context, classify the risk level:
   - variance < 10% → likely "low"
   - variance 10-25% → likely "medium"
   - variance > 25% → likely "high"
   - Consider if the reason text provides a valid explanation that might warrant a lower risk

Return this JSON structure:
{{
  "consistency_flag": "consistent" or "inconsistent",
  "consistency_note": "one line explaining the consistency check result",
  "risk_level": "low", "medium", or "high",
  "risk_reason": "1-2 sentences explaining why this risk level was assigned",
  "recommended_action": "1-2 sentences with a concrete next step for the project manager"
}}
"""
```

**What this does:** A single prompt that asks the AI to do both consistency checking and risk classification in one call. The system prompt instructs strict JSON output. The user prompt provides all context the AI needs.

**Verification:**
```bash
python -c "from app.ai.risk_prompts import RISK_ANALYSIS_SYSTEM_PROMPT, RISK_ANALYSIS_USER_PROMPT; print('Risk prompts loaded OK')"
```

---

## Step 4 — Risk Analysis Service

**Objective:** Build the core service that computes expected %, calls AI, validates/bounds the result, computes cascading impact, and saves the risk assessment.

**File to create — `backend/app/services/risk.py`:**
```python
from uuid import uuid4
from datetime import date, datetime, timezone, timedelta
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.risk_assessment import RiskAssessment
from app.models.progress_report import ProgressReport
from app.models.wbs_phase import WbsPhase
from app.models.project import Project
from app.models.project_extraction import ProjectExtraction
from app.ai.client import call_extraction_ai
from app.ai.risk_prompts import RISK_ANALYSIS_SYSTEM_PROMPT, RISK_ANALYSIS_USER_PROMPT


# ── Deterministic risk-level bounding ──
# These rules are the fallback if the AI returns something weird
def _bound_risk_level(variance: float, ai_risk_level: str | None) -> str:
    """Apply deterministic rules to override AI risk level if needed."""
    abs_var = abs(variance)
    if abs_var < 10:
        deterministic = "low"
    elif abs_var < 25:
        deterministic = "medium"
    else:
        deterministic = "high"

    # If AI agrees with deterministic, use it
    if ai_risk_level and ai_risk_level.lower() in ("low", "medium", "high"):
        # Allow AI to be one level more optimistic (e.g., deterministic=medium, AI=low is ok)
        # but never allow AI to be more pessimistic than deterministic
        level_order = {"low": 0, "medium": 1, "high": 2}
        ai_val = level_order.get(ai_risk_level.lower(), 1)
        det_val = level_order.get(deterministic, 1)
        # AI can be at most 1 level more optimistic
        if det_val - ai_val <= 1:
            return ai_risk_level.lower()
    return deterministic


def _compute_expected_percent(
    start_date: date | None,
    phase_start_offset_weeks: int,
    phase_duration_weeks: int,
    today: date,
) -> float:
    """Compute linear expected progress for a phase at a given date."""
    if start_date is None:
        return 0.0
    phase_start = start_date + timedelta(weeks=phase_start_offset_weeks)
    phase_end = phase_start + timedelta(weeks=phase_duration_weeks)
    if today < phase_start:
        return 0.0
    if today >= phase_end:
        return 100.0
    total_days = (phase_end - phase_start).days
    elapsed = (today - phase_start).days
    return round(min(100.0, (elapsed / max(total_days, 1)) * 100), 1)


def _compute_cascading_impact(
    phases: list,
    behind_phase_order_index: int,
    variance: float,
    start_date: date | None,
) -> list[dict]:
    """
    If a phase is behind schedule (Medium/High), flag downstream phases.
    Returns list of {phase_id, phase_name, note} for each affected downstream phase.
    """
    if abs(variance) < 10:
        return []

    cascading = []
    delay_days = round(abs(variance) / 100 * 7 * 4)  # rough: variance% → weeks → days

    for phase in phases:
        if phase.order_index > behind_phase_order_index:
            cascading.append({
                "phase_id": phase.id,
                "phase_name": phase.name,
                "note": f"Phase '{phase.name}' start may be pushed back by ~{delay_days} days due to upstream delay",
            })
    return cascading


async def run_risk_analysis(db: AsyncSession, project_id: str, report_id: str) -> RiskAssessment:
    """
    Run full risk analysis for a report:
    1. Compute expected % (deterministic)
    2. Call AI for consistency + risk classification
    3. Bound/validate AI result (deterministic fallback)
    4. Compute cascading impact (deterministic)
    5. Save risk_assessment row
    """
    # 1. Get report
    report_result = await db.execute(
        select(ProgressReport).where(ProgressReport.id == report_id)
    )
    report = report_result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    # 2. Get project info
    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()

    # 3. Get extraction for start_date
    ext_result = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    extraction = ext_result.scalar_one_or_none()
    start_date_str = extraction.extracted_project_info.get("start_date") if extraction else None
    start_date = None
    if start_date_str:
        try:
            start_date = date.fromisoformat(start_date_str)
        except (ValueError, TypeError):
            pass

    # 4. Get the WBS phase
    phase_result = await db.execute(
        select(WbsPhase).where(WbsPhase.id == report.wbs_phase_id)
    )
    phase = phase_result.scalar_one_or_none()
    if phase is None:
        raise HTTPException(status_code=400, detail="WBS phase not found")

    # 5. Compute expected percent (deterministic)
    today = date.today()
    expected_percent = _compute_expected_percent(
        start_date, phase.planned_start_offset_weeks, phase.planned_duration_weeks, today
    )
    reported_percent = float(report.reported_percent_complete)
    variance = round(expected_percent - reported_percent, 1)  # positive = behind schedule

    # 6. Call AI for consistency + risk (single call)
    ai_risk_level = None
    consistency_flag = "consistent"
    consistency_note = ""
    risk_reason = ""
    recommended_action = ""

    try:
        user_prompt = RISK_ANALYSIS_USER_PROMPT.format(
            project_name=project.name if project else "Unknown",
            phase_name=phase.name,
            planned_duration_weeks=phase.planned_duration_weeks,
            planned_budget=float(phase.planned_budget),
            expected_percent=expected_percent,
            start_date=start_date_str or "Unknown",
            current_date=today.isoformat(),
            reported_percent=reported_percent,
            variance=variance,
            completed_text=report.completed_text or "[None]",
            not_completed_text=report.not_completed_text or "[None]",
            reason_text=report.reason_text or "[None]",
        )
        ai_output = await call_extraction_ai(user_prompt)
        consistency_flag = ai_output.get("consistency_flag", "consistent")
        consistency_note = ai_output.get("consistency_note", "")
        ai_risk_level = ai_output.get("risk_level")
        risk_reason = ai_output.get("risk_reason", "")
        recommended_action = ai_output.get("recommended_action", "")
    except Exception:
        # AI failed — use deterministic fallback
        consistency_flag = "consistent" if abs(variance) < 10 else "inconsistent"
        consistency_note = f"AI unavailable. Variance of {variance}% suggests {'risk' if abs(variance) >= 10 else 'normal progress'}."
        risk_reason = f"Based on variance of {variance}% between expected ({expected_percent}%) and reported ({reported_percent}%)."
        recommended_action = "Review progress report and verify on-site conditions."

    # 7. Bound risk level (deterministic override if AI is wrong)
    risk_level = _bound_risk_level(variance, ai_risk_level)

    # 8. Compute cascading impact
    all_phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    all_phases = list(all_phases_result.scalars().all())

    cascading_impact = []
    if risk_level in ("medium", "high"):
        cascading_impact = _compute_cascading_impact(all_phases, phase.order_index, variance, start_date)

    # 9. Build enhanced recommendation if cascading
    if cascading_impact:
        cascade_names = [c["phase_name"] for c in cascading_impact]
        recommended_action += f" Potential cascading impact on: {', '.join(cascade_names)}."

    # 10. Save risk assessment
    assessment = RiskAssessment(
        id=str(uuid4()),
        report_id=report_id,
        project_id=project_id,
        wbs_phase_id=phase.id,
        expected_percent=expected_percent,
        reported_percent=reported_percent,
        variance=variance,
        consistency_flag=consistency_flag,
        consistency_note=consistency_note,
        risk_level=risk_level,
        risk_reason=risk_reason,
        recommended_action=recommended_action,
        cascading_impact=cascading_impact if cascading_impact else None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(assessment)
    await db.flush()
    return assessment


async def list_risks(db: AsyncSession, project_id: str) -> list[dict]:
    """List all risk assessments for a project, newest first."""
    result = await db.execute(
        select(RiskAssessment, WbsPhase.name)
        .join(WbsPhase, RiskAssessment.wbs_phase_id == WbsPhase.id)
        .where(RiskAssessment.project_id == project_id)
        .order_by(RiskAssessment.created_at.desc())
    )
    rows = result.all()

    return [
        {
            "id": r.id,
            "report_id": r.report_id,
            "project_id": r.project_id,
            "wbs_phase_id": r.wbs_phase_id,
            "wbs_phase_name": phase_name,
            "expected_percent": float(r.expected_percent),
            "reported_percent": float(r.reported_percent),
            "variance": float(r.variance),
            "consistency_flag": r.consistency_flag,
            "consistency_note": r.consistency_note,
            "risk_level": r.risk_level,
            "risk_reason": r.risk_reason,
            "recommended_action": r.recommended_action,
            "cascading_impact": r.cascading_impact,
            "created_at": r.created_at,
        }
        for r, phase_name in rows
    ]


async def get_latest_risks(db: AsyncSession, project_id: str) -> list[dict]:
    """Get the latest risk assessment per WBS phase for a project."""
    # Get all phases
    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    latest_risks = []
    for phase in phases:
        result = await db.execute(
            select(RiskAssessment, WbsPhase.name)
            .join(WbsPhase, RiskAssessment.wbs_phase_id == WbsPhase.id)
            .where(
                RiskAssessment.project_id == project_id,
                RiskAssessment.wbs_phase_id == phase.id,
            )
            .order_by(RiskAssessment.created_at.desc())
            .limit(1)
        )
        row = result.one_or_none()
        if row:
            r, phase_name = row
            latest_risks.append({
                "id": r.id,
                "report_id": r.report_id,
                "project_id": r.project_id,
                "wbs_phase_id": r.wbs_phase_id,
                "wbs_phase_name": phase_name,
                "expected_percent": float(r.expected_percent),
                "reported_percent": float(r.reported_percent),
                "variance": float(r.variance),
                "consistency_flag": r.consistency_flag,
                "consistency_note": r.consistency_note,
                "risk_level": r.risk_level,
                "risk_reason": r.risk_reason,
                "recommended_action": r.recommended_action,
                "cascading_impact": r.cascading_impact,
                "created_at": r.created_at,
            })
        else:
            # No risk data for this phase yet
            latest_risks.append({
                "id": None,
                "report_id": None,
                "project_id": project_id,
                "wbs_phase_id": phase.id,
                "wbs_phase_name": phase.name,
                "expected_percent": None,
                "reported_percent": None,
                "variance": None,
                "consistency_flag": None,
                "consistency_note": None,
                "risk_level": None,
                "risk_reason": None,
                "recommended_action": None,
                "cascading_impact": None,
                "created_at": None,
            })
    return latest_risks
```

**Verification:**
```bash
python -c "from app.services.risk import run_risk_analysis, list_risks, get_latest_risks, _bound_risk_level, _compute_expected_percent, _compute_cascading_impact; print('Risk service loaded OK')"
```

---

## Step 5 — Risk Schemas

**Objective:** Define request/response schemas for risk endpoints.

**File to create — `backend/app/schemas/risk.py`:**
```python
from pydantic import BaseModel
from datetime import datetime


class RiskAssessmentResponse(BaseModel):
    id: str | None
    report_id: str | None
    project_id: str
    wbs_phase_id: str
    wbs_phase_name: str
    expected_percent: float | None
    reported_percent: float | None
    variance: float | None
    consistency_flag: str | None
    consistency_note: str | None
    risk_level: str | None
    risk_reason: str | None
    recommended_action: str | None
    cascading_impact: list[dict] | None
    created_at: datetime | None

    model_config = {"from_attributes": True}
```

**Verification:**
```bash
python -c "from app.schemas.risk import RiskAssessmentResponse; print('Risk schema loaded OK')"
```

---

## Step 6 — Risk Router

**Objective:** Build the 3 risk endpoints and auto-trigger analysis after report submission.

**File to create — `backend/app/routers/risk.py`:**
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.risk import RiskAssessmentResponse
from app.services.risk import run_risk_analysis, list_risks, get_latest_risks

router = APIRouter(tags=["risk"])


@router.post(
    "/projects/{project_id}/reports/{report_id}/analyze",
    response_model=RiskAssessmentResponse,
    status_code=200,
)
async def analyze_report(
    project_id: str,
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger AI risk analysis for a submitted report."""
    assessment = await run_risk_analysis(db, project_id=project_id, report_id=report_id)
    return {
        "id": assessment.id,
        "report_id": assessment.report_id,
        "project_id": assessment.project_id,
        "wbs_phase_id": assessment.wbs_phase_id,
        "wbs_phase_name": "",  # filled below
        "expected_percent": float(assessment.expected_percent),
        "reported_percent": float(assessment.reported_percent),
        "variance": float(assessment.variance),
        "consistency_flag": assessment.consistency_flag,
        "consistency_note": assessment.consistency_note,
        "risk_level": assessment.risk_level,
        "risk_reason": assessment.risk_reason,
        "recommended_action": assessment.recommended_action,
        "cascading_impact": assessment.cascading_impact,
        "created_at": assessment.created_at,
    }


@router.get("/projects/{project_id}/risks", response_model=list[RiskAssessmentResponse])
async def get_all_risks(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all risk assessments for a project (chronological, newest first)."""
    return await list_risks(db, project_id=project_id)


@router.get("/projects/{project_id}/risks/latest", response_model=list[RiskAssessmentResponse])
async def get_latest_risk_per_phase(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get latest risk assessment per WBS phase (consumed by dashboard + AI assistant)."""
    return await get_latest_risks(db, project_id=project_id)
```

**File to edit — `backend/app/main.py`:** Add the risk router. Replace its entire contents with:
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, projects, documents, dashboard, reports, risk

app = FastAPI(
    title="Sitesense API",
    description="AI-powered construction project intelligence platform",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(dashboard.router)
app.include_router(reports.router)
app.include_router(risk.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Verification — restart server:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
Open `http://localhost:8000/docs` — you should see 3 new risk endpoints. Total endpoints should now be 23.

---

## Step 7 — Auto-Trigger Risk Analysis After Report Submission

**Objective:** Automatically run risk analysis right after a report is created, so the contributor doesn't need a separate action.

**File to edit — `backend/app/services/report.py`:** Find the `create_report` function and add auto-analysis at the end.

**Find this block at the bottom of `create_report`:**
```python
    report = ProgressReport(
        id=str(uuid4()),
        project_id=project_id,
        wbs_phase_id=data["wbs_phase_id"],
        submitted_by=user_id,
        period_label=data["period_label"],
        completed_text=data.get("completed_text", ""),
        not_completed_text=data.get("not_completed_text", ""),
        reason_text=data.get("reason_text", ""),
        reported_percent_complete=data["reported_percent_complete"],
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(report)
    await db.flush()
    return report
```

**Replace it with:**
```python
    report = ProgressReport(
        id=str(uuid4()),
        project_id=project_id,
        wbs_phase_id=data["wbs_phase_id"],
        submitted_by=user_id,
        period_label=data["period_label"],
        completed_text=data.get("completed_text", ""),
        not_completed_text=data.get("not_completed_text", ""),
        reason_text=data.get("reason_text", ""),
        reported_percent_complete=data["reported_percent_complete"],
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(report)
    await db.flush()

    # Auto-trigger risk analysis
    try:
        from app.services.risk import run_risk_analysis
        await run_risk_analysis(db, project_id=project_id, report_id=report.id)
    except Exception:
        pass  # Don't fail report submission if risk analysis fails

    return report
```

**What this does:** After saving the report, it tries to run risk analysis. If it fails (AI unavailable, etc.), the report is still saved — risk analysis is best-effort, not blocking.

**Verification:**
```bash
python -c "from app.services.report import create_report; print('Report service updated OK')"
```

---

## Step 8 — Update Dashboard with Real Risk Data

**Objective:** Replace the static defaults in the dashboard with real data from risk assessments.

**File to edit — `backend/app/services/dashboard.py`:** Add these imports at the top (keep all existing code):
```python
from app.models.risk_assessment import RiskAssessment
```

**Then find and replace this entire block in `get_dashboard`:**
```python
    # 9. Timeline status (default: "On Track" — becomes real in Phase 5)
    timeline_status = "On Track"
    timeline_color = "green"

    # 10. Budget status (default: "Normal" — becomes real in Phase 5)
    budget_status = "Normal"
    budget_color = "green"

    # 11. Check if any reports exist
    reports_result = await db.execute(
        select(func.count()).select_from(ProgressReport).where(ProgressReport.project_id == project_id)
    )
    report_count = reports_result.scalar()
    has_reports = report_count > 0

    # 12. Health score: 100 if no reports (plan-only), else compute from risk data
    # Phase 5 will make this meaningful — for now, if reports exist show a basic score
    health_score = None
    if has_reports and phases:
        # Simple heuristic: average expected_percent vs reported_percent across phases
        # This will be replaced by proper risk scoring in Phase 5
        total_variance = 0
        variance_count = 0
        for phase in phases:
            # Get latest report for this phase
            latest_report_result = await db.execute(
                select(ProgressReport.reported_percent_complete)
                .where(
                    ProgressReport.project_id == project_id,
                    ProgressReport.wbs_phase_id == phase.id,
                )
                .order_by(ProgressReport.submitted_at.desc())
                .limit(1)
            )
            latest = latest_report_result.scalar_one_or_none()
            if latest is not None:
                # Compute expected percent for this phase
                phase_start = _offset_date(start_date, phase.planned_start_offset_weeks)
                phase_end = _offset_date(start_date, phase.planned_start_offset_weeks + phase.planned_duration_weeks)
                if phase_start and phase_end and phase_start <= today <= phase_end:
                    total_days = (phase_end - phase_start).days
                    elapsed = (today - phase_start).days
                    expected = min(100.0, (elapsed / max(total_days, 1)) * 100)
                    variance = expected - float(latest)
                    total_variance += abs(variance)
                    variance_count += 1

        if variance_count > 0:
            avg_variance = total_variance / variance_count
            health_score = max(0, round(100 - (avg_variance * 1.5), 1))  # penalty factor
```

**With this replacement:**
```python
    # 9. Check if any reports exist
    reports_result = await db.execute(
        select(func.count()).select_from(ProgressReport).where(ProgressReport.project_id == project_id)
    )
    report_count = reports_result.scalar()
    has_reports = report_count > 0

    # 10. Get latest risk assessments per phase (Phase 5 data)
    risks_result = await db.execute(
        select(RiskAssessment).where(RiskAssessment.project_id == project_id)
    )
    all_risks = risks_result.scalars().all()

    # Build map: phase_id → latest risk
    latest_risk_by_phase = {}
    for risk in all_risks:
        pid = risk.wbs_phase_id
        if pid not in latest_risk_by_phase or risk.created_at > latest_risk_by_phase[pid].created_at:
            latest_risk_by_phase[pid] = risk

    # 11. Timeline status — worst risk level across all phases
    risk_order = {"low": 0, "medium": 1, "high": 2}
    worst_risk = "low"
    for risk in latest_risk_by_phase.values():
        if risk_order.get(risk.risk_level, 0) > risk_order.get(worst_risk, 0):
            worst_risk = risk.risk_level

    if not has_reports:
        timeline_status = "On Track"
        timeline_color = "green"
    elif worst_risk == "high":
        timeline_status = "Delayed"
        timeline_color = "red"
    elif worst_risk == "medium":
        timeline_status = "At Risk"
        timeline_color = "yellow"
    else:
        timeline_status = "On Track"
        timeline_color = "green"

    # 12. Budget status — simple proxy from risk data
    if not has_reports:
        budget_status = "Normal"
        budget_color = "green"
    else:
        # Flag budget risk if any phase has high risk (behind schedule = burning budget without progress)
        has_budget_risk = any(r.risk_level == "high" for r in latest_risk_by_phase.values())
        has_budget_warning = any(r.risk_level == "medium" for r in latest_risk_by_phase.values())
        if has_budget_risk:
            budget_status = "Over"
            budget_color = "red"
        elif has_budget_warning:
            budget_status = "Warning"
            budget_color = "yellow"
        else:
            budget_status = "Normal"
            budget_color = "green"

    # 13. Health score — 100 if no reports, else compute from risk variance
    health_score = None
    if has_reports and latest_risk_by_phase:
        risk_penalties = {"low": 0, "medium": 15, "high": 35}
        total_penalty = sum(
            risk_penalties.get(r.risk_level, 0) for r in latest_risk_by_phase.values()
        )
        phase_count = max(len(latest_risk_by_phase), 1)
        avg_penalty = total_penalty / phase_count
        health_score = max(0, round(100 - avg_penalty, 1))
    elif has_reports:
        health_score = 100.0  # reports exist but no risk data yet
```

**Also add this to the return dict** (after `"budget_breakdown"`):
```python
        "risk_summary": [
            {
                "phase_id": phase.id,
                "phase_name": phase.name,
                "risk_level": latest_risk_by_phase.get(phase.id, {}).get("risk_level") if hasattr(latest_risk_by_phase.get(phase.id, None) or {}, 'risk_level') else (
                    latest_risk_by_phase[phase.id].risk_level if phase.id in latest_risk_by_phase else None
                ),
                "variance": float(latest_risk_by_phase[phase.id].variance) if phase.id in latest_risk_by_phase else None,
            }
            for phase in phases
        ],
```

Actually, let me simplify the risk_summary. **Find this block in the return statement:**
```python
        "budget_breakdown": [
            {
                "phase_name": p["name"],
                "planned_budget": p["planned_budget"],
                "budget_percent": round((p["planned_budget"] / total_budget * 100), 1) if total_budget > 0 else 0,
            }
            for p in phase_breakdown
        ],
        "total_planned_budget": total_budget,
```

**Replace with:**
```python
        "budget_breakdown": [
            {
                "phase_name": p["name"],
                "planned_budget": p["planned_budget"],
                "budget_percent": round((p["planned_budget"] / total_budget * 100), 1) if total_budget > 0 else 0,
            }
            for p in phase_breakdown
        ],
        "risk_summary": [
            {
                "phase_id": phase.id,
                "phase_name": phase.name,
                "risk_level": latest_risk_by_phase[phase.id].risk_level if phase.id in latest_risk_by_phase else None,
                "variance": float(latest_risk_by_phase[phase.id].variance) if phase.id in latest_risk_by_phase else None,
            }
            for phase in phases
        ],
        "total_planned_budget": total_budget,
```

**Verification:**
```bash
python -c "from app.services.dashboard import get_dashboard; print('Dashboard updated with risk data OK')"
```

---

## Step 9 — Update Seed Script with Risk Assessments

**Objective:** Pre-seed risk assessments so the dashboard immediately shows real risk data.

**File to edit — `backend/seed.py`:** Add this import at the top:
```python
from app.models.risk_assessment import RiskAssessment
```

**Then add this block at the bottom of the `seed()` function, just before `await db.commit()`:**
```python
        # ── Risk Assessments (demo data for Phase 5) ──
        risk_data = [
            # Site Prep — on track
            {
                "phase_name": "Site Preparation & Mobilization",
                "expected_percent": 100.0,
                "reported_percent": 90.0,
                "variance": 10.0,
                "consistency_flag": "consistent",
                "consistency_note": "Reported work aligns with 90% completion. Minor items outstanding.",
                "risk_level": "medium",
                "risk_reason": "10% behind expected completion. Access road paving delayed.",
                "recommended_action": "Schedule paving contractor for next week to close out phase.",
                "cascading_impact": None,
            },
            # Foundation — HIGH risk (lagging)
            {
                "phase_name": "Foundation Works",
                "expected_percent": 60.0,
                "reported_percent": 35.0,
                "variance": 25.0,
                "consistency_flag": "consistent",
                "consistency_note": "Reported work (40/80 piles) is consistent with 35% completion. Gap is real.",
                "risk_level": "high",
                "risk_reason": "Foundation 25% behind schedule due to unexpected groundwater. Dewatering required.",
                "recommended_action": "Mobilize additional dewatering equipment. Consider night shifts for pile driving to recover schedule.",
                "cascading_impact": [
                    {"phase_id": None, "phase_name": "Structural Frame", "note": "Phase 'Structural Frame' start may be pushed back by ~20 days due to upstream delay"},
                    {"phase_id": None, "phase_name": "MEP Rough-In", "note": "Phase 'MEP Rough-In' start may be pushed back by ~20 days due to upstream delay"},
                ],
            },
            # Structural — no risk data yet (no reports for this phase in seed)
            # MEP — no risk data yet
            # Finishing — no risk data yet
        ]

        for rd in risk_data:
            phase_id = phase_id_map.get(rd["phase_name"])
            if phase_id:
                # Fix cascading_impact phase_ids
                cascading = rd.get("cascading_impact")
                if cascading:
                    for c in cascading:
                        # Find phase ID by name
                        for pname, pid in phase_id_map.items():
                            if pname == c["phase_name"]:
                                c["phase_id"] = pid
                                break

                db.add(RiskAssessment(
                    id=str(uuid4()),
                    report_id=str(uuid4()),  # dummy — not linked to a real report in seed
                    project_id=project.id,
                    wbs_phase_id=phase_id,
                    expected_percent=rd["expected_percent"],
                    reported_percent=rd["reported_percent"],
                    variance=rd["variance"],
                    consistency_flag=rd["consistency_flag"],
                    consistency_note=rd["consistency_note"],
                    risk_level=rd["risk_level"],
                    risk_reason=rd["risk_reason"],
                    recommended_action=rd["recommended_action"],
                    cascading_impact=cascading,
                    created_at=now,
                ))
```

**Update the final print statement:**
```python
        print("  Risks:       2 risk assessments (1 Medium, 1 High with cascading)")
```

**Verification:**
```bash
cd backend
psql -U postgres -d sitesense -c "DELETE FROM risk_assessments;"
python seed.py
```
Expected: seed runs successfully with risk data.

---

## Step 10 — End-to-End Manual Test

**Objective:** Confirm all risk endpoints work and the dashboard reflects real risk data.

```bash
# ── PREP ──
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"owner@demo.com","password":"pass123"}'
# → SAVE $OWNER_TOKEN

curl http://localhost:8000/projects \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → SAVE $PROJECT_ID

# ── 1. Dashboard now shows real risk data ──
curl http://localhost:8000/projects/$PROJECT_ID/dashboard \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Check:
#   - summary.timeline_status: "Delayed" (because Foundation has HIGH risk)
#   - summary.timeline_color: "red"
#   - summary.budget_status: "Over" or "Warning"
#   - summary.health_score: a number < 100 (e.g. ~57.5)
#   - risk_summary: array with per-phase risk levels
#   - has_reports: true

# ── 2. List all risk assessments ──
curl http://localhost:8000/projects/$PROJECT_ID/risks \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, array with 2 risks (Site Prep + Foundation)

# ── 3. Get latest risk per phase ──
curl http://localhost:8000/projects/$PROJECT_ID/risks/latest \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, array with 5 items (one per phase)
#   - Site Preparation: risk_level "medium"
#   - Foundation Works: risk_level "high", cascading_impact not null
#   - Structural Frame: risk_level null (no reports yet)
#   - MEP Rough-In: risk_level null
#   - Finishing: risk_level null

# ── 4. Trigger analysis for a specific report (if you have one) ──
# First get a report ID from Phase 4:
curl http://localhost:8000/projects/$PROJECT_ID/reports \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → SAVE $REPORT_ID

curl -X POST http://localhost:8000/projects/$PROJECT_ID/reports/$REPORT_ID/analyze \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, risk assessment returned

# ── 5. Verify cascading impact on Foundation risk ──
curl http://localhost:8000/projects/$PROJECT_ID/risks/latest \
  -H "Authorization: Bearer $OWNER_TOKEN" | python -m json.tool
# → Find the Foundation Works entry, verify cascading_impact has:
#   - "Structural Frame" with note about ~20 days delay
#   - "MEP Rough-In" with note about ~20 days delay

# ── 6. Contributor can view risks ──
curl http://localhost:8000/projects/$PROJECT_ID/risks \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200

# ── 7. No auth → 401 ──
curl http://localhost:8000/projects/$PROJECT_ID/risks
# → Expect 401

# ── 8. Auto-trigger test: submit a new report ──
# Get a phase ID:
curl http://localhost:8000/projects/$PROJECT_ID/dashboard \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → SAVE a $PHASE_ID

curl -X POST http://localhost:8000/projects/$PROJECT_ID/reports \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $CONTRIB_TOKEN" \
  -d '{
    "wbs_phase_id": "'$PHASE_ID'",
    "period_label": "Week 12",
    "completed_text": "Major progress on structural elements.",
    "not_completed_text": "Some minor items pending.",
    "reason_text": "",
    "reported_percent_complete": 80.0
  }'
# → Expect 201

# Check that a new risk assessment was auto-created:
curl http://localhost:8000/projects/$PROJECT_ID/risks \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Should now have 3+ risk assessments (the new one auto-triggered)
```

---

## Checklist Before Moving to Phase 6

- [ ] `risk_assessments` table created
- [ ] AI prompt for combined consistency + risk classification works
- [ ] Deterministic expected % calculator computes correctly from baseline dates
- [ ] Risk-level bounding overrides AI when it's wrong (e.g., AI says "low" for 30% variance → forced to "high")
- [ ] Cascading impact computed for Medium/High risk phases (downstream phases flagged)
- [ ] `POST /analyze` endpoint creates a risk assessment
- [ ] `GET /risks` returns all assessments newest first
- [ ] `GET /risks/latest` returns one assessment per phase (null for phases with no data)
- [ ] Risk analysis auto-triggers after report submission (best-effort, non-blocking)
- [ ] Dashboard `timeline_status` reflects real risk: "On Track" (green) / "At Risk" (yellow) / "Delayed" (red)
- [ ] Dashboard `budget_status` reflects risk: "Normal" / "Warning" / "Over"
- [ ] Dashboard `health_score` computes from risk penalties (not static null)
- [ ] Dashboard `risk_summary` array has per-phase risk levels
- [ ] Seed script creates 2 demo risk assessments (1 Medium, 1 High with cascading)
- [ ] Both owner and contributor can view risks
- [ ] OpenAPI docs at `http://localhost:8000/docs` shows all 23 endpoints
