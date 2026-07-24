# Sitesense — Features & API Reference

> AI-powered construction project management platform

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend** | Python FastAPI | REST API server |
| **Database** | SQLite (dev) / PostgreSQL (prod) | Data storage |
| **ORM** | SQLAlchemy (async) | Database queries |
| **Migrations** | Alembic | Schema versioning |
| **Auth** | JWT (python-jose) + bcrypt (passlib) | Secure authentication |
| **AI** | OpenAI GPT-4o via GitHub Models | Document extraction, risk analysis, chat, vision |
| **Image Storage** | Cloudinary (httpx signed upload) | Photo/document CDN |
| **File Parsing** | PyPDF2, python-docx, openpyxl | PDF/Word/Excel text extraction |
| **Frontend** | React + TypeScript + Vite | SPA |
| **Routing** | TanStack Router | File-based routing |
| **State** | TanStack React Query | Server state caching |
| **UI** | shadcn/ui + Tailwind CSS v4 | Dark blueprint theme |
| **Charts** | Recharts | Dashboard visualizations |
| **Icons** | Lucide React | UI icons |
| **Toasts** | Sonner | Notifications |

---

## Features

### Authentication & Users
| Feature | Description |
|---------|-------------|
| User Registration | Create account with name, email, password |
| JWT Login | Secure token-based auth, 24h expiry |
| Current User Profile | Get logged-in user info |

### Project Management
| Feature | Description |
|---------|-------------|
| Create Project | Name, description, location, dates, budget |
| Project List | View all owned/member projects |
| Project Detail | Full project metadata view |
| Project Members | Add/remove members by email, role-based access (owner/member) |

### Document Management
| Feature | Description |
|---------|-------------|
| Document Upload | Upload PDF, Word, Excel to Cloudinary |
| Document List | View all project documents |
| Document Deletion | Remove documents (owner only) |
| AI Extraction | GPT parses documents → project info, WBS phases, milestones |
| Extraction Override | Manually edit/correct AI-extracted fields |
| Baseline Lock | Freeze scope, budget, schedule as official baseline |

### Progress Reports
| Feature | Description |
|---------|-------------|
| Submit Report | Weekly report with completed work, gaps, reason, % complete |
| Report List | Browse all reports with date filtering |
| Report Detail | View individual report with all fields |
| Photo/Video Upload | Attach site photos to reports (Cloudinary) |
| Inline Thumbnails | Photos shown directly on report cards |

### AI Risk Analysis
| Feature | Description |
|---------|-------------|
| Text Risk Analysis | GPT analyzes report vs baseline → consistency + risk level |
| Vision Analysis | GPT-4o examines site photos for progress/safety/quality |
| Auto-Trigger | Risk analysis runs automatically on report submission |
| Post-Upload Analysis | Vision analysis triggers after each photo upload |
| System Messages | Risk updates posted as system messages in team chat |
| Negative Variance | Ahead of schedule → low risk (corrected logic) |

### Team Chat
| Feature | Description |
|---------|-------------|
| Send Messages | User-to-user chat per project |
| System Messages | AI posts risk updates to team chat |
| Message History | Persistent conversation log |

### AI Assistant
| Feature | Description |
|---------|-------------|
| Project Q&A | Ask AI anything about the project |
| Markdown Responses | AI answers with formatted markdown |
| Conversation History | Persistent chat per project |

### Dashboard & Analytics
| Feature | Description |
|---------|-------------|
| Overview Dashboard | Completion %, budget, timeline, recent risks, document count |
| Gantt Timeline | Visual phase timeline with progress |
| Analytics Endpoint | Aggregated stats: trends, risk summary, document activity |

### Site Photos
| Feature | Description |
|---------|-------------|
| Masonry Gallery | 4-column grid with hover zoom and gradient overlay |
| Stats Bar | Total photos, reports with photos, latest update |
| Full-Screen Lightbox | Click to expand, keyboard nav (arrows + Escape) |
| Thumbnail Strip | Navigate between photos in lightbox |

### Demo
| Feature | Description |
|---------|-------------|
| Seed Script | `python seed_demo.py` — one-command demo data reset |

---

## API Endpoints (29 total)

### Phase 1 — Auth & Projects
| # | Method | Endpoint | Description |
|---|--------|----------|-------------|
| 1 | POST | `/auth/register` | Register new user |
| 2 | POST | `/auth/login` | Login, returns JWT |
| 3 | GET | `/auth/me` | Get current user |
| 4 | POST | `/projects` | Create project |
| 5 | GET | `/projects` | List user's projects |
| 6 | GET | `/projects/{id}` | Project detail |

