# SiteSense — 20-Hour Hackathon Playbook

> **Event:** Cursor AI Hackathon  
> **Duration:** 20 hours  
> **Team:** 5 people  
> **Goal:** Build a full-stack AI-powered construction project management app from scratch

---

## Team Roles & Responsibilities

| Role | Person | Responsibilities |
|------|--------|-----------------|
| **Backend 1** | _____ | Auth, projects, members, database, migrations |
| **Backend 2** | _____ | Documents, AI extraction, baseline, risk analysis |
| **Frontend** | _____ | React app, all pages, all tabs, all components |
| **AI Expert** | _____ | All AI prompts, GPT integration, vision analysis, risk logic |
| **UI/UX** | _____ | Design system, theme, colors, layout, polish, landing page |

---

## Tech Stack (Lock This In)

| Layer | Technology |
|-------|-----------|
| Backend | Python FastAPI + SQLAlchemy + SQLite + Alembic |
| Frontend | React + TypeScript + Vite + TanStack Router + TanStack Query |
| UI | shadcn/ui + Tailwind CSS v4 + Lucide icons |
| AI | OpenAI GPT-4o via GitHub Models API |
| Storage | Cloudinary (images) + local disk (documents) |
| Auth | JWT (HS256) + bcrypt |

---

## 20-Hour Timeline

### Hour 0-2: Setup & Foundation
**Everyone works together**
- Initialize git repo
- Set up backend scaffold (FastAPI + SQLAlchemy + Alembic)
- Set up frontend scaffold (Vite + React + Tailwind + shadcn/ui)
- Create `.env` with all API keys
- Verify both servers run

### Hour 2-6: Backend Core (Backend 1 leads, Backend 2 assists)
**Backend 1:**
- User model + auth (register/login/JWT)
- Project CRUD
- Member management
- Database migrations

**Backend 2:**
- Document upload + file storage
- AI extraction service (prompt engineering with AI Expert)
- Baseline lock/unlock
- WBS phases + milestones

### Hour 6-10: Backend Features (Backend 2 leads, Backend 1 assists)
**Backend 2:**
- Progress report submission
- Report media upload (Cloudinary integration)
- Risk analysis service
- Dashboard computation

**Backend 1:**
- Chat system (messages + system messages)
- AI assistant endpoint
- Analytics endpoint
- API docs verification

### Hour 10-14: Frontend Core (Frontend + UI/UX)
**Frontend:**
- Auth pages (login/register)
- Project list + create
- Project detail layout with tabs
- Documents tab + upload

**UI/UX:**
- Design system (colors, spacing, typography)
- Landing page
- Dark blueprint theme
- Component polish

### Hour 14-17: Frontend Features (Frontend + AI Expert)
**Frontend:**
- Dashboard/Overview tab (charts, Gantt)
- Reports tab (submit + list)
- Site Photos tab (gallery)
- Risks tab

**AI Expert:**
- Test all AI endpoints
- Tune prompts for demo data
- Risk analysis tuning

### Hour 17-19: Polish & Integration (Everyone)
- Team chat tab
- AI assistant tab
- Members dialog
- Error handling
- Loading states
- Seed demo data

### Hour 19-20: Demo Prep
- Test full flow end-to-end
- Prepare demo script
- Fix any remaining bugs
- Deploy/present

---

## All MD Files (Reference Documents)

### Backend Phase Guides
| File | Phase | Content |
|------|-------|---------|
| `communication/Phase 1 — Backend Implementation Guide.md` | 1 | Auth, projects, members, DB setup |
| `communication/Phase 2 — Backend Implementation Guide.md` | 2 | Documents, AI extraction, baseline |
| `communication/Phase 3 — Backend Implementation Guide.md` | 3 | Reports, media upload |
| `communication/Phase 4 — Backend Implementation Guide.md` | 4 | Risk analysis |
| `communication/Phase 5 — Backend Implementation Guide.md` | 5 | Dashboard, analytics |
| `communication/Phase 6 — Backend Implementation Guide.md` | 6 | Chat, AI assistant |
| `communication/Phase 7 — Backend Implementation Guide.md` | 7 | Polish, seed data |

