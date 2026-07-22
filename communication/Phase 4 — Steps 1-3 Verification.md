# Phase 4 — Progress Reports: Verification & Testing (Steps 1-3)

## What Was Implemented

### Step 1 — New ORM Models (2 tables)
- `backend/app/models/progress_report.py` — `ProgressReport` table (id, project_id, wbs_phase_id, submitted_by, period_label, completed_text, not_completed_text, reason_text, reported_percent_complete, submitted_at)
- `backend/app/models/report_media.py` — `ReportMedia` table (id, report_id, file_url, file_name, file_size, media_type, uploaded_at)
- `backend/app/models/__init__.py` — updated to export all 10 models

### Step 2 — Alembic Migration
- `backend/alembic/versions/003_progress_reports.py` — creates `progress_reports` and `report_media` tables
- Migration 003 applied (002 -> 003)

### Step 3 — Report Schemas
- `backend/app/schemas/report.py` — `ReportCreate` (with validators), `ReportListItem`, `ReportDetail`, `ReportMediaResponse`

---

## How to Verify Each Step

### Step 1 Verification

**1. New models load:**
```bash
cd backend
python -c "from app.models import ProgressReport, ReportMedia; print('New models loaded OK')"
```
Expected: `New models loaded OK`

**2. All 10 models still load:**
```bash
cd backend
python -c "from app.models import User, Project, ProjectMember, Document, ProjectExtraction, WbsPhase, ScheduleMilestone, Baseline, ProgressReport, ReportMedia; print('All 10 models loaded OK')"
```
Expected: `All 10 models loaded OK`

### Step 2 Verification

**1. Migration ran successfully:**
```bash
cd backend
python -m alembic upgrade head
```
Expected: `Running upgrade 002 -> 003, add progress_reports, report_media`

**2. Tables exist in SQLite:**
```bash
cd backend
python -c "import sqlite3; conn = sqlite3.connect('sitesense.db'); cursor = conn.execute('SELECT name FROM sqlite_master WHERE type=' + chr(39) + 'table' + chr(39) + ' ORDER BY name'); print([row[0] for row in cursor.fetchall()]); conn.close()"
```
Expected: `progress_reports` and `report_media` in the list (10 tables + alembic_version)

**3. Alembic version is 003:**
```bash
cd backend
python -c "import sqlite3; conn = sqlite3.connect('sitesense.db'); print(conn.execute('SELECT version_num FROM alembic_version').fetchone()[0]); conn.close()"
```
Expected: `003`

### Step 3 Verification

**1. Schemas load:**
```bash
cd backend
python -c "from app.schemas.report import ReportCreate, ReportListItem, ReportDetail, ReportMediaResponse; print('Report schemas loaded OK')"
```
Expected: `Report schemas loaded OK`

**2. ReportCreate validation works:**
```bash
cd backend
python -c "
from app.schemas.report import ReportCreate
from pydantic import ValidationError

# Valid
r = ReportCreate(wbs_phase_id='x', period_label='July 2026', reported_percent_complete=50.0)
print(f'Valid: percent={r.reported_percent_complete}')

# Invalid percent
try:
    ReportCreate(wbs_phase_id='x', period_label='July 2026', reported_percent_complete=150)
    print('FAIL: should have rejected 150%')
except ValidationError as e:
    print(f'Correctly rejected 150%: {str(e)[:60]}')

# Empty period
try:
    ReportCreate(wbs_phase_id='x', period_label='  ', reported_percent_complete=50)
    print('FAIL: should have rejected empty period')
except ValidationError as e:
    print(f'Correctly rejected empty period: {str(e)[:60]}')
"
```
Expected:
```
Valid: percent=50.0
Correctly rejected 150%: ...
Correctly rejected empty period: ...
```

---

## Full Test Sequence

```bash
cd backend

# 1. Verify new models
python -c "from app.models import ProgressReport, ReportMedia; print('Step 1 OK')"

# 2. Run migration
python -m alembic upgrade head

# 3. Verify tables
python -c "import sqlite3; conn = sqlite3.connect('sitesense.db'); cursor = conn.execute('SELECT name FROM sqlite_master WHERE type=' + chr(39) + 'table' + chr(39) + ' ORDER BY name'); print([row[0] for row in cursor.fetchall()]); conn.close()"

# 4. Verify schemas + validation
python -c "from app.schemas.report import ReportCreate, ReportListItem, ReportDetail, ReportMediaResponse; from pydantic import ValidationError; ReportCreate(wbs_phase_id='x', period_label='July', reported_percent_complete=50); print('Step 3 OK')"
```

## Expected Results

| # | Command | Expected Output |
|---|---------|----------------|
| 1 | Models load | `Step 1 OK` |
| 2 | Migration | `Running upgrade 002 -> 003` |
| 3 | Tables | `progress_reports`, `report_media` in list |
| 4 | Schemas | `Step 3 OK` |

## Schema Validation Rules

- `reported_percent_complete`: Must be 0-100 (rejects 150, -5)
- `period_label`: Cannot be empty or whitespace-only (trims whitespace)
- `wbs_phase_id`: Required string
- `completed_text`, `not_completed_text`, `reason_text`: Optional strings, default ""
