# Backend Technical Q&A — Hackathon Prep

> Every question a judge or teammate could ask about the backend, with answers.

---

## Architecture

### Q: Why FastAPI over Django/Flask?
FastAPI has native async support, automatic OpenAPI docs, and Pydantic validation built-in. Since we use async SQLAlchemy + asyncpg, FastAPI is the natural choice. Django doesn't have native async ORM support yet.

### Q: Why SQLAlchemy over raw SQL or an ODM?
SQLAlchemy gives us type safety, relationship management, and migration support via Alembic. We use the async variant (`AsyncSession`) so we don't block the event loop during DB operations.

### Q: Why SQLite for dev and PostgreSQL for prod?
SQLite requires zero setup — no server, no config, just a file. The async driver `aiosqlite` makes it work with SQLAlchemy's async interface. For production, one `.env` change switches to PostgreSQL with `asyncpg`. The SQL is compatible.

### Q: What's the layered architecture?
```
Router → Service → Model
```
- **Router**: HTTP request/response handling, status codes
- **Service**: Business logic, DB queries, AI calls
- **Model**: SQLAlchemy ORM definitions

FastAPI's `Depends()` injects the DB session and current user into every route.

### Q: Why no ORM `relationship()` declarations?
All joins are explicit via SQLAlchemy `select` + `.join()`. This avoids N+1 query problems and lazy-loading issues in async context. More verbose but more predictable.

---

## Authentication & Security

### Q: How does authentication work?
1. User registers → password hashed with bcrypt
2. User logs in → password verified → JWT created with `sub=user_id`, 24h expiry
3. Every protected route gets `Authorization: Bearer <token>` header
4. `get_current_user()` middleware decodes JWT → looks up user → raises 401 if invalid

### Q: What's the role system?
Two roles:
- **`owner`**: Can upload/delete docs, trigger extraction, edit extraction, lock baseline, add/remove members
- **`contributor`**: Can view projects, submit reports, chat, view risks

Ownership is checked inline in each service function via `SELECT role FROM project_members WHERE project_id=X AND user_id=Y`.

### Q: How do you prevent unauthorized access?
Every endpoint checks:
1. JWT validity (middleware)
2. Project membership (service layer)
3. Role permissions (owner-only endpoints)

### Q: What's the JWT secret?
Stored in `.env` as `JWT_SECRET_KEY`. Uses HS256 (symmetric signing). 24-hour expiry. No refresh tokens — simple for a hackathon.

---

## Database

### Q: How many tables and what are they?
14 tables:
```
users, projects, project_members,
documents, project_extractions, wbs_phases, schedule_milestones,
progress_reports, report_media, risk_assessments,
messages, ai_conversations, ai_messages, baselines
```

### Q: What's the relationship chain?
```
users → projects (owner)
projects → project_members (many-to-many via junction)
projects → documents (4 slots: contract/schedule/boq/budget)
projects → project_extractions (one-to-one)
project_extractions → wbs_phases → schedule_milestones
projects → progress_reports → report_media
progress_reports → risk_assessments
projects → messages
projects → ai_conversations → ai_messages
projects → baselines (one-to-one)
```

### Q: Why UUIDs instead of auto-increment IDs?
UUIDs prevent ID enumeration attacks and are safe for distributed systems. Every PK is `String(36)` with `default=uuid4`.

### Q: What's the cascade delete behavior?
Deleting a project cascades to all child tables (members, docs, phases, reports, risks, messages). This is configured via `ForeignKey(..., ondelete="CASCADE")`.

### Q: Why `flush()` instead of `commit()` in services?
`flush()` writes to the DB within the current transaction but doesn't commit. The `get_db()` dependency handles commit/rollback after the route handler completes. This lets services query data they just wrote within the same transaction.

### Q: What does `expire_on_commit=False` do?
After a commit, SQLAlchemy normally expires all loaded attributes so they re-query on next access. With async, this causes lazy-load failures. `expire_on_commit=False` keeps attributes in memory after commit.

---

## AI Integration

### Q: Which AI model and why?
GPT-4o via GitHub Models API (`https://models.inference.ai.azure.com`). Chosen for multimodal support (vision analysis), structured JSON output, and reliability.

### Q: What are the three AI functions?
| Function | Purpose | Temperature | Format |
|----------|---------|-------------|--------|
| `call_extraction_ai()` | Parse documents → structured JSON | 0.1 | `json_object` |
| `call_chat_ai()` | Answer project questions | 0.3 | text (markdown) |
| `call_vision_ai()` | Analyze site photos | 0.2 | text |

### Q: How does document extraction work?
1. User uploads 4 documents (contract, schedule, BOQ, budget)
2. Files parsed to text (PDF via pdfplumber, DOCX via python-docx, Excel via openpyxl)
3. Text truncated to 30K chars per doc
4. Combined into a prompt with JSON schema instructions
5. GPT-4o returns structured JSON with project_info, wbs_phases, schedule_milestones
6. Results stored in DB, phases/milestones created

### Q: How does risk analysis work?
1. Report submitted → `run_risk_analysis()` auto-triggered
2. Expected % computed from baseline schedule (linear interpolation)
3. Variance = expected - reported
4. GPT-4o receives report data + variance → consistency check + risk classification
5. **Hybrid scoring**: Deterministic rules bound the AI's answer (variance ≤0 = low, <10 = low, <25 = medium, ≥25 = high). AI can adjust within 1 level.
6. Cascading impact computed if ≥10% behind
7. System message posted to team chat