### Frontend Phase Guides
| File | Phase | Content |
|------|-------|---------|
| `communication/frontend-plan/00-FRONTEND-PHASES-OVERVIEW.md` | Overview | Full API surface, tech stack |
| `communication/frontend-plan/01-PHASE-1-FOUNDATION.md` | 1 | Vite + React + Tailwind + shadcn |
| `communication/frontend-plan/02-PHASE-2-AUTH.md` | 2 | Login, register, JWT auth |
| `communication/frontend-plan/03-PHASE-3-PROJECTS.md` | 3 | Project list, create, detail |
| `communication/frontend-plan/04-PHASE-4-DOCUMENTS.md` | 4 | Document upload, extraction |
| `communication/frontend-plan/05-PHASE-5-DASHBOARD.md` | 5 | Overview, charts, Gantt |
| `communication/frontend-plan/06-PHASE-6-REPORTS.md` | 6 | Reports, media upload |
| `communication/frontend-plan/07-PHASE-7-RISKS.md` | 7 | Risk dashboard |
| `communication/frontend-plan/08-PHASE-8-CHAT.md` | 8 | Team chat |
| `communication/frontend-plan/09-PHASE-9-ASSISTANT.md` | 9 | AI assistant |
| `communication/frontend-plan/10-PHASE-10-POLISH.md` | 10 | Polish, error handling |

### Test & Verification
| File | Content |
|------|---------|
| `communication/FULL-TEST-GUIDE.md` | Complete E2E test guide |
| `communication/frontend-plan/PHASES-1-4-TEST-GUIDE.md` | Frontend test guide |

### Project Docs
| File | Content |
|------|---------|
| `FEATURES.md` | All features documented |

---

## All Prompts (Copy-Paste Ready)

### 1. Document Extraction Prompt
```python
EXTRACTION_SYSTEM_PROMPT = (
    "You are a construction project data extraction assistant. "
    "Given the following construction project documents, extract structured data. "
    "Return ONLY valid JSON — no markdown fences, no prose, no explanation."
)

EXTRACTION_USER_PROMPT = """=== CONTRACT DOCUMENT ===
{contract_text}

=== SCHEDULE DOCUMENT ===
{schedule_text}

=== BOQ DOCUMENT ===
{boq_text}

=== BUDGET DOCUMENT ===
{budget_text}

Extract the following JSON structure:

{{
  "project_info": {{
    "contractor_name": "string",
    "start_date": "YYYY-MM-DD",
    "end_date": "YYYY-MM-DD",
    "total_budget": number,
    "notes": "string — any important contract terms"
  }},
  "wbs_phases": [
    {{
      "name": "string",
      "order": number,
      "duration_weeks": number,
      "budget": number,
      "start_offset_weeks": number
    }}
  ],
  "schedule_milestones": [
    {{
      "phase_name": "string — must match a wbs_phases name exactly",
      "title": "string — descriptive milestone title",
      "period_type": "month or week",
      "period_label": "string — e.g. January 2027 or Week 5",
      "expected_percent_complete": number
    }}
  ]
}}

Rules:
- wbs_phases must be in chronological order
- start_offset_weeks is weeks from project start_date
- Each milestone MUST have a descriptive "title" field
- If a document type is not provided, leave that section as best effort
- Budget values should be numeric (no currency symbols)
- Dates in YYYY-MM-DD format
"""
```

### 2. Risk Analysis Prompt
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
- Variance from expected: {variance}% (negative = ahead of schedule, positive = behind)
- Completed work: {completed_text}
- Not completed work: {not_completed_text}
- Reason for gaps: {reason_text}

Perform TWO tasks:

1. CONSISTENCY CHECK: Does the reported percentage match the described work?
   - Flag as "consistent" or "inconsistent" with a brief note

2. RISK CLASSIFICATION:
   - Negative variance (ahead) → likely "low"
   - 0-10% behind → likely "low"
   - 10-25% behind → likely "medium"
   - >25% behind → likely "high"

Return this JSON:
{{
  "consistency_flag": "consistent" or "inconsistent",
  "consistency_note": "one line explaining",
  "risk_level": "low", "medium", or "high",
  "risk_reason": "1-2 sentences",
  "recommended_action": "1-2 sentences with concrete next step"
}}
"""
```

### 3. AI Vision Analysis Prompt
```python
VISION_SYSTEM_PROMPT = (
    "You are a construction site photo analyst. "
    "Analyze the provided images for construction progress, safety concerns, and quality issues. "
    "Be specific and factual. Respond in 2-4 concise bullet points."
)

VISION_USER_PROMPT = """Analyze these construction site photos.