### Phase 2 — Members & Documents
| # | Method | Endpoint | Description |
|---|--------|----------|-------------|
| 7 | POST | `/projects/{id}/members` | Add member (owner only) |
| 8 | DELETE | `/projects/{id}/members/{mid}` | Remove member (owner only) |
| 9 | POST | `/projects/{id}/documents` | Upload document |
| 10 | GET | `/projects/{id}/documents` | List documents |
| 11 | DELETE | `/projects/{id}/documents/{did}` | Delete document (owner only) |

### Phase 3 — Extraction & Baseline
| # | Method | Endpoint | Description |
|---|--------|----------|-------------|
| 12 | POST | `/projects/{id}/extract` | Run AI extraction (owner only) |
| 13 | GET | `/projects/{id}/extraction` | Get extraction result |
| 14 | PUT | `/projects/{id}/extraction` | Edit extraction (owner only) |
| 15 | POST | `/projects/{id}/baseline` | Lock baseline (owner only) |
| 16 | GET | `/projects/{id}/baseline` | Get locked baseline |

### Phase 4 — Dashboard
| # | Method | Endpoint | Description |
|---|--------|----------|-------------|
| 17 | GET | `/projects/{id}/dashboard` | Computed dashboard |

### Phase 5 — Reports
| # | Method | Endpoint | Description |
|---|--------|----------|-------------|
| 18 | POST | `/projects/{id}/reports` | Submit progress report |
| 19 | GET | `/projects/{id}/reports` | List reports |
| 20 | GET | `/projects/{id}/reports/{rid}` | Report detail |
| 21 | POST | `/projects/{id}/reports/{rid}/media` | Attach photo/video |

### Phase 6 — Risk Analysis
| # | Method | Endpoint | Description |
|---|--------|----------|-------------|
| 22 | GET | `/projects/{id}/risks` | List all risks |
| 23 | GET | `/projects/{id}/risks/latest` | Latest risk snapshot |

### Phase 7 — Chat & AI
| # | Method | Endpoint | Description |
|---|--------|----------|-------------|
| 24 | GET | `/projects/{id}/messages` | Chat history |
| 25 | POST | `/projects/{id}/messages` | Send message |
| 26 | POST | `/projects/{id}/ai-chat` | Ask AI assistant |
| 27 | GET | `/projects/{id}/ai-chat/history` | AI conversation history |

### Phase 8 — Analytics
| # | Method | Endpoint | Description |
|---|--------|----------|-------------|
| 28 | GET | `/projects/{id}/analytics` | Aggregated project stats |

---

## Frontend Pages & Tabs

| Page/Tab | Route | Description |
|----------|-------|-------------|
| Landing | `/` | Hero, features, CTA |
| Login | `/login` | Email/password login |
| Register | `/register` | New account form |
| Projects | `/projects` | Project list + create |
| Project Detail | `/projects/$id` | Tabbed project view |
| ↳ Overview | tab | Dashboard, progress, Gantt, budget |
| ↳ Documents | tab | Upload, list, extract, edit |
| ↳ Reports | tab | Submit, list, thumbnails |
| ↳ Site Photos | tab | Masonry gallery, lightbox |
| ↳ Risks | tab | Risk cards, chart |
| ↳ Team Chat | tab | Messages, system messages |
| ↳ AI Assistant | tab | Project Q&A |
| ↳ Members | dialog | Add/remove members |

---

## Database Schema (14 tables)

| Table | Purpose |
|-------|---------|
| `users` | User accounts |
| `projects` | Project metadata |
| `project_members` | User-project relationships |
| `documents` | Uploaded files |
| `project_extractions` | AI-extracted data + baseline lock |
| `wbs_phases` | Work breakdown structure |
| `schedule_milestones` | Key dates per phase |
| `progress_reports` | Weekly submissions |
| `report_media` | Photos/videos per report |
| `risk_assessments` | AI risk analysis results |
| `messages` | Team chat + system messages |
| `ai_conversations` | AI assistant sessions |
| `ai_messages` | AI assistant messages |

---

## Quick Commands

```bash
# Start backend
cd Backend && python -m uvicorn app.main:app --port 8000 --reload

# Start frontend
cd Frontend/plan-whisperer-65-main && npm run dev

# OpenAPI docs
http://localhost:8000/docs

# Reset demo data
cd Backend && python seed_demo.py
```