### Q: How does vision analysis work?
1. After each photo upload, `run_vision_analysis()` triggered
2. Fetches current report images + previous report images
3. GPT-4o receives image URLs with `detail: "low"` for cost efficiency
4. Analyzes progress, safety, quality, comparison with previous
5. Findings appended to risk assessment, posted to team chat

### Q: What happens if AI fails?
Graceful degradation:
- Extraction: documents marked as `failed`, error stored
- Risk analysis: deterministic fallback rules used (variance-based), report still succeeds
- Vision analysis: silently skipped
- Chat: returns error message to user

---

## File Handling

### Q: Where are files stored?
- **Documents**: Local disk at `uploads/{project_id}/{doc_type}.{ext}`
- **Report media**: Cloudinary (CDN), with local fallback on failure

### Q: Why Cloudinary for images but local for documents?
Images need CDN delivery, transformations (thumbnails), and public URLs for AI vision analysis. Documents are only parsed server-side, so local storage is fine.

### Q: How does Cloudinary upload work?
No SDK — uses `httpx` for signed uploads:
1. Build params dict (timestamp, folder, etc.)
2. Sort params alphabetically
3. Sign with SHA-1: `sha1(sorted_params + api_secret)`
4. POST to `https://api.cloudinary.com/v1_1/{cloud}/image/upload`

### Q: What's the 4 document slot system?
Exactly 4 document types: `contract`, `schedule`, `boq`, `budget`. Each slot holds one file. Re-uploading replaces the existing file. This simplifies extraction — AI knows which doc provides which data.

### Q: What file types are allowed?
- Documents: PDF, DOCX, XLSX, XLS
- Media: JPG, JPEG, PNG, GIF, WEBP, MP4, MOV, AVI, WEBM

### Q: What's the file size limit?
- Documents: 20 MB
- Media: 50 MB

---

## Dashboard & Analytics

### Q: How is the health score computed?
```
health_score = 100 - (sum of risk_penalties / phase_count)
```
Penalties per risk level: low=0, medium=15, high=35.

### Q: How is the current phase determined?
Linear time-based: find the phase where today falls between its computed start and end dates. Fallback to first/last phase if before/after project duration.

### Q: What does the dashboard return?
```json
{
  "project": {...},
  "current_phase": {...},
  "health_score": 85,
  "timeline_status": "On Track",
  "budget_status": "On Track",
  "phase_breakdown": [...],
  "risk_summary": {...},
  "recent_reports": [...]
}
```

---

## Chat & AI Assistant

### Q: How does team chat work?
Simple message table with `sender_type` (human/system). System messages are posted by the AI when risk analysis completes. Messages are paginated (max 200, default 50).

### Q: How does the AI assistant work?
RAG pattern:
1. User asks a question
2. `_build_project_context()` compiles: project info + WBS phases + latest risks + recent reports
3. Last 20 conversation messages loaded for context
4. GPT-4o receives system prompt (project data) + user message
5. Response saved to `ai_messages` table

### Q: Why one AI conversation per project?
Simplifies context — all team members share the same AI thread. The AI has full project context regardless of who asks.

---

## Error Handling

### Q: How are errors handled?
1. **Global handler**: Catches unhandled exceptions → 500 JSON
2. **HTTPException pattern**: Services raise with specific codes (400, 403, 404, 409, 503)
3. **AI failures**: Wrapped in try/except, graceful fallback
4. **Cloudinary failures**: Fall back to local storage
5. **DB transactions**: `get_db()` commits on success, rolls back on exception

### Q: What are common error codes?
| Code | Meaning |
|------|---------|
| 400 | Bad request (invalid data) |
| 401 | Unauthorized (bad/missing JWT) |
| 403 | Forbidden (not owner) |
| 404 | Not found (project/report/etc) |
| 409 | Conflict (duplicate email, etc) |
| 500 | Server error |

---

## Performance & Scaling

### Q: Why async everywhere?
FastAPI is async-native. Using `AsyncSession` + `asyncpg` means DB queries don't block the event loop. This handles concurrent requests efficiently.

### Q: How do you prevent N+1 queries?
No ORM `relationship()` — all joins are explicit. The dashboard service loads all phases, milestones, and risks in bulk, then computes in Python.

### Q: What's the 30K char truncation for?
Prevents exceeding GPT-4o's context window when processing large documents. 30K chars ≈ 7,500 tokens, well within limits.

---

## Deployment

### Q: How do you switch from SQLite to PostgreSQL?
Change one line in `.env`:
```env
# SQLite (dev)
DATABASE_URL=sqlite+aiosqlite:///./sitesense.db

# PostgreSQL (prod)
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/sitesense
```

### Q: How do you run migrations?
```bash
alembic upgrade head
```

### Q: How do you seed demo data?
```bash
python seed_demo.py
```
Destructive reset — deletes all data, creates fresh demo project with sample reports.

---

## Quick Reference — Key Files

| File | Purpose |
|------|---------|
| `app/main.py` | FastAPI app, 8 routers, CORS, global handler |
| `app/config.py` | Settings from .env |
| `app/database.py` | Async engine, session factory, Base |
| `app/middleware/auth.py` | JWT decode, get_current_user |
| `app/services/auth.py` | bcrypt + JWT |
| `app/services/extraction.py` | AI document parsing |
| `app/services/risk.py` | Risk + vision analysis |
| `app/services/chat.py` | Team chat + AI assistant |
| `app/ai/client.py` | OpenAI API calls |
| `app/lib/cloudinary.py` | Signed upload/delete |
| `app/lib/file_parser.py` | PDF/DOCX/Excel text extraction |
