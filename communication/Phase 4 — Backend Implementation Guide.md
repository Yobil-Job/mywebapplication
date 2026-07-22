# Phase 4 — Backend Implementation Guide: Progress Reporting

> **When reading this file:** Follow every step in order. Each step has an objective, exact files to create, exact code to write, and a verification command. This builds on top of Phases 1–3. Phase 4 adds progress report submission, media attachment, and report history endpoints.

---

## Step 1 — New ORM Models (2 tables)

**Objective:** Define the `progress_reports` and `report_media` tables.

**File to create — `backend/app/models/progress_report.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class ProgressReport(Base):
    __tablename__ = "progress_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    wbs_phase_id: Mapped[str] = mapped_column(String(36), ForeignKey("wbs_phases.id", ondelete="CASCADE"), nullable=False, index=True)
    submitted_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    period_label: Mapped[str] = mapped_column(String(50), nullable=False)
    completed_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    not_completed_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reason_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reported_percent_complete: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/report_media.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class ReportMedia(Base):
    __tablename__ = "report_media"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id: Mapped[str] = mapped_column(String(36), ForeignKey("progress_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    file_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    media_type: Mapped[str] = mapped_column(String(20), nullable=False)  # image/video
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to edit — `backend/app/models/__init__.py`:** Add the two new imports. Replace its entire contents with:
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

__all__ = [
    "User", "Project", "ProjectMember",
    "Document", "ProjectExtraction", "WbsPhase", "ScheduleMilestone", "Baseline",
    "ProgressReport", "ReportMedia",
]
```

**Verification:**
```bash
cd backend
python -c "from app.models import ProgressReport, ReportMedia; print('New models loaded OK')"
```

---

## Step 2 — Alembic Migration

**Objective:** Create and run a migration for the 2 new tables.

**File to create — `backend/alembic/versions/003_progress_reports.py`:**
```python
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
```

**What to do:**
```bash
cd backend
alembic upgrade head
```

**Verification:**
```bash
psql -U postgres -d sitesense -c "\dt" | grep -E "progress_reports|report_media"
```
Expected: both tables listed.

---

## Step 3 — Report Schemas

**Objective:** Define request/response schemas for report endpoints.

**File to create — `backend/app/schemas/report.py`:**
```python
from pydantic import BaseModel, field_validator
from datetime import datetime


class ReportCreate(BaseModel):
    wbs_phase_id: str
    period_label: str
    completed_text: str = ""
    not_completed_text: str = ""
    reason_text: str = ""
    reported_percent_complete: float

    @field_validator("reported_percent_complete")
    @classmethod
    def percent_in_range(cls, v: float) -> float:
        if v < 0 or v > 100:
            raise ValueError("reported_percent_complete must be between 0 and 100")
        return v

    @field_validator("period_label")
    @classmethod
    def period_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("period_label cannot be empty")
        return v.strip()


class ReportMediaResponse(BaseModel):
    id: str
    file_url: str
    file_name: str
    file_size: int
    media_type: str
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class ReportListItem(BaseModel):
    id: str
    project_id: str
    wbs_phase_id: str
    wbs_phase_name: str
    submitted_by: str
    submitted_by_name: str
    period_label: str
    completed_text: str
    not_completed_text: str
    reason_text: str
    reported_percent_complete: float
    submitted_at: datetime
    media_count: int
    media_thumbnails: list[str]  # first 3 media URLs for card display

    model_config = {"from_attributes": True}


class ReportDetail(BaseModel):
    id: str
    project_id: str
    wbs_phase_id: str
    wbs_phase_name: str
    submitted_by: str
    submitted_by_name: str
    period_label: str
    completed_text: str
    not_completed_text: str
    reason_text: str
    reported_percent_complete: float
    submitted_at: datetime
    media: list[ReportMediaResponse]

    model_config = {"from_attributes": True}
```

**Verification:**
```bash
python -c "from app.schemas.report import ReportCreate, ReportListItem, ReportDetail, ReportMediaResponse; print('Report schemas loaded OK')"
```