Phase: {phase_name}
Reported progress: {reported_percent}%
Completed work: {completed_text}

{image_section}

Provide:
1. Visual progress assessment (does the site look consistent with {reported_percent}% completion?)
2. Any visible safety concerns (missing PPE, unprotected edges)
3. Quality observations (material storage, workmanship)
4. Comparison with previous photos if available"""
```

### 4. AI Chat System Prompt
```python
CHAT_SYSTEM_PROMPT = """You are a construction project AI assistant for the project "{project_name}".

PROJECT DATA:
- Phases: {phases_summary}
- Current progress: {progress_summary}
- Recent risks: {risks_summary}

Answer questions about the project clearly and helpfully.
Use markdown formatting: **bold** for emphasis, bullet points for lists, > for blockquotes.
Be concise and actionable. If you don't have enough data, say so."""
```

---

## Cursor AI Prompts (For Building During Hackathon)

### Backend Setup Prompt
```
Create a FastAPI backend with:
1. SQLAlchemy async with SQLite
2. Alembic migrations
3. JWT auth (python-jose, passlib bcrypt)
4. Pydantic settings from .env
5. Router structure: auth, projects, documents, reports, risk, chat, dashboard, analytics

Directory structure:
backend/app/{main.py, config.py, database.py, models/, schemas/, routers/, services/, ai/, lib/, middleware/}

Use these exact dependencies: fastapi, uvicorn, sqlalchemy[asyncio], alembic, pydantic[email], pydantic-settings, python-jose, passlib[bcrypt], python-multipart, python-dotenv, httpx
```

### Frontend Setup Prompt
```
Create a React + TypeScript frontend with:
1. Vite 8 with React
2. TanStack Router (file-based routing)
3. TanStack React Query for server state
4. Tailwind CSS v4 via @tailwindcss/vite
5. shadcn/ui components (dark theme)
6. Lucide React icons
7. Sonner for toasts

Pages: landing (/), login (/login), register (/register), projects (/projects), project detail (/projects/$id with tabs)

