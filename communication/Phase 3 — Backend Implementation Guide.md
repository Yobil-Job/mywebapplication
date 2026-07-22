# Phase 3 — Backend Implementation Guide: Dashboard

> **When reading this file:** Follow every step in order. Each step has an objective, exact files to create, exact code to write, and a verification command. This builds on top of Phase 1 and Phase 2 — the database, auth, project, document, extraction, and baseline endpoints already exist. Phase 3 adds one aggregation endpoint that computes project health from the locked baseline.

---

## Step 1 — Dashboard Service

**Objective:** Build the service that computes dashboard data from the locked baseline + current date. No new database tables needed — everything is computed on the fly.

**File to create — `backend/app/services/dashboard.py`:**
```python
from datetime import date, datetime, timezone, timedelta
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.baseline import Baseline
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.project import Project
from app.models.user import User


async def get_dashboard(db: AsyncSession, project_id: str) -> dict:
    """
    Compute the dashboard payload for a project.
    Reads from baseline, extraction, WBS phases, and milestones.
    Returns a single dict with all data the frontend needs.
    """
    # 1. Get project
    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    # 2. Get baseline
    bl_result = await db.execute(select(Baseline).where(Baseline.project_id == project_id))
    baseline = bl_result.scalar_one_or_none()
    has_baseline = baseline is not None

    # 3. Get extraction (for project_info like start_date, budget)
    ext_result = await db.execute(select(ProjectExtraction).where(ProjectExtraction.project_id == project_id))
    extraction = ext_result.scalar_one_or_none()
    project_info = extraction.extracted_project_info if extraction else {}

    # 4. Get WBS phases
    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    # 5. Get milestones
    miles_result = await db.execute(
        select(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id)
    )
    milestones = miles_result.scalars().all()

    # 6. Compute project start date from extraction info
    start_date = _parse_date(project_info.get("start_date"))
    end_date = _parse_date(project_info.get("end_date"))
    total_budget = project_info.get("total_budget") or float(project.budget or 0)

    today = date.today()

    # 7. Compute current phase
    current_phase = _compute_current_phase(phases, start_date, today)
    total_phases = len(phases)

    # 8. Compute phase-by-phase breakdown with progress info
    phase_breakdown = []
    for phase in phases:
        phase_start = _offset_date(start_date, phase.planned_start_offset_weeks)
        phase_end = _offset_date(start_date, phase.planned_start_offset_weeks + phase.planned_duration_weeks)

        # Expected percent: linear interpolation based on today
        if phase_start and phase_end:
            if today < phase_start:
                expected_percent = 0.0
            elif today > phase_end:
                expected_percent = 100.0
            else:
                total_days = (phase_end - phase_start).days
                elapsed_days = (today - phase_start).days
                expected_percent = round(min(100.0, (elapsed_days / max(total_days, 1)) * 100), 1)
        else:
            expected_percent = 0.0

        # Milestones for this phase
        phase_milestones = [
            {
                "id": m.id,
                "title": m.title,
                "period_type": m.period_type,
                "period_label": m.period_label,
                "expected_percent_complete": float(m.expected_percent_complete),
            }
            for m in milestones if m.wbs_phase_id == phase.id
        ]

        phase_breakdown.append({
            "id": phase.id,
            "name": phase.name,
            "order_index": phase.order_index,
            "planned_duration_weeks": phase.planned_duration_weeks,
            "planned_budget": float(phase.planned_budget),
            "planned_start_offset_weeks": phase.planned_start_offset_weeks,
            "planned_start_date": phase_start.isoformat() if phase_start else None,
            "planned_end_date": phase_end.isoformat() if phase_end else None,
            "expected_percent": expected_percent,
            "is_current": current_phase["id"] == phase.id if current_phase else False,
            "milestones": phase_milestones,
        })

    # 9. Timeline status (default: "On Track" — becomes real in Phase 5)
    timeline_status = "On Track"
    timeline_color = "green"

    # 10. Budget status (default: "Normal" — becomes real in Phase 5)
    budget_status = "Normal"
    budget_color = "green"

    # 11. Health score (no reports yet = show null with tooltip)
    health_score = None
    has_reports = False  # Will be True when Phase 4 exists

    # 12. Build response
    return {
        "project_id": project_id,
        "project_name": project.name,
        "has_baseline": has_baseline,
        "has_reports": has_reports,
        "project_info": {
            "contractor_name": project_info.get("contractor_name"),
            "start_date": project_info.get("start_date"),
            "end_date": project_info.get("end_date"),
            "total_budget": total_budget,
            "duration_months": project.duration_months,
        },
        "summary": {
            "health_score": health_score,
            "timeline_status": timeline_status,
            "timeline_color": timeline_color,
            "budget_status": budget_status,
            "budget_color": budget_color,
            "current_phase": {
                "name": current_phase["name"] if current_phase else None,
                "order_index": current_phase["order_index"] if current_phase else None,
                "phase_x_of_y": f"Phase {(current_phase['order_index'] + 1) if current_phase else 0} of {total_phases}",
            } if current_phase else None,
            "total_phases": total_phases,
        },
        "phase_breakdown": phase_breakdown,
        "budget_breakdown": [
            {
                "phase_name": p["name"],
                "planned_budget": p["planned_budget"],
                "budget_percent": round((p["planned_budget"] / total_budget * 100), 1) if total_budget > 0 else 0,
            }
            for p in phase_breakdown
        ],
        "total_planned_budget": total_budget,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }


def _compute_current_phase(phases: list, start_date: date | None, today: date) -> dict | None:
    """Find the WBS phase whose date range contains today."""
    if not phases or not start_date:
        return phases[0] if phases else None

    for phase in phases:
        phase_start = _offset_date(start_date, phase.planned_start_offset_weeks)
        phase_end = _offset_date(start_date, phase.planned_start_offset_weeks + phase.planned_duration_weeks)
        if phase_start and phase_end and phase_start <= today <= phase_end:
            return {"id": phase.id, "name": phase.name, "order_index": phase.order_index}

    # If today is before all phases, return the first phase
    first_phase = phases[0]
    first_start = _offset_date(start_date, first_phase.planned_start_offset_weeks)
    if first_start and today < first_start:
        return {"id": first_phase.id, "name": first_phase.name, "order_index": first_phase.order_index}

    # If today is after all phases, return the last phase
    last_phase = phases[-1]
    last_end = _offset_date(start_date, last_phase.planned_start_offset_weeks + last_phase.planned_duration_weeks)
    if last_end and today > last_end:
        return {"id": last_phase.id, "name": last_phase.name, "order_index": last_phase.order_index}

    # Fallback: first phase
    return {"id": first_phase.id, "name": first_phase.name, "order_index": first_phase.order_index}


def _parse_date(date_str: str | None) -> date | None:
    if not date_str:
        return None
    try:
        return date.fromisoformat(date_str)
    except (ValueError, TypeError):
        return None


def _offset_date(base: date | None, offset_weeks: int) -> date | None:
    if base is None:
        return None
    return base + timedelta(weeks=offset_weeks)
```

