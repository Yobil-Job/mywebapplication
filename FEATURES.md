# Sitesense — AI-Powered Construction Project Management

A full-stack web application that combines traditional project management with AI-powered risk analysis, document extraction, and visual site monitoring.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Vite |
| UI | shadcn/ui + Tailwind CSS + Lucide icons |
| State | React Query (TanStack Query) |
| Routing | TanStack Router (file-based) |
| Backend | Python FastAPI (async) |
| Database | SQLite (dev) / PostgreSQL (prod) |
| AI | OpenAI GPT-4o via GitHub Models |
| Storage | Cloudinary (images) + local disk (documents) |
| Auth | JWT (HS256, 24h expiry) + bcrypt |

---

## Core Features

### 1. Authentication & User Management
- **Register / Login** with email and password
- JWT-based session management (24-hour expiry)
- Password hashing with bcrypt
- Protected routes — redirect to login if unauthenticated

### 2. Project Management
- **Create projects** with name, location, budget, duration, description
- **Project list** with unified cards showing budget, status, team size
- **Per-project quick actions** — Documents, Dashboard, Chat shortcuts
- **Stats overview** — total budget across projects, active count
- **Empty state** with construction-themed illustration

### 3. Team Management
- **Add members** by email with role assignment (owner/manager/contributor/viewer)
- **Remove members** (owner only, cannot remove self)
- **Role-based access** — owner has full control, contributors can submit reports
- **Member list** with avatars and role badges

### 4. Document Management
- **Upload documents** — contract, schedule, budget, drawings, specs, other
- **PDF/text extraction** — AI parses uploaded documents for structured data
- **Document list** with file type icons and upload dates
- **Delete documents** (owner only)

### 5. AI Document Extraction
- **Multi-document analysis** — uploads contract, schedule, budget docs
- **Structured extraction** — AI extracts:
  - Project info (name, contractor, location, dates, budget)
  - WBS phases with duration, budget, dependencies
  - Milestones with titles, dates, and linked phases
- **Extraction review** — editable table for phases and milestones
- **Baseline locking** — lock extraction as immutable baseline
- **Budget sync** — project budget auto-populated from extraction

### 6. Progress Reports
- **Submit reports** against WBS phases with:
  - Completed work description
  - Not completed work
  - Reason for delays
  - Percent complete slider (0-100%)
- **Photo/video attachments** — upload site media with reports
- **Auto-triggered risk analysis** on submission
- **Report list** with thumbnails, phase, period, completion %

### 7. Site Photo Gallery (Dedicated Tab)
- **Chronological gallery** — photos grouped by report, newest first
- **Large thumbnails** in responsive grid (2-4 columns)
- **Report headers** — phase, period, submitter, date, photo count
- **Full-screen lightbox** — click any photo for large view
  - Previous/Next navigation
  - Thumbnail strip for quick jumping
  - Report label at top
- **Inline thumbnails** on report cards (up to 5, with "+N" overflow)
- **Image ordering** — `order_index` tracks upload sequence

### 8. Cloudinary Image Storage
- **Cloud-hosted images** — uploaded to Cloudinary CDN
- **Signed uploads** — secure API key + signature authentication
- **Graceful fallback** — falls back to local disk if Cloudinary fails
- **Public ID tracking** — enables future cleanup/deletion

### 9. AI Risk Analysis
- **Automatic trigger** — runs when report is submitted
- **Text analysis** — AI evaluates:
  - Consistency check (does % match described work?)
  - Risk classification (low/medium/high)
  - Risk reason and recommended action
  - Cascading impact on downstream phases
- **Smart variance logic**:
  - Negative variance (ahead of schedule) → LOW risk
  - 0-10% behind → LOW risk
  - 10-25% behind → MEDIUM risk
  - >25% behind → HIGH risk
- **Deterministic bounding** — AI risk level capped by variance math
- **System message** — risk updates posted to team chat

### 10. AI Visual Analysis
- **GPT-4o vision** — analyzes site photos for:
  - Progress verification (does site match reported %?)
  - Safety concerns (missing PPE, unprotected edges)
  - Quality observations (material storage, workmanship)
  - Comparison with previous report photos
- **Post-upload trigger** — runs after each image is uploaded
- **Risk assessment update** — visual findings appended to risk reason
- **Chat notification** — visual analysis posted as system message

### 11. AI Project Assistant
- **Conversational AI** — ask questions about your project
- **Context-aware** — receives project data, extraction, baseline, reports, risks
- **Markdown responses** — formatted with bold, bullets, headings, tables, code blocks
- **Persistent conversation** — history stored in database
- **Separate from chat** — dedicated AI assistant channel

### 12. Team Chat
- **Real-time messaging** — project-level team communication
- **System messages** — risk updates and visual analysis appear as system sender
- **Message history** — stored in database, paginated loading
- **Auto-refresh** — polls every 10 seconds for new messages

### 13. Dashboard & Analytics
- **Project overview** — summary, phase progress, budget breakdown
- **Timeline visualization** — Gantt-style strip with phase bars
- **Budget tracking** — planned vs actual spending
- **Risk summary** — distribution chart (low/medium/high)
- **Analytics endpoint** — aggregated stats:
  - Days elapsed/remaining/total
  - Timeline percentage
  - Total budget, report count, team size
  - Risk distribution, phase progress, recent reports

### 14. Risk Dashboard
- **Risk cards** — one per WBS phase showing latest assessment
- **Summary statistics** — total risks, high/medium/low counts
- **Variance chart** — bar chart showing expected vs reported by phase
- **Risk history** — list of all assessments with timestamps
- **Consistency flags** — highlighted inconsistent reports