Theme: dark blueprint (#0a1628 base), amber/construction accents, glass-card aesthetics
```

### Document Extraction Prompt (Paste in Cursor)
```
Add a document extraction service to the FastAPI backend:
1. Accept PDF, DOCX, XLSX, TXT uploads
2. Parse text content (use PyPDF2 for PDF, python-docx for DOCX, openpyxl for XLSX)
3. Send parsed text to GPT-4o via OpenAI API
4. Extract: project_info, wbs_phases, schedule_milestones
5. Return structured JSON
6. Store extraction result in project_extractions table
7. Support baseline locking (once locked, cannot be modified)
```

### Risk Analysis Prompt (Paste in Cursor)
```
Add risk analysis to the FastAPI backend:
1. When a report is submitted, automatically run risk analysis
2. Compute expected_percent from baseline schedule
3. Calculate variance = expected - reported
4. Send report + variance to GPT-4o for consistency check and risk classification
5. Negative variance (ahead) = low risk
6. Positive variance > 25% = high risk
7. Store assessment in risk_assessments table
8. Post system message to team chat with risk update
9. After images are uploaded, run vision analysis on photos
```

### Photo Gallery Prompt (Paste in Cursor)
```
Add a Site Photos tab to the project detail page:
1. Fetch all reports with media
2. Display photos in a masonry grid (4 columns on desktop)
3. Each photo shows phase name and date on hover
4. Click to open full-screen lightbox
5. Lightbox has prev/next navigation and thumbnail strip
6. Stats bar at top: total photos, reports with photos, latest update
7. Keyboard support: arrow keys to navigate, Escape to close
```

---

## Database Schema (Quick Reference)

```sql
-- Core tables
users (id, email, password_hash, name, created_at)
projects (id, name, location, budget, duration_months, description, created_by, created_at)
project_members (project_id, user_id, role)

-- Documents
documents (id, project_id, doc_type, file_url, file_name, file_size, uploaded_at)

-- Extraction
project_extractions (id, project_id, extracted_project_info JSON, wbs_phases JSON, milestones JSON, baseline_locked)

-- WBS
wbs_phases (id, project_id, name, order_index, planned_start_offset_weeks, planned_duration_weeks, planned_budget)
milestones (id, project_id, title, date, linked_phase_id)

-- Reports
progress_reports (id, project_id, wbs_phase_id, submitted_by, period_label, completed_text, not_completed_text, reason_text, reported_percent_complete, submitted_at)
report_media (id, report_id, file_url, file_name, file_size, media_type, cloudinary_public_id, order_index, uploaded_at)

-- Risk
risk_assessments (id, report_id, project_id, wbs_phase_id, expected_percent, reported_percent, variance, consistency_flag, risk_level, risk_reason, recommended_action, cascading_impact JSON)

-- Chat
messages (id, project_id, sender_id, sender_type, content, created_at)

-- AI
ai_conversations (id, project_id, user_id, created_at)
ai_messages (id, conversation_id, role, content, created_at)
```

---

## API Endpoints (29 Total)

```
POST   /auth/register
POST   /auth/login
GET    /auth/me

GET    /projects
POST   /projects
GET    /projects/{id}
POST   /projects/{id}/members
DELETE /projects/{id}/members/{mid}

POST   /projects/{id}/documents
GET    /projects/{id}/documents
DELETE /projects/{id}/documents/{did}

POST   /projects/{id}/extract
GET    /projects/{id}/extraction
PUT    /projects/{id}/extraction
POST   /projects/{id}/baseline
GET    /projects/{id}/baseline

GET    /projects/{id}/dashboard
GET    /projects/{id}/analytics

POST   /projects/{id}/reports
GET    /projects/{id}/reports
GET    /projects/{id}/reports/{rid}
POST   /projects/{id}/reports/{rid}/media

GET    /projects/{id}/risks
GET    /projects/{id}/risks/latest

GET    /projects/{id}/messages
POST   /projects/{id}/messages

POST   /projects/{id}/ai-chat
GET    /projects/{id}/ai-chat/history
```

---

## Key Decisions (Don't Debates These)

| Decision | Choice | Why |
|----------|--------|-----|
| Database | SQLite dev, PostgreSQL prod | Fast to start, one .env change for prod |
| Auth | JWT with bcrypt | Simple, no session state |
| API prefix | NO `/api` prefix | Routes at root: `/auth/login`, `/projects/{id}` |
| AI model | GPT-4o via GitHub Models | Already set up, works |
| Image storage | Cloudinary | CDN, transformations, no server storage |
| Frontend state | React Query for server state | Caching, polling, invalidation |
| Forms | Controlled components | Simple, no extra deps |
| Charts | Recharts | Already in shadcn/ui |
| CSS | Tailwind v4 via Vite plugin | No config files needed |

---

## Demo Script (10 Minutes)

1. **Landing page** (1 min) — "This is Sitesense, an AI-powered construction PM tool"
2. **Login** (30 sec) — "Login with demo account"
3. **Project list** (1 min) — "See all projects with budget summary"
4. **Create project** (1 min) — "Create a new project in seconds"
5. **Upload documents** (2 min) — "Upload contract, schedule — AI extracts everything"
6. **Extraction review** (1 min) — "Review and edit extracted data, lock baseline"
7. **Submit report** (1 min) — "Contributor submits weekly report with photos"
8. **Risk analysis** (1 min) — "AI automatically analyzes risk, compares to baseline"
9. **Site photos** (1 min) — "See all site photos in one place, track visual progress"
10. **AI assistant** (30 sec) — "Ask AI anything about the project"

---

## Quick Commands

```bash
# Backend
cd Backend
python -m uvicorn app.main:app --port 8000 --reload

# Frontend
cd Frontend/plan-whisperer-65-main
npm run dev

# Database reset
cd Backend
python seed_demo.py

# OpenAPI docs
http://localhost:8000/docs
```

---

## Git Setup (Do This First)

```bash
cd C:\Users\Eyobw\OneDrive\Desktop\construction
git init
git add .
git commit -m "Initial commit: SiteSense hackathon project"
git remote add origin <your-github-repo-url>
git push -u origin main
```