---

## Step 4 — Report Service

**Objective:** Build the business logic for creating reports, listing reports, getting report detail, and attaching media.

**File to create — `backend/app/services/report.py`:**
```python
import os
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.progress_report import ProgressReport
from app.models.report_media import ReportMedia
from app.models.wbs_phase import WbsPhase
from app.models.project_member import ProjectMember
from app.models.user import User
from app.config import get_settings
from app.lib.storage import save_upload

settings = get_settings()

ALLOWED_MEDIA_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp", "mp4", "mov", "avi", "webm"}
IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
VIDEO_EXTENSIONS = {"mp4", "mov", "avi", "webm"}
MAX_MEDIA_SIZE_MB = 50


async def create_report(
    db: AsyncSession, project_id: str, user_id: str, data: dict
) -> ProgressReport:
    """Create a new progress report."""
    # Validate phase belongs to project
    phase_result = await db.execute(
        select(WbsPhase).where(
            WbsPhase.id == data["wbs_phase_id"],
            WbsPhase.project_id == project_id,
        )
    )
    phase = phase_result.scalar_one_or_none()
    if phase is None:
        raise HTTPException(status_code=400, detail="WBS phase not found in this project")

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


async def list_reports(db: AsyncSession, project_id: str) -> list[dict]:
    """List all reports for a project, newest first."""
    result = await db.execute(
        select(ProgressReport, WbsPhase.name, User.name)
        .join(WbsPhase, ProgressReport.wbs_phase_id == WbsPhase.id)
        .join(User, ProgressReport.submitted_by == User.id)
        .where(ProgressReport.project_id == project_id)
        .order_by(ProgressReport.submitted_at.desc())
    )
    rows = result.all()

    reports = []
    for report, phase_name, user_name in rows:
        # Get media count and thumbnails
        media_result = await db.execute(
            select(ReportMedia).where(ReportMedia.report_id == report.id)
        )
        media_items = media_result.scalars().all()
        thumbnails = [m.file_url for m in media_items[:3]]

        reports.append({
            "id": report.id,
            "project_id": report.project_id,
            "wbs_phase_id": report.wbs_phase_id,
            "wbs_phase_name": phase_name,
            "submitted_by": report.submitted_by,
            "submitted_by_name": user_name,
            "period_label": report.period_label,
            "completed_text": report.completed_text,
            "not_completed_text": report.not_completed_text,
            "reason_text": report.reason_text,
            "reported_percent_complete": float(report.reported_percent_complete),
            "submitted_at": report.submitted_at,
            "media_count": len(media_items),
            "media_thumbnails": thumbnails,
        })
    return reports


async def get_report_detail(db: AsyncSession, project_id: str, report_id: str) -> dict | None:
    """Get a single report with all its media."""
    result = await db.execute(
        select(ProgressReport, WbsPhase.name, User.name)
        .join(WbsPhase, ProgressReport.wbs_phase_id == WbsPhase.id)
        .join(User, ProgressReport.submitted_by == User.id)
        .where(
            ProgressReport.id == report_id,
            ProgressReport.project_id == project_id,
        )
    )
    row = result.one_or_none()
    if row is None:
        return None

    report, phase_name, user_name = row

    media_result = await db.execute(
        select(ReportMedia).where(ReportMedia.report_id == report.id).order_by(ReportMedia.uploaded_at)
    )
    media_items = media_result.scalars().all()

    return {
        "id": report.id,
        "project_id": report.project_id,
        "wbs_phase_id": report.wbs_phase_id,
        "wbs_phase_name": phase_name,
        "submitted_by": report.submitted_by,
        "submitted_by_name": user_name,
        "period_label": report.period_label,
        "completed_text": report.completed_text,
        "not_completed_text": report.not_completed_text,
        "reason_text": report.reason_text,
        "reported_percent_complete": float(report.reported_percent_complete),
        "submitted_at": report.submitted_at,
        "media": [
            {
                "id": m.id,
                "file_url": m.file_url,
                "file_name": m.file_name,
                "file_size": m.file_size,
                "media_type": m.media_type,
                "uploaded_at": m.uploaded_at,
            }
            for m in media_items
        ],
    }


async def attach_media(
    db: AsyncSession, project_id: str, report_id: str, file: UploadFile
) -> ReportMedia:
    """Attach a photo/video to an existing report."""
    # Verify report exists and belongs to project
    report_result = await db.execute(
        select(ProgressReport).where(
            ProgressReport.id == report_id,
            ProgressReport.project_id == project_id,
        )
    )
    report = report_result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    # Validate file extension
    filename = file.filename or "file"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_MEDIA_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed: .{ext}. Allowed: {', '.join(sorted(ALLOWED_MEDIA_EXTENSIONS))}",
        )

    # Determine media type
    if ext in IMAGE_EXTENSIONS:
        media_type = "image"
    elif ext in VIDEO_EXTENSIONS:
        media_type = "video"
    else:
        media_type = "image"  # fallback

    # Check file size
    content = await file.read()
    file_size = len(content)
    await file.seek(0)
    max_bytes = MAX_MEDIA_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(status_code=400, detail=f"File too large: {file_size} bytes. Max: {max_bytes} bytes")

    # Save file to uploads/{project_id}/reports/{report_id}/
    report_dir = os.path.join(settings.UPLOAD_DIR, project_id, "reports", report_id)
    os.makedirs(report_dir, exist_ok=True)

    file_path = os.path.join(report_dir, filename)
    with open(file_path, "wb") as f:
        f.write(content)

    file_url = f"{settings.UPLOAD_DIR}/{project_id}/reports/{report_id}/{filename}"

    media = ReportMedia(
        id=str(uuid4()),
        report_id=report_id,
        file_url=file_url,
        file_name=filename,
        file_size=file_size,
        media_type=media_type,
        uploaded_at=datetime.now(timezone.utc),
    )
    db.add(media)
    await db.flush()
    return media
```