**What this does:** Given a project ID, queries all baseline/extraction/WBS/milestone data and returns a single dashboard payload. The computation is entirely deterministic (no AI calls). Key calculations:
- **Current phase:** which WBS phase's date range contains today
- **Expected percent per phase:** linear interpolation `(elapsed_days / total_days) * 100`
- **Health score:** `None` (no reports yet — honest, not fake)
- **Timeline/Budget status:** defaults to "On Track"/"Normal" (Phase 5 will override)

**Verification:**
```bash
cd backend
python -c "from app.services.dashboard import get_dashboard; print('Dashboard service loaded OK')"
```

---

## Step 2 — Dashboard Schema

**Objective:** Define the response schema for the dashboard endpoint.

**File to create — `backend/app/schemas/dashboard.py`:**
```python
from pydantic import BaseModel


class DashboardCurrentPhase(BaseModel):
    name: str | None
    order_index: int | None
    phase_x_of_y: str


class DashboardSummary(BaseModel):
    health_score: float | None
    timeline_status: str
    timeline_color: str
    budget_status: str
    budget_color: str
    current_phase: DashboardCurrentPhase | None
    total_phases: int


class DashboardMilestone(BaseModel):
    id: str
    title: str
    period_type: str
    period_label: str
    expected_percent_complete: float


class DashboardPhase(BaseModel):
    id: str
    name: str
    order_index: int
    planned_duration_weeks: int
    planned_budget: float
    planned_start_offset_weeks: int
    planned_start_date: str | None
    planned_end_date: str | None
    expected_percent: float
    is_current: bool
    milestones: list[DashboardMilestone]


class DashboardBudgetItem(BaseModel):
    phase_name: str
    planned_budget: float
    budget_percent: float


class DashboardResponse(BaseModel):
    project_id: str
    project_name: str
    has_baseline: bool
    has_reports: bool
    project_info: dict
    summary: DashboardSummary
    phase_breakdown: list[DashboardPhase]
    budget_breakdown: list[DashboardBudgetItem]
    total_planned_budget: float
    computed_at: str
```

