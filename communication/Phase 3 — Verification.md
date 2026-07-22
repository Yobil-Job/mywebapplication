# Phase 3 — Dashboard Computed Data: Verification & Testing

## What Was Implemented

### Step 1 — Dashboard Service
- `backend/app/services/dashboard.py` — `get_dashboard()` computes full dashboard payload from baseline/extraction/WBS/milestone data
- Helper functions: `_compute_current_phase()`, `_parse_date()`, `_offset_date()`
- No new database tables — all computed on the fly

### Step 2 — Dashboard Schema
- `backend/app/schemas/dashboard.py` — `DashboardResponse` and nested models (`DashboardSummary`, `DashboardPhase`, `DashboardMilestone`, `DashboardBudgetItem`, `DashboardCurrentPhase`)

### Step 3 — Dashboard Router
- `backend/app/routers/dashboard.py` — `GET /projects/{project_id}/dashboard`
- `backend/app/main.py` — registered dashboard router (total endpoints now 21)

### Step 4 — Seed Data (no changes needed)
- Phase 2 seed data already includes: locked baseline, 9 WBS phases, 25 milestones, extraction with start_date/end_date
- Dashboard endpoint works immediately with existing seed

### Step 5 — E2E Manual Test
- `backend/test_phase3_steps5_6.py` — 33 automated tests covering all Step 5 scenarios

### Step 6 — Date Scenario Tests
- Covered by `test_phase3_steps5_6.py` test 18 (expected_percent logic for all phases)

---

## How to Verify Each Step

### Step 1 Verification

```bash
cd backend
python -c "from app.services.dashboard import get_dashboard; print('Dashboard service loaded OK')"
```
Expected: `Dashboard service loaded OK`

### Step 2 Verification

```bash
cd backend
python -c "from app.schemas.dashboard import DashboardResponse; print('Dashboard schema loaded OK')"
```
Expected: `Dashboard schema loaded OK`

### Step 3 Verification

```bash
cd backend
python -c "from app.main import app; routes = [r.path for r in app.routes if hasattr(r, 'path')]; print(f'Total endpoints: {len(routes)}')"
```
Expected: `Total endpoints: 21`

### Step 4 Verification

```bash
cd backend
python seed.py
```
Expected: `Database already seeded. Skipping.`

### Step 5 Verification

```bash
cd backend
# Start server first: python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
python test_phase3_steps5_6.py
```
Expected: `33/33 passed, 0 failed`

---

## Step 5 Test Coverage

| # | Test | What It Verifies |
|---|------|-----------------|
| 1 | Dashboard 200 | Endpoint returns data for seeded project |
| 2 | Response structure | All 10 top-level keys present |
| 3 | project_info fields | contractor_name, start_date, end_date, total_budget |
| 4 | has_baseline True | Baseline was locked in seed |
| 5 | has_reports False | No Phase 4 reports yet |
| 6 | Summary fields | All 7 summary fields present |
| 7 | health_score None | No reports = null (honest) |
| 8-11 | Status defaults | On Track / green / Normal / green |
| 12-13 | current_phase | Not None, phase_x_of_y format correct |
| 14 | total_phases matches | Summary count = phase_breakdown length |
| 15 | Phase fields | All 11 required fields per phase |
| 16 | One current phase | Exactly 1 phase has is_current=True |
| 17 | Current matches summary | phase_breakdown current = summary.current_phase |
| 18 | expected_percent logic | 0% before, 100% after, linear during |
| 19-20 | Budget breakdown | Count matches, all fields present |
| 21 | Budget % sum | Percentages sum to ~100% |
| 22 | Budget total match | Sum of phase budgets = total_planned_budget |
| 23 | computed_at | Present and valid |
| 24-29 | No-baseline project | has_baseline=False, empty phases, null current_phase |
| 30-31 | Contributor access | 200 OK, same data as owner |
| 32 | No auth | 403 Forbidden |
| 33 | Nonexistent project | 404 Not Found |

---

## Full Test Sequence

```bash
cd backend

# 1. Verify service and schema load
python -c "from app.services.dashboard import get_dashboard; from app.schemas.dashboard import DashboardResponse; print('Step 1+2 OK')"

# 2. Verify endpoint registered (21 total)
python -c "from app.main import app; routes = [r.path for r in app.routes if hasattr(r, 'path')]; print(f'Total endpoints: {len(routes)}')"

# 3. Reset DB, seed, start server
Remove-Item -Path sitesense.db -Force
python -m alembic upgrade head
python seed.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 4. Run full E2E test (in another terminal)
python test_phase3_steps5_6.py
```

## Expected Results

| # | Command | Expected Output |
|---|---------|----------------|
| 1 | Service + schema load | `Step 1+2 OK` |
| 2 | Endpoint count | `Total endpoints: 21` |
| 3 | Seed | 9 phases, 25 milestones, baseline locked |
| 4 | E2E test | `33/33 passed, 0 failed` |

## Dashboard Behavior Notes

- **Current phase**: Determined by which WBS phase's date range contains today. Since project starts 2026-07-01, Phase 1 (Site Preparation, weeks 0-4) is current as of 2026-07-11.
- **Expected percent**: Linear interpolation `(elapsed_days / total_days) * 100`. Phase 1 shows ~35.7% because we're ~10 days into a 28-day phase.
- **Health score**: `null` — honest "no data yet" until Phase 4 adds daily reports.
- **Timeline/Budget status**: Defaults to "On Track"/"Normal" — Phase 5 will override with real computations.
- **has_reports**: `false` — Phase 4 will add this.
- **Budget breakdown**: Each phase's budget as absolute value and percentage of total.
- **No-baseline project**: Returns 200 with `has_baseline: false`, empty `phase_breakdown`, null `current_phase`, 0 `total_phases`.