**Verification:**
```bash
python -c "from app.services.report import create_report, list_reports, get_report_detail, attach_media; print('Report service loaded OK')"
```

---

## Step 5 — Report Router

**Objective:** Build the 4 report endpoints.

**File to create — `backend/app/routers/reports.py`:**
```python
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.report import ReportCreate, ReportListItem, ReportDetail, ReportMediaResponse
from app.services.report import create_report, list_reports, get_report_detail, attach_media

router = APIRouter(tags=["reports"])


@router.post("/projects/{project_id}/reports", response_model=ReportListItem, status_code=status.HTTP_201_CREATED)
async def submit_report(
    project_id: str,
    report_in: ReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = await create_report(db, project_id=project_id, user_id=current_user.id, data=report_in.model_dump())
    # Return the full list item format
    detail = await get_report_detail(db, project_id=project_id, report_id=report.id)
    return detail


@router.get("/projects/{project_id}/reports", response_model=list[ReportListItem])
async def get_reports(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await list_reports(db, project_id=project_id)


@router.get("/projects/{project_id}/reports/{report_id}", response_model=ReportDetail)
async def get_report(
    project_id: str,
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_report_detail(db, project_id=project_id, report_id=report_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return result


@router.post(
    "/projects/{project_id}/reports/{report_id}/media",
    response_model=ReportMediaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_media(
    project_id: str,
    report_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    media = await attach_media(db, project_id=project_id, report_id=report_id, file=file)
    return media
```

**File to edit — `backend/app/main.py`:** Add the reports router. Replace its entire contents with:
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, projects, documents, dashboard, reports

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


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Verification — restart server:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
Open `http://localhost:8000/docs` — you should see 4 new report endpoints. Total endpoints should now be 20.

---

## Step 6 — Update Dashboard to Reflect Reports

**Objective:** Update the dashboard service so `has_reports` is `true` when reports exist, and `health_score` starts computing from real data.