---

## AI Models & Prompts

| Function | Model | Purpose |
|----------|-------|---------|
| Document Extraction | GPT-4o | Parse contracts/schedules into structured JSON |
| Risk Analysis | GPT-4o | Evaluate consistency and classify risk |
| Visual Analysis | GPT-4o (vision) | Analyze site photos for progress/safety/quality |
| Project Assistant | GPT-4o | Answer project questions in markdown |

All AI calls use GitHub Models API (`https://models.inference.ai.azure.com`) with the same API key.

---

## Database Schema

- **users** — id, email, password_hash, name, created_at
- **projects** — id, name, location, budget, duration_months, description, created_by, created_at
- **project_members** — project_id, user_id, role (owner/manager/contributor/viewer)
- **documents** — id, project_id, doc_type, file_url, file_name, file_size, uploaded_at
- **project_extractions** — id, project_id, extracted_project_info (JSON), wbs_phases (JSON), milestones (JSON), baseline_locked, created_at
- **wbs_phases** — id, project_id, name, order_index, planned_start_offset_weeks, planned_duration_weeks, planned_budget
- **milestones** — id, project_id, title, date, linked_phase_id
- **progress_reports** — id, project_id, wbs_phase_id, submitted_by, period_label, completed_text, not_completed_text, reason_text, reported_percent_complete, submitted_at
- **report_media** — id, report_id, file_url, file_name, file_size, media_type, cloudinary_public_id, order_index, uploaded_at
- **risk_assessments** — id, report_id, project_id, wbs_phase_id, expected_percent, reported_percent, variance, consistency_flag, consistency_note, risk_level, risk_reason, recommended_action, cascading_impact (JSON), created_at
- **messages** — id, project_id, sender_id, sender_type (human/system), content, created_at
- **ai_conversations** — id, project_id, user_id, created_at
- **ai_messages** — id, conversation_id, role, content, created_at

---

## API Endpoints (29 total)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /auth/register | Register new user |
| POST | /auth/login | Login and get JWT |
| GET | /auth/me | Get current user |
| GET | /projects | List user's projects |
| POST | /projects | Create project |
| GET | /projects/{id} | Get project detail |
| POST | /projects/{id}/members | Add member |
| DELETE | /projects/{id}/members/{mid} | Remove member |
| POST | /projects/{id}/documents | Upload document |
| GET | /projects/{id}/documents | List documents |
| DELETE | /projects/{id}/documents/{did} | Delete document |
| POST | /projects/{id}/extract | Run AI extraction |
| GET | /projects/{id}/extraction | Get extraction result |
| PUT | /projects/{id}/extraction | Update extraction |
| POST | /projects/{id}/baseline | Lock baseline |
| GET | /projects/{id}/baseline | Get baseline |
| GET | /projects/{id}/dashboard | Get dashboard data |
| GET | /projects/{id}/analytics | Get analytics |
| POST | /projects/{id}/reports | Submit report |
| GET | /projects/{id}/reports | List reports |
| GET | /projects/{id}/reports/{rid} | Get report detail |
| POST | /projects/{id}/reports/{rid}/media | Upload media |
| GET | /projects/{id}/risks | List all risks |
| GET | /projects/{id}/risks/latest | Latest risk per phase |
| GET | /projects/{id}/messages | List chat messages |
| POST | /projects/{id}/messages | Send message |
| POST | /projects/{id}/ai-chat | Ask AI assistant |
| GET | /projects/{id}/ai-chat/history | AI conversation history |
| DELETE | /projects/{id}/documents/{did} | Delete document |

---

## Frontend Routes

| Path | Component | Description |
|------|-----------|-------------|
| / | Landing page | Public marketing page with features |
| /login | LoginPage | Email/password login |
| /register | RegisterPage | Create account |
| /projects | ProjectsList | All projects with cards |
| /projects/$id | ProjectDetail | Tabbed project workspace |

### Project Tabs
| Tab | Component | Description |
|-----|-----------|-------------|
| Overview | OverviewTab | Dashboard, timeline, budget |
| Documents | DocumentsTab | Upload/manage documents |
| Reports | ReportsTab | Submit/view progress reports |
| Site Photos | PhotosTab | Chronological photo gallery |
| Risks | RisksTab | Risk analysis dashboard |
| Team Chat | ChatTab | Team communication |
| AI Assistant | AssistantTab | AI project Q&A |

---

## Demo Accounts

| Email | Password | Role |
|-------|----------|------|
| owner@demo.com | pass123 | Project owner |
| site@demo.com | pass123 | Site contributor |

**Demo reset:** `python seed_demo.py` (destructive one-command reset)

---

## Project Structure

```
construction/
├── Backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, 8 routers
│   │   ├── database.py          # SQLAlchemy async engine
│   │   ├── config.py            # Pydantic settings
│   │   ├── middleware/auth.py    # JWT auth
│   │   ├── models/              # 14 SQLAlchemy models
│   │   ├── schemas/             # Pydantic request/response
│   │   ├── routers/             # 8 API routers
│   │   ├── services/            # Business logic
│   │   ├── ai/                  # AI client + prompts
│   │   └── lib/                 # Storage + Cloudinary
│   ├── alembic/                 # Database migrations
│   └── requirements.txt
├── Frontend/
│   └── plan-whisperer-65-main/
│       └── src/
│           ├── main.tsx         # Entry point
│           ├── routes/          # TanStack Router pages
│           ├── features/        # Feature components
│           ├── components/      # Shared UI components
│           └── lib/             # API client, queries, types
└── README.md
```