**Verification:**
```bash
python -c "from app.schemas.dashboard import DashboardResponse; print('Dashboard schema loaded OK')"
```

---

## Step 3 — Dashboard Router

**Objective:** Add the single `GET /projects/{id}/dashboard` endpoint.

**File to create — `backend/app/routers/dashboard.py`:**
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.dashboard import DashboardResponse
from app.services.dashboard import get_dashboard

router = APIRouter(tags=["dashboard"])


@router.get("/projects/{project_id}/dashboard", response_model=DashboardResponse)
async def dashboard(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get computed dashboard data for a project.
    Returns health score, timeline status, budget status, current phase,
    phase-by-phase breakdown, and budget breakdown.
    All computed from the locked baseline — no AI calls.
    """
    return await get_dashboard(db, project_id=project_id)
```

**File to edit — `backend/app/main.py`:** Add the dashboard router. Replace its entire contents with:
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, projects, documents, dashboard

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


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Verification — restart server:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
Open `http://localhost:8000/docs` — you should see the new `GET /projects/{id}/dashboard` endpoint. Total endpoints should now be 16.

---

## Step 4 — Update Seed Script

**Objective:** Ensure the seed script creates data that produces a meaningful dashboard response. The seed data from Phase 2 already has a locked baseline with 5 phases and milestones, so the dashboard endpoint will work immediately.

No changes needed to `seed.py` from Phase 2 — the seeded data already includes:
- A project with `status: "active"`
- A locked baseline
- 5 WBS phases with offsets and durations
- 12 schedule milestones
- Extraction with `start_date: "2026-08-01"` and `end_date: "2028-02-01"`

**Verification:**
```bash
cd backend
python seed.py
```
Should print `Database already seeded. Skipping.` (since Phase 2 seed already ran).

---

## Step 5 — End-to-End Manual Test

**Objective:** Confirm the dashboard endpoint returns meaningful computed data.

```bash
# ── PREP: Login as owner ──
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"owner@demo.com","password":"pass123"}'
# → SAVE access_token as $OWNER_TOKEN

# Get the project ID (from seed output or from list projects)
curl http://localhost:8000/projects \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → SAVE the project id as $PROJECT_ID

# ── 1. Get dashboard (with baseline locked) ──
curl http://localhost:8000/projects/$PROJECT_ID/dashboard \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200 with full dashboard payload

# ── Verify response structure ──
# The response should contain:
# {
#   "project_id": "...",
#   "project_name": "Skyline Tower Complex",
#   "has_baseline": true,
#   "has_reports": false,
#   "project_info": {
#     "contractor_name": "BuildRight Construction LLC",
#     "start_date": "2026-08-01",
#     "end_date": "2028-02-01",
#     "total_budget": 25000000
#   },
#   "summary": {
#     "health_score": null,
#     "timeline_status": "On Track",
#     "timeline_color": "green",
#     "budget_status": "Normal",
#     "budget_color": "green",
#     "current_phase": {
#       "name": "...",
#       "order_index": 0,
#       "phase_x_of_y": "Phase 1 of 5"
#     },
#     "total_phases": 5
#   },
#   "phase_breakdown": [ ... 5 phases with expected_percent, milestones, is_current ... ],
#   "budget_breakdown": [ ... 5 items with planned_budget and budget_percent ... ],
#   "total_planned_budget": 25000000,
#   "computed_at": "..."
# }

# ── 2. Verify current phase logic ──
# Since project starts 2026-08-01, check what the current phase is:
# - If today < 2026-08-01: current phase should be "Site Preparation & Mobilization" (first phase)
# - If today is within a phase's date range: that phase should be current
# - If today > 2028-02-01: current phase should be "Finishing & Handover" (last phase)

# ── 3. Verify expected_percent computation ──
# Each phase in phase_breakdown should have expected_percent:
# - 0.0 if today is before the phase starts
# - 100.0 if today is after the phase ends
# - linear interpolation if today is within the phase

# ── 4. Verify budget_breakdown ──
# Should have 5 items, each with budget_percent = (phase_budget / total_budget) * 100
# Sum of all budget_percents should be ~100.0

# ── 5. Verify has_reports is false ──
# Since Phase 4 (progress reports) doesn't exist yet, has_reports should be false
# This tells the frontend to show "No progress reports yet" banner

# ── 6. Dashboard for project WITHOUT baseline ──
# Create a new project, don't lock baseline:
curl -X POST http://localhost:8000/projects \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"name":"Test Project","location":"Abu Dhabi","budget":5000000,"duration_months":6}'
# SAVE the new project id as $NEW_PROJECT_ID

curl http://localhost:8000/projects/$NEW_PROJECT_ID/dashboard \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200 with has_baseline: false, phase_breakdown: [], summary with all nulls

# ── 7. Contributor can also view dashboard ──
curl http://localhost:8000/projects/$PROJECT_ID/dashboard \
  -H "Authorization: Bearer $CONTRIB_TOKEN"
# → Expect 200 (same data as owner)

# ── 8. No auth → 401 ──
curl http://localhost:8000/projects/$PROJECT_ID/dashboard
# → Expect 401
```

---

## Step 6 — Test with Different Dates (Optional)

**Objective:** Verify the dashboard computes correctly for different project timeframes by temporarily modifying the seed data.

This step is optional but useful to confirm the `expected_percent` and `current_phase` logic works across different scenarios.

**Test scenario 1: Project starts in the future**
```python
# In seed.py, temporarily change start_date to "2027-01-01"
# Run seed.py (delete old data first), then check dashboard
# Expected: all phases have expected_percent = 0.0, current phase = first phase
```

**Test scenario 2: Project is mid-way through**
```python
# Set start_date to "2026-01-01" (started 6 months ago)
# Expected: some phases at 0%, some at partial %, one is current
```

**Test scenario 3: Project is past end date**
```python
# Set start_date to "2024-01-01" with end_date "2024-06-01"
# Expected: all phases at 100%, current phase = last phase
```

These tests confirm the date math is correct without needing real-time data.

---

## Checklist Before Moving to Phase 4

- [ ] `GET /projects/{id}/dashboard` returns 200 with full payload
- [ ] `has_baseline: true` when baseline is locked
- [ ] `has_baseline: false` when no baseline exists
- [ ] `has_reports: false` (Phase 4 doesn't exist yet)
- [ ] `summary.current_phase` correctly identifies which phase contains today's date
- [ ] `summary.current_phase.phase_x_of_y` shows "Phase X of N" string
- [ ] `summary.timeline_status` defaults to "On Track"
- [ ] `summary.budget_status` defaults to "Normal"
- [ ] `summary.health_score` is `null` (no reports yet — honest)
- [ ] `phase_breakdown` has all phases in order with `expected_percent` computed
- [ ] `phase_breakdown[].is_current` is `true` only for the current phase
- [ ] `phase_breakdown[].milestones` lists milestones per phase
- [ ] `budget_breakdown` has all phases with correct `budget_percent`
- [ ] `total_planned_budget` matches sum of all phase budgets
- [ ] `project_info` includes contractor_name, start_date, end_date, total_budget
- [ ] Contributor can view dashboard (read-only access)
- [ ] No auth returns 401
- [ ] OpenAPI docs at `http://localhost:8000/docs` shows all 16 endpoints