**File to edit — `backend/app/services/dashboard.py`:** Add these imports at the top (keep all existing code):
```python
from app.models.progress_report import ProgressReport
from app.models.wbs_phase import WbsPhase as WbsPhaseModel
```

**Then find this block in the `get_dashboard` function** (around the `has_reports` line):
```python
    # 11. Health score (no reports yet = show null with tooltip)
    health_score = None
    has_reports = False  # Will be True when Phase 4 exists
```

**Replace it with:**
```python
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

**Verification:**
```bash
python -c "from app.services.dashboard import get_dashboard; print('Dashboard updated OK')"
```

---

## Step 7 — Update Seed Script with Reports

**Objective:** Add demo progress reports so the dashboard has real data and Phase 5 has something to analyze.

**File to edit — `backend/seed.py`:** Add these imports at the top (after existing imports):
```python
from app.models.progress_report import ProgressReport
from app.models.report_media import ReportMedia
```

**Then add this block at the bottom of the `seed()` function, just before `await db.commit()`:**
```python
        # ── Progress Reports (demo data for Phase 4/5) ──
        # Get phase IDs
        phase_list_result = await db.execute(
            select(WbsPhase).where(WbsPhase.project_id == project.id).order_by(WbsPhase.order_index)
        )
        all_phases = phase_list_result.scalars().all()
        phase_id_map = {p.name: p.id for p in all_phases}

        reports_data = [
            # On-track report — Site Prep
            {
                "phase_name": "Site Preparation & Mobilization",
                "period_label": "Week 2",
                "completed_text": "Site clearing completed. Temporary fencing installed. Water and power connections established.",
                "not_completed_text": "Access road not yet paved.",
                "reason_text": "",
                "reported_percent_complete": 90.0,
            },
            # Lagging report — Foundation (this one should trigger risk in Phase 5)
            {
                "phase_name": "Foundation Works",
                "period_label": "Week 6",
                "completed_text": "Piling works started. 40 of 80 piles driven.",
                "not_completed_text": "Pile cap construction not started. Excavation behind schedule due to unexpected groundwater.",
                "reason_text": "Groundwater encountered at 3m depth, dewatering required. Additional equipment mobilized.",
                "reported_percent_complete": 35.0,
            },
            # On-track report — Structural
            {
                "phase_name": "Structural Frame",
                "period_label": "Week 14",
                "completed_text": "Ground floor slab poured. First floor columns forming started.",
                "not_completed_text": "First floor slab not yet started.",
                "reason_text": "",
                "reported_percent_complete": 15.0,
            },
            # Another lagging report for demo
            {
                "phase_name": "Foundation Works",
                "period_label": "Week 8",
                "completed_text": "60 of 80 piles driven. Pile cap excavation started for Grid A-C.",
                "not_completed_text": "Pile caps for Grid D-F delayed. Concrete delivery schedule conflicts.",
                "reason_text": "Supplier delay on grade 40 concrete. Alternative supplier contacted.",
                "reported_percent_complete": 55.0,
            },
        ]

        for rd in reports_data:
            phase_id = phase_id_map.get(rd["phase_name"])
            if phase_id:
                db.add(ProgressReport(
                    id=str(uuid4()),
                    project_id=project.id,
                    wbs_phase_id=phase_id,
                    submitted_by=contributor.id,
                    period_label=rd["period_label"],
                    completed_text=rd["completed_text"],
                    not_completed_text=rd["not_completed_text"],
                    reason_text=rd["reason_text"],
                    reported_percent_complete=rd["reported_percent_complete"],
                    submitted_at=now,
                ))
```

**Also update the final print statement** to mention reports:
```python
        print("  Reports:     4 demo progress reports (2 for Foundation with lag)")
