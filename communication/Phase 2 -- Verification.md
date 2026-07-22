# Phase 2 -- Document Upload + AI Extraction: Verification & Testing

## What Was Implemented

### Step 1 -- New Dependencies
- `pdfplumber` -- PDF file parsing
- `openpyxl` -- Excel file parsing
- `python-docx` -- Word document parsing
- `openai` -- OpenAI API client

### Step 2 -- Update Config
- `backend/.env` -- added `OPENAI_API_KEY`, `UPLOAD_DIR`, `MAX_FILE_SIZE_MB`
- `backend/app/config.py` -- added 3 new settings fields

### Step 3 -- New ORM Models (5 tables)
- `backend/app/models/document.py` -- `Document` table
- `backend/app/models/project_extraction.py` -- `ProjectExtraction` table
- `backend/app/models/wbs_phase.py` -- `WbsPhase` table
- `backend/app/models/schedule_milestone.py` -- `ScheduleMilestone` table
- `backend/app/models/baseline.py` -- `Baseline` table
- `backend/app/models/__init__.py` -- updated to export all 8 models

### Step 4 -- Alembic Migration
- `backend/alembic/versions/002_documents_extraction_baseline.py` -- creates 5 new tables
- Migration 002 applied (001 -> 002)

### Step 5 -- File Storage Utility
- `backend/app/lib/__init__.py` -- empty init
- `backend/app/lib/storage.py` -- `save_upload()`, `delete_file()`

### Step 6 -- File Parser Utility
- `backend/app/lib/file_parser.py` -- `parse_file()` for PDF/Excel/Word

### Step 7 -- AI Client & Prompt Template
- `backend/app/ai/__init__.py` -- empty init
- `backend/app/ai/client.py` -- `call_extraction_ai()` async wrapper
- `backend/app/ai/prompts.py` -- `build_extraction_prompt()`, prompt template

### Step 8 -- Document Service
- `backend/app/services/document.py` -- `upload_document()`, `list_documents()`

### Step 9 -- Document Schemas
- `backend/app/schemas/document.py` -- `DocumentResponse`

### Step 10 -- Document Router
- `backend/app/routers/documents.py` -- `POST /documents`, `GET /documents`
- `backend/app/main.py` -- registered documents router

### Step 11 -- Extraction Service
- `backend/app/services/extraction.py` -- `run_extraction()`, `get_extraction()`, `update_extraction()`, `check_owner()`

### Step 12 -- Extraction Schemas
- `backend/app/schemas/extraction.py` -- `ExtractionUpdateInput`, `ExtractionPhaseInput`, `ExtractionMilestoneInput`

### Step 13 -- Baseline Service
- `backend/app/services/baseline.py` -- `lock_baseline()`, `get_baseline()`

### Step 14 -- Projects Router Updated
- `backend/app/routers/projects.py` -- added 5 new endpoints: extract, get extraction, update extraction, lock baseline, get baseline

### Step 15 -- Seed Script Updated
- `backend/seed.py` -- creates demo users, project, 4 documents, extraction, 9 WBS phases, 25 milestones, locked baseline

### Step 16 -- End-to-End Verification
- Database reset and migrated: 8 tables
- Seed data verified: 2 users, 1 project, 4 documents, 9 phases, 25 milestones, 1 baseline
- All routers loaded OK

---

## How to Verify Each Step

### Step 1 Verification

**1. All packages import correctly:**
```bash
cd backend
python -c "import pdfplumber; import openpyxl; import docx; import openai; print('All imports OK')"
```
Expected: `All imports OK`

### Step 2 Verification

**1. Config loads new settings:**
```bash
cd backend
python -c "from app.config import get_settings; s = get_settings(); print('Upload dir:', s.UPLOAD_DIR, '| Max size:', s.MAX_FILE_SIZE_MB)"
```
Expected: `Upload dir: uploads | Max size: 20`

### Step 3 Verification

**1. All new models load:**
```bash
cd backend
python -c "from app.models import Document, ProjectExtraction, WbsPhase, ScheduleMilestone, Baseline; print('New models loaded OK')"
```
Expected: `New models loaded OK`

### Step 4 Verification

**1. All 8 tables exist:**
```bash
cd backend
python -c "import sqlite3; conn = sqlite3.connect('sitesense.db'); cursor = conn.execute('SELECT name FROM sqlite_master WHERE type=' + chr(39) + 'table' + chr(39) + ' ORDER BY name'); tables = [row[0] for row in cursor.fetchall()]; print('Tables:', tables); conn.close()"
```
Expected: `Tables: ['alembic_version', 'baselines', 'documents', 'project_extractions', 'project_members', 'projects', 'schedule_milestones', 'users', 'wbs_phases']`

### Step 5 Verification

**1. Storage utility loads:**
```bash
cd backend
python -c "from app.lib.storage import save_upload, delete_file; print('Storage utility loaded OK')"
```
Expected: `Storage utility loaded OK`

### Step 6 Verification

**1. File parser loads:**
```bash
cd backend
python -c "from app.lib.file_parser import parse_file; print('File parser loaded OK')"
```
Expected: `File parser loaded OK`

### Step 7 Verification

**1. AI module loads:**
```bash
cd backend
python -c "from app.ai.client import call_extraction_ai; from app.ai.prompts import build_extraction_prompt; print('AI module loaded OK')"
```
Expected: `AI module loaded OK`

### Step 8 Verification

**1. Document service loads:**
```bash
cd backend
python -c "from app.services.document import upload_document, list_documents; print('Document service loaded OK')"
```
Expected: `Document service loaded OK`

### Step 9 Verification

**1. Document schemas load:**
```bash
cd backend
python -c "from app.schemas.document import DocumentResponse; print('Document schemas loaded OK')"
```
Expected: `Document schemas loaded OK`

### Step 10 Verification

**1. All routers loaded:**
```bash
cd backend
python -c "from app.main import app; print('All routers loaded OK')"
```
Expected: `All routers loaded OK`

### Step 11 Verification

**1. Extraction service loads:**
```bash
cd backend
python -c "from app.services.extraction import run_extraction, get_extraction, update_extraction, check_owner; print('Extraction service loaded OK')"
```
Expected: `Extraction service loaded OK`

### Step 12 Verification

**1. Extraction schemas load:**
```bash
cd backend
python -c "from app.schemas.extraction import ExtractionUpdateInput; print('Extraction schemas loaded OK')"
```
Expected: `Extraction schemas loaded OK`

### Step 13 Verification

**1. Baseline service loads:**
```bash
cd backend
python -c "from app.services.baseline import lock_baseline, get_baseline; print('Baseline service loaded OK')"
```
Expected: `Baseline service loaded OK`

### Step 14 Verification

**1. 15 total endpoints:**
```bash
cd backend
python -c "from app.main import app; routes = [r.path for r in app.routes if hasattr(r, 'path')]; print(f'Total endpoints: {len(routes)}'); print('\n'.join(sorted(routes)))"
```
Expected: 15 routes total (auth: 3, projects: 10, documents: 2)

### Step 15 Verification

**1. Seed data verified:**
```bash
cd backend
python seed.py
```
Expected: Database seeded with 2 users, 1 project, 4 documents, 9 phases, 25 milestones, 1 baseline

### Step 16 Verification

**1. All routers load cleanly:**
```bash
cd backend
python -c "from app.main import app; print('All routers loaded OK')"
```
Expected: `All routers loaded OK`

---

## Full Test Sequence

Run these commands in order from the `backend/` directory:

```bash
cd backend

# 1. Verify all Phase 2 packages
python -c "import pdfplumber; import openpyxl; import docx; import openai; print('All imports OK')"

# 2. Verify config loads new settings
python -c "from app.config import get_settings; s = get_settings(); print('Upload dir:', s.UPLOAD_DIR, '| Max size:', s.MAX_FILE_SIZE_MB)"

# 3. Verify new models load
python -c "from app.models import Document, ProjectExtraction, WbsPhase, ScheduleMilestone, Baseline; print('New models loaded OK')"

# 4. Verify all 8 tables
python -c "import sqlite3; conn = sqlite3.connect('sitesense.db'); cursor = conn.execute('SELECT name FROM sqlite_master WHERE type=' + chr(39) + 'table' + chr(39) + ' ORDER BY name'); tables = [row[0] for row in cursor.fetchall()]; print('Tables:', tables); conn.close()"

# 5. Verify storage, parser, AI, services, schemas
python -c "from app.lib.storage import save_upload, delete_file; from app.lib.file_parser import parse_file; from app.ai.client import call_extraction_ai; from app.ai.prompts import build_extraction_prompt; from app.services.document import upload_document, list_documents; from app.services.extraction import run_extraction, get_extraction, update_extraction, check_owner; from app.services.baseline import lock_baseline, get_baseline; from app.schemas.document import DocumentResponse; from app.schemas.extraction import ExtractionUpdateInput; print('All services and schemas loaded OK')"

# 6. Verify main app loads all routers
python -c "from app.main import app; routes = [r.path for r in app.routes if hasattr(r, 'path')]; print(f'Total endpoints: {len(routes)}'); print('\n'.join(sorted(routes)))"

# 7. Reset DB and re-seed with full data
Remove-Item -Path sitesense.db -Force
python -m alembic upgrade head
python seed.py
```

## Expected Results

| # | Command | Expected Output |
|---|---------|----------------|
| 1 | `All imports OK` | No import errors |
| 2 | `Upload dir: uploads \| Max size: 20` | Config loads correctly |
| 3 | `New models loaded OK` | All 5 new ORM models import |
| 4 | `Tables: [...]` | 8 tables + alembic_version |
| 5 | `All services and schemas loaded OK` | All modules import |
| 6 | `Total endpoints: 15` | All routers registered |
| 7 | Seed completes | 2 users, 1 project, 9 phases, 25 milestones |

## Notes

- Step 1: Packages needed for document upload and AI extraction
- Step 2: Config updated with OpenAI API key and upload settings
- Steps 3-4: 5 new ORM tables created and migrated
- Steps 5-6: File storage and parsing utilities
- Step 7: OpenAI async client with extraction prompt
- Steps 8-10: Document upload/list service, schemas, router
- Steps 11-12: AI extraction service and schemas
- Step 13: Baseline lock service
- Step 14: 5 new endpoints added to projects router
- Step 15: Seed script creates full demo dataset with 9 WBS phases and 25 milestones
- Step 16: Full verification passed
- `OPENAI_API_KEY` placeholder in `.env` -- replace with your real key before testing live AI extraction
- All data is seeded as `"status": "baseline"` and project is `"status": "active"` for immediate demo