```

**Verification:**
```bash
cd backend
# Delete old seed data first (since we're adding new tables)
psql -U postgres -d sitesense -c "DELETE FROM report_media; DELETE FROM progress_reports;"
python seed.py
```
Expected: `Seeded successfully: ... Reports: 4 demo progress reports (2 for Foundation with lag)`

---

## Step 8 — End-to-End Manual Test

**Objective:** Confirm all report endpoints work correctly.

```bash
# ── PREP: Login as contributor ──
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"site@demo.com","password":"pass123"}'
# → SAVE access_token as $CONTRIB_TOKEN

# Get project ID
curl http://localhost:8000/projects \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → SAVE project id as $PROJECT_ID

# Get a WBS phase ID (from extraction or dashboard)
curl http://localhost:8000/projects/$PROJECT_ID/dashboard \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → SAVE a phase id as $PHASE_ID

# ── 1. Submit a new report ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/reports \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $CONTRIB_TOKEN" \
  -d '{
    "wbs_phase_id": "'$PHASE_ID'",
    "period_label": "Week 10",
    "completed_text": "Excavation completed for Grid A-C.",
    "not_completed_text": "Grid D-F excavation pending.",
    "reason_text": "Delay due to underground utilities.",
    "reported_percent_complete": 65.0
  }'
# → Expect 201, report created with wbs_phase_name and submitted_by_name

# ── 2. List reports ──
curl http://localhost:8000/projects/$PROJECT_ID/reports \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200, array of reports (including seed data + new one)

# ── 3. Get report detail ──
# SAVE report id from step 1 as $REPORT_ID
curl http://localhost:8000/projects/$PROJECT_ID/reports/$REPORT_ID \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200, full report with media: []

# ── 4. Attach media to report ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/reports/$REPORT_ID/media \
  -H "Authorization: Bearer $CONTRIB_TOKEN" \
  -F "file=@photo.jpg"
# → Expect 201, media attached with media_type: "image"

# ── 5. Get report detail again (should show media) ──
curl http://localhost:8000/projects/$PROJECT_ID/reports/$REPORT_ID \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200, media array has 1 item

# ── 6. List reports shows media_count ──
curl http://localhost:8000/projects/$PROJECT_ID/reports \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Find the report with id $REPORT_ID, should have media_count: 1

# ── 7. Owner can also view reports ──
curl http://localhost:8000/projects/$PROJECT_ID/reports \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200

# ── 8. Dashboard now shows has_reports: true ──
curl http://localhost:8000/projects/$PROJECT_ID/dashboard \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → has_reports: true, health_score may now have a value

# ── 9. Invalid phase returns 400 ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/reports \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $CONTRIB_TOKEN" \
  -d '{"wbs_phase_id":"nonexistent","period_label":"Week 1","reported_percent_complete":50}'
# → Expect 400 "WBS phase not found in this project"

# ── 10. Percent out of range returns 422 ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/reports \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $CONTRIB_TOKEN" \
  -d '{"wbs_phase_id":"'$PHASE_ID'","period_label":"Week 1","reported_percent_complete":150}'
# → Expect 422 validation error

# ── 11. No auth → 401 ──
curl http://localhost:8000/projects/$PROJECT_ID/reports
# → Expect 401
```

---

## Checklist Before Moving to Phase 5

- [ ] 2 new tables created (`progress_reports`, `report_media`)
- [ ] `POST /projects/{id}/reports` creates a report with validation (phase belongs to project, percent 0–100)
- [ ] `GET /projects/{id}/reports` returns all reports with phase name, submitter name, media count, thumbnails
- [ ] `GET /projects/{id}/reports/{reportId}` returns full report detail with media array
- [ ] `POST /projects/{id}/reports/{reportId}/media` attaches a file (image/video) to a report
- [ ] Media upload validates file type and size
- [ ] Both owner and contributor can view reports
- [ ] Both owner and contributor can submit reports
- [ ] Dashboard `has_reports` is `true` when reports exist
- [ ] Dashboard `health_score` computes a basic value when reports exist
- [ ] Seed script creates 4 demo reports (2 for Foundation with lagging % for Phase 5 demo)
- [ ] OpenAPI docs at `http://localhost:8000/docs` shows all 20 endpoints
