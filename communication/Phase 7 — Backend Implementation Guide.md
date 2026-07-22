# Phase 7 — Backend Implementation Guide: Polish & Demo Prep

> **When reading this file:** Follow every step in order. Phase 7 is not about new features — it's about making sure the entire backend survives a live demo. Every step here is a hardening, verification, or polish task. No new database tables or endpoints are added.

---

## Step 1 — Full Demo Seed Script

**Objective:** Create a single master seed script that populates the ENTIRE demo state in one command — all users, project, extraction, WBS, milestones, baseline, reports, risks, human chat, and AI conversation. This is your "panic button" before the demo.

**File to create — `backend/seed_demo.py`:**
```python
"""
MASTER DEMO SEEDER
Run: python seed_demo.py
Resets and re-seeds the ENTIRE database for a clean demo.
Use this right before presenting — one command restores everything.

WARNING: This DELETES all existing data and re-creates it.
"""
import asyncio
from uuid import uuid4
from datetime import datetime, timezone, date, timedelta
from sqlalchemy import text
from app.database import async_session, engine
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.document import Document
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.baseline import Baseline
from app.models.progress_report import ProgressReport
from app.models.risk_assessment import RiskAssessment
from app.models.message import Message
from app.models.ai_conversation import AiConversation
from app.models.ai_message import AiMessage
from app.services.auth import hash_password

PASSWORD = "pass123"


async def reset_and_seed():
    """Drop all data and re-seed from scratch."""
    async with engine.begin() as conn:
        # Disable foreign key checks for clean wipe
        await conn.execute(text("SET session_replication_role = 'replica'"))
        for table in [
            "ai_messages", "ai_conversations", "messages",
            "risk_assessments", "report_media", "progress_reports",
            "schedule_milestones", "wbs_phases", "project_extractions",
            "baselines", "documents",
            "project_members", "projects", "users",
        ]:
            await conn.execute(text(f"TRUNCATE TABLE {table} CASCADE"))
        await conn.execute(text("SET session_replication_role = 'origin'"))

    async with async_session() as db:
        now = datetime.now(timezone.utc)
        project_start = date(2026, 8, 1)

        # ══════════════════════════════════
        # USERS
        # ══════════════════════════════════
        owner = User(
            id=str(uuid4()), name="John Owner", email="owner@demo.com",
            password_hash=hash_password(PASSWORD), role="owner", created_at=now,
        )
        contributor = User(
            id=str(uuid4()), name="Jane Contributor", email="site@demo.com",
            password_hash=hash_password(PASSWORD), role="contributor", created_at=now,
        )
        db.add_all([owner, contributor])

        # ══════════════════════════════════
        # PROJECT
        # ══════════════════════════════════
        project = Project(
            id=str(uuid4()), owner_id=owner.id, name="Skyline Tower Complex",
            location="Dubai, UAE", budget=25000000, duration_months=18,
            status="active", created_at=now,
        )
        db.add(project)

        db.add_all([
            ProjectMember(id=str(uuid4()), project_id=project.id, user_id=owner.id, role="owner", created_at=now),
            ProjectMember(id=str(uuid4()), project_id=project.id, user_id=contributor.id, role="contributor", created_at=now),
        ])

        # ══════════════════════════════════
        # EXTRACTION
        # ══════════════════════════════════
        extraction = ProjectExtraction(
            id=str(uuid4()), project_id=project.id,
            raw_ai_output={"_demo": True, "source": "seed_demo.py"},
            extracted_project_info={
                "contractor_name": "BuildRight Construction LLC",
                "start_date": "2026-08-01",
                "end_date": "2028-02-01",
                "total_budget": 25000000,
                "notes": "Contract signed 15 June 2026. Mobilization period: 2 weeks. Retention: 5%.",
            },
            extraction_model="gpt-4o", status="draft", created_at=now, updated_at=now,
        )
        db.add(extraction)

        # ══════════════════════════════════
        # WBS PHASES
        # ══════════════════════════════════
        phases_data = [
            ("Site Preparation & Mobilization", 0, 3, 750000, 0),
            ("Foundation Works", 1, 8, 3200000, 3),
            ("Structural Frame", 2, 16, 8500000, 11),
            ("MEP Rough-In", 3, 12, 4000000, 27),
            ("Finishing & Handover", 4, 10, 2500000, 39),
        ]
        phase_ids = {}
        for name, idx, duration, budget, offset in phases_data:
            pid = str(uuid4())
            phase_ids[name] = pid
            db.add(WbsPhase(
                id=pid, project_id=project.id, extraction_id=extraction.id,
                name=name, order_index=idx, planned_duration_weeks=duration,
                planned_budget=budget, planned_start_offset_weeks=offset,
                status="baseline", created_at=now,
            ))

        # ══════════════════════════════════
        # MILESTONES
        # ══════════════════════════════════
        milestones_data = [
            ("Site Preparation & Mobilization", "Mobilization Complete", "month", "August 2026", 100),
            ("Foundation Works", "Piling Complete", "month", "September 2026", 40),
            ("Foundation Works", "Foundation Poured", "month", "October 2026", 80),
            ("Foundation Works", "Foundation Complete", "month", "October 2026", 100),
            ("Structural Frame", "Ground Floor Slab", "month", "November 2026", 25),
            ("Structural Frame", "Steel Erection Complete", "month", "January 2027", 60),
            ("Structural Frame", "Structural Frame Complete", "month", "March 2027", 100),
            ("MEP Rough-In", "MEP Rough-In Start", "month", "April 2027", 10),
            ("MEP Rough-In", "MEP 50% Complete", "month", "May 2027", 50),
            ("MEP Rough-In", "MEP Rough-In Complete", "month", "June 2027", 100),
            ("Finishing & Handover", "Interior Finishing Start", "month", "July 2027", 20),
            ("Finishing & Handover", "Handover Complete", "month", "February 2028", 100),
        ]
        for phase_name, title, ptype, plabel, pct in milestones_data:
            db.add(ScheduleMilestone(
                id=str(uuid4()), project_id=project.id, wbs_phase_id=phase_ids[phase_name],
                title=title, period_type=ptype, period_label=plabel,
                expected_percent_complete=pct, status="baseline", created_at=now,
            ))

        # ══════════════════════════════════
        # BASELINE
        # ══════════════════════════════════
        db.add(Baseline(
            id=str(uuid4()), project_id=project.id,
            locked_at=now, locked_by=owner.id, created_at=now,
        ))

        # ══════════════════════════════════
        # PROGRESS REPORTS (4 reports, 2 with lag)
        # ══════════════════════════════════
        reports_data = [
            {
                "phase_name": "Site Preparation & Mobilization",
                "period_label": "Week 2",
                "completed_text": "Site clearing completed. Temporary fencing installed. Water and power connections established. Access road partially paved.",
                "not_completed_text": "Access road paving not yet complete. Temporary office containers arriving next week.",
                "reason_text": "",
                "reported_percent_complete": 90.0,
            },
            {
                "phase_name": "Foundation Works",
                "period_label": "Week 6",
                "completed_text": "Piling works started. 40 of 80 piles driven. Pile cap excavation for Grid A-C underway.",
                "not_completed_text": "Pile cap construction not started for Grid D-F. Excavation behind schedule due to unexpected groundwater at 3m depth.",
                "reason_text": "Groundwater encountered at 3m depth requiring dewatering. Additional equipment mobilized. Alternative supplier contacted for grade 40 concrete.",
                "reported_percent_complete": 35.0,
            },
            {
                "phase_name": "Structural Frame",
                "period_label": "Week 14",
                "completed_text": "Ground floor slab poured. First floor columns forming started. Rebar procurement completed.",
                "not_completed_text": "First floor slab not yet started. Formwork for columns still in progress.",
                "reason_text": "",
                "reported_percent_complete": 15.0,
            },
            {
                "phase_name": "Foundation Works",
                "period_label": "Week 8",
                "completed_text": "60 of 80 piles driven. Pile cap excavation started for Grid A-C. Dewatering system operational.",
                "not_completed_text": "Pile caps for Grid D-F delayed. Concrete delivery schedule conflicts with supplier.",
                "reason_text": "Supplier delay on grade 40 concrete. Alternative supplier contacted. Dewatering reducing water table successfully.",
                "reported_percent_complete": 55.0,
            },
        ]
        report_ids = []
        for rd in reports_data:
            rid = str(uuid4())
            report_ids.append(rid)
            db.add(ProgressReport(
                id=rid, project_id=project.id, wbs_phase_id=phase_ids[rd["phase_name"]],
                submitted_by=contributor.id, period_label=rd["period_label"],
                completed_text=rd["completed_text"], not_completed_text=rd["not_completed_text"],
                reason_text=rd["reason_text"], reported_percent_complete=rd["reported_percent_complete"],
                submitted_at=now,
            ))

        # ══════════════════════════════════
        # RISK ASSESSMENTS
        # ══════════════════════════════════
        risk_data = [
            {
                "phase_name": "Site Preparation & Mobilization",
                "expected_percent": 100.0, "reported_percent": 90.0, "variance": 10.0,
                "consistency_flag": "consistent",
                "consistency_note": "Reported work aligns with 90% completion. Access road paving is the only outstanding item.",
                "risk_level": "medium",
                "risk_reason": "10% behind expected completion due to access road paving delay.",
                "recommended_action": "Schedule paving contractor for next week to close out phase.",
                "cascading_impact": None,
            },
            {
                "phase_name": "Foundation Works",
                "expected_percent": 60.0, "reported_percent": 35.0, "variance": 25.0,
                "consistency_flag": "consistent",
                "consistency_note": "Reported work (60/80 piles) is consistent with 55% completion. The gap is real and significant.",
                "risk_level": "high",
                "risk_reason": "Foundation 25% behind schedule due to unexpected groundwater requiring dewatering. Pile driving slowed by ground conditions.",
                "recommended_action": "Mobilize additional dewatering equipment. Consider night shifts for pile driving to recover schedule. Escalate to project steering committee.",
                "cascading_impact": [
                    {"phase_name": "Structural Frame", "note": "Phase 'Structural Frame' start may be pushed back by ~20 days due to upstream delay"},
                    {"phase_name": "MEP Rough-In", "note": "Phase 'MEP Rough-In' start may be pushed back by ~20 days due to upstream delay"},
                ],
            },
        ]
        for rd in risk_data:
            pid = phase_ids.get(rd["phase_name"])
            cascading = rd.get("cascading_impact")
            if cascading:
                for c in cascading:
                    c["phase_id"] = phase_ids.get(c["phase_name"])
            if pid:
                db.add(RiskAssessment(
                    id=str(uuid4()), report_id=report_ids[1],  # linked to foundation report
                    project_id=project.id, wbs_phase_id=pid,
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

        # ══════════════════════════════════
        # HUMAN CHAT MESSAGES
        # ══════════════════════════════════
        chat_data = [
            (owner.id, "Hey Jane, have you seen the foundation report? The groundwater issue looks serious."),
            (contributor.id, "Yes, I submitted it yesterday. The dewatering equipment should arrive Monday. I've also contacted an alternative concrete supplier."),
            (owner.id, "Good. Let's schedule a site visit this week to assess the situation firsthand."),
            (contributor.id, "Wednesday morning works for me. I'll invite the structural engineer too. We should also review the pile driving schedule."),
            (owner.id, "Perfect. Also, the client is asking about the schedule impact. Can you prepare a brief update?"),
            (contributor.id, "Sure, I'll have it ready by Tuesday. Will include the revised pile driving timeline and updated foundation completion estimate."),
        ]
        for sender_id, content in chat_data:
            db.add(Message(
                id=str(uuid4()), project_id=project.id, sender_id=sender_id,
                sender_type="human", content=content, created_at=now,
            ))

        # ══════════════════════════════════
        # AI ASSISTANT CONVERSATION
        # ══════════════════════════════════
        ai_conv = AiConversation(
            id=str(uuid4()), project_id=project.id, user_id=owner.id, created_at=now,
        )
        db.add(ai_conv)
        await db.flush()

        ai_qa = [
            ("user", "Is my project on schedule?"),
            ("assistant",
             "Based on the current project data, your project is NOT fully on schedule. "
             "The Foundation Works phase is currently HIGH RISK with a 25% variance — expected 60% complete but only 35% reported. "
             "The delay is caused by unexpected groundwater encountered at 3m depth, requiring dewatering. "
             "The Site Preparation phase is at MEDIUM RISK with a 10% variance due to access road paving delay. "
             "All other phases have no reported progress yet."),
            ("user", "What's my biggest risk right now?"),
            ("assistant",
             "Your biggest risk is in the Foundation Works phase, which is classified as HIGH RISK. "
             "The phase is 25% behind schedule (expected 60%, reported 35%). "
             "This has cascading impact on downstream phases — Structural Frame and MEP Rough-In may both be pushed back by approximately 20 days if the foundation delay is not recovered. "
             "Recommended action: mobilize additional dewatering equipment and consider night shifts for pile driving to recover schedule."),
            ("user", "What should I do next?"),
            ("assistant",
             "Based on the risk data, here are your priority actions:\n"
             "1) Mobilize additional dewatering equipment immediately to address the groundwater issue.\n"
             "2) Consider night shifts for pile driving to recover the 25% schedule gap.\n"
             "3) Schedule a site visit to assess the situation firsthand.\n"
             "4) Prepare a client update on the revised timeline, especially for foundation and structural phases.\n"
             "5) Contact the alternative concrete supplier to resolve the delivery schedule conflict."),
        ]
        for role, content in ai_qa:
            db.add(AiMessage(
                id=str(uuid4()), conversation_id=ai_conv.id,
                role=role, content=content, created_at=now,
            ))

        await db.commit()

    print("=" * 60)
    print("  DEMO DATABASE RESET AND SEEDED SUCCESSFULLY")
    print("=" * 60)
    print(f"  Login:  owner@demo.com / {PASSWORD}")
    print(f"  Login:  site@demo.com  / {PASSWORD}")
    print(f"  Project: Skyline Tower Complex (Dubai, UAE)")
    print(f"  Status:  active (baseline locked)")
    print(f"  Data:    5 WBS phases, 12 milestones, 4 reports,")
    print(f"           2 risk assessments, 6 chat messages,")
    print(f"           AI conversation with 3 Q&A pairs")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(reset_and_seed())
```

**Verification:**
```bash
cd backend
python seed_demo.py
```
Expected: Full reset message with all demo data listed.

---

## Step 2 — Global Error Handler

**Objective:** Add a global exception handler so unexpected errors return clean JSON instead of HTML stack traces.

**File to edit — `backend/app/main.py`:** Add the exception handler after the app definition. Replace its entire contents with:
```python
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.routers import auth, projects, documents, dashboard, reports, risk, chat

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


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all handler — returns clean JSON instead of HTML error pages."""
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error": str(exc)[:200],
            "path": str(request.url),
        },
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong. Please try again."},
    )


app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(dashboard.router)
app.include_router(reports.router)
app.include_router(risk.router)
app.include_router(chat.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/")
async def root():
    return {
        "name": "Sitesense API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }
```

**What this does:** Any unhandled exception returns a clean JSON response with status 500 instead of an HTML error page. The `/` root endpoint provides a quick API info check.

**Verification:**
```bash
curl http://localhost:8000/
# → {"name":"Sitesense API","version":"0.1.0","docs":"/docs","health":"/health"}
```

---

## Step 3 — Endpoint Health Check

**Objective:** Create a script that tests every single endpoint to verify they're all working.

**File to create — `backend/check_endpoints.py`:**
```python
"""
Quick endpoint health check.
Run: python check_endpoints.py
Tests every endpoint returns the expected status code.
"""
import asyncio
import httpx

BASE = "http://localhost:8000"


async def check():
    async with httpx.AsyncClient(base_url=BASE, timeout=30) as client:
        results = []

        # ── Unauthenticated endpoints ──
        tests = [
            ("GET",  "/health",               None,   200),
            ("GET",  "/",                     None,   200),
            ("POST", "/auth/register",        {"name":"test","email":"check@test.com","password":"pass123"}, 201),
            ("POST", "/auth/login",           {"email":"check@test.com","password":"pass123"}, 200),
        ]

        for method, path, body, expected in tests:
            try:
                if method == "GET":
                    r = await client.get(path)
                else:
                    r = await client.post(path, json=body)
                status = "PASS" if r.status_code == expected else "FAIL"
                results.append((f"{method} {path}", r.status_code, expected, status))
            except Exception as e:
                results.append((f"{method} {path}", "ERR", expected, "FAIL"))

        # ── Login as owner for authenticated endpoints ──
        login = await client.post("/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
        if login.status_code != 200:
            print("FATAL: Cannot login as owner. Run seed_demo.py first.")
            return
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Get project ID
        projects_resp = await client.get("/projects", headers=headers)
        if projects_resp.status_code != 200 or not projects_resp.json():
            print("FATAL: No projects found. Run seed_demo.py first.")
            return
        pid = projects_resp.json()[0]["id"]

        # ── Authenticated endpoints ──
        auth_tests = [
            ("GET",  f"/auth/me",                                  headers, 200),
            ("GET",  f"/projects",                                 headers, 200),
            ("GET",  f"/projects/{pid}",                           headers, 200),
            ("GET",  f"/projects/{pid}/members",                   headers, 200),
            ("GET",  f"/projects/{pid}/documents",                 headers, 200),
            ("GET",  f"/projects/{pid}/extraction",                headers, 200),
            ("GET",  f"/projects/{pid}/baseline",                  headers, 200),
            ("GET",  f"/projects/{pid}/dashboard",                 headers, 200),
            ("GET",  f"/projects/{pid}/reports",                   headers, 200),
            ("GET",  f"/projects/{pid}/risks",                     headers, 200),
            ("GET",  f"/projects/{pid}/risks/latest",              headers, 200),
            ("GET",  f"/projects/{pid}/messages?limit=10",         headers, 200),
            ("GET",  f"/projects/{pid}/ai-chat/history",           headers, 200),
        ]

        for method, path, h, expected in auth_tests:
            try:
                r = await client.get(path, headers=h)
                status = "PASS" if r.status_code == expected else "FAIL"
                results.append((f"{method} {path}", r.status_code, expected, status))
            except Exception as e:
                results.append((f"{method} {path}", "ERR", expected, "FAIL"))

        # ── Print results ──
        passed = sum(1 for _, _, _, s in results if s == "PASS")
        total = len(results)
        print(f"\n{'='*60}")
        print(f"  ENDPOINT HEALTH CHECK: {passed}/{total} passed")
        print(f"{'='*60}")
        for name, got, expected, status in results:
            icon = "✓" if status == "PASS" else "✗"
            print(f"  {icon} {name:<50} got={got} expected={expected} [{status}]")
        print(f"{'='*60}")


if __name__ == "__main__":
    asyncio.run(check())
```

**Verification:**
```bash
cd backend
python seed_demo.py       # ensure fresh data
python check_endpoints.py # test all endpoints
```
Expected: `ENDPOINT HEALTH CHECK: 17/17 passed` (or close — some endpoints may 404 if no baseline/extraction yet, which is correct behavior).

---

## Step 4 — CORS Verification

**Objective:** Verify CORS headers are correctly set so the frontend can reach the backend.

```bash
# Test preflight OPTIONS request
curl -X OPTIONS http://localhost:8000/projects \
  -H "Origin: http://localhost:5174" \
  -H "Access-Control-Request-Method: GET" \
  -H "Access-Control-Request-Headers: Authorization" \
  -v 2>&1 | grep -i "access-control"

# Expected headers:
# access-control-allow-origin: http://localhost:5174
# access-control-allow-methods: GET, POST, PUT, DELETE, OPTIONS
# access-control-allow-headers: Authorization, Content-Type
# access-control-allow-credentials: true
```

If CORS headers are missing or wrong, verify `backend/app/main.py` has the CORSMiddleware configured with `allow_origins=["*"]`.

---

## Step 5 — API Summary Endpoint

**Objective:** Add a `/summary` endpoint that lists all available endpoints — useful for debugging and demo narration.

**File to edit — `backend/app/main.py`:** Add this endpoint before the `health_check`:
```python
@app.get("/summary")
async def api_summary():
    """List all available API endpoints grouped by module."""
    return {
        "auth": [
            "POST /auth/register — Create user account",
            "POST /auth/login — Get JWT token",
            "GET /auth/me — Get current user info",
        ],
        "projects": [
            "POST /projects — Create project (auto-adds owner as member)",
            "GET /projects — List user's projects",
            "GET /projects/{id} — Project detail (membership check)",
            "POST /projects/{id}/members — Add contributor by email (owner only)",
            "GET /projects/{id}/members — List project members",
        ],
        "documents": [
            "POST /projects/{id}/documents — Upload document (owner only)",
            "GET /projects/{id}/documents — List documents (all 4 type slots)",
        ],
        "extraction": [
            "POST /projects/{id}/documents/extract — Trigger AI extraction (owner only)",
            "GET /projects/{id}/extraction — Get draft extraction",
            "PUT /projects/{id}/extraction — Edit extraction (owner only)",
        ],
        "baseline": [
            "POST /projects/{id}/baseline — Lock baseline (owner only)",
            "GET /projects/{id}/baseline — Get locked baseline",
        ],
        "dashboard": [
            "GET /projects/{id}/dashboard — Computed dashboard data",
        ],
        "reports": [
            "POST /projects/{id}/reports — Submit progress report",
            "GET /projects/{id}/reports — List reports",
            "GET /projects/{id}/reports/{reportId} — Report detail",
            "POST /projects/{id}/reports/{reportId}/media — Attach media to report",
        ],
        "risk": [
            "POST /projects/{id}/reports/{reportId}/analyze — Trigger risk analysis",
            "GET /projects/{id}/risks — List all risk assessments",
            "GET /projects/{id}/risks/latest — Latest risk per phase",
        ],
        "chat": [
            "POST /projects/{id}/messages — Send human message",
            "GET /projects/{id}/messages — Get message history",
            "POST /projects/{id}/ai-chat — Ask AI assistant",
            "GET /projects/{id}/ai-chat/history — Get AI conversation",
        ],
        "total_endpoints": 27,
    }
```

**Verification:**
```bash
curl http://localhost:8000/summary | python -m json.tool
```

---

## Step 6 — Seed Demo Data + Verify Full State

**Objective:** Run the master seed and verify every piece of data is present.

```bash
cd backend
python seed_demo.py
```

**Then verify each data layer:**
```bash
# ── Users ──
psql -U postgres -d sitesense -c "SELECT email, role FROM users;"
# → owner@demo.com (owner), site@demo.com (contributor)

# ── Project ──
psql -U postgres -d sitesense -c "SELECT name, status, budget FROM projects;"
# → Skyline Tower Complex, active, 25000000

# ── Members ──
psql -U postgres -d sitesense -c "SELECT u.email, pm.role FROM project_members pm JOIN users u ON pm.user_id = u.id;"
# → owner@demo.com (owner), site@demo.com (contributor)

# ── Baseline ──
psql -U postgres -d sitesense -c "SELECT project_id, locked_by FROM baselines;"
# → 1 row

# ── WBS Phases ──
psql -U postgres -d sitesense -c "SELECT name, order_index, status FROM wbs_phases ORDER BY order_index;"
# → 5 rows, all status='baseline'

# ── Milestones ──
psql -U postgres -d sitesense -c "SELECT COUNT(*) FROM schedule_milestones;"
# → 12

# ── Reports ──
psql -U postgres -d sitesense -c "SELECT period_label, reported_percent_complete FROM progress_reports;"
# → 4 rows (Week 2: 90%, Week 6: 35%, Week 14: 15%, Week 8: 55%)

# ── Risks ──
psql -U postgres -d sitesense -c "SELECT risk_level, variance FROM risk_assessments;"
# → Medium (10%), High (25%)

# ── Chat ──
psql -U postgres -d sitesense -c "SELECT COUNT(*) FROM messages;"
# → 6

# ── AI ──
psql -U postgres -d sitesense -c "SELECT role, LEFT(content, 50) FROM ai_messages;"
# → user/assistant alternating, 6 rows
```

---

## Step 7 — Full Demo Flow Test (Backend Only)

**Objective:** Simulate the entire demo flow using curl, step by step. This is your dress rehearsal.

```bash
# ══════════════════════════════════════════════════════════
# FULL DEMO FLOW — Backend-only walkthrough
# ══════════════════════════════════════════════════════════

# Step 1: Register a new user
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Demo User","email":"demo@test.com","password":"pass123","role":"owner"}'
# → 201

# Step 2: Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@test.com","password":"pass123"}'
# → Save TOKEN

# Step 3: List projects (should show seeded project)
curl http://localhost:8000/projects -H "Authorization: Bearer $TOKEN"
# → 200, shows Skyline Tower Complex

# Step 4: View project detail
curl http://localhost:8000/projects/$PROJECT_ID -H "Authorization: Bearer $TOKEN"
# → 200, project detail with current_user_role

# Step 5: Dashboard — the money shot
curl http://localhost:8000/projects/$PROJECT_ID/dashboard -H "Authorization: Bearer $TOKEN"
# → 200, shows:
#   - timeline_status: "Delayed" (red)
#   - budget_status: "Over" (red)
#   - health_score: ~57.5
#   - current_phase: "Site Preparation & Mobilization" (or whatever today falls in)
#   - risk_summary with per-phase levels

# Step 6: Risk panel
curl http://localhost:8000/projects/$PROJECT_ID/risks/latest -H "Authorization: Bearer $TOKEN"
# → 200, Foundation HIGH risk with cascading

# Step 7: Reports
curl http://localhost:8000/projects/$PROJECT_ID/reports -H "Authorization: Bearer $TOKEN"
# → 200, 4 reports with media_count

# Step 8: Human chat
curl http://localhost:8000/projects/$PROJECT_ID/messages -H "Authorization: Bearer $TOKEN"
# → 200, 6 seeded messages

# Step 9: AI assistant — ask about the biggest risk
curl -X POST http://localhost:8000/projects/$PROJECT_ID/ai-chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"message":"What is the biggest risk on this project right now?"}'
# → 200, grounded answer referencing Foundation HIGH risk, 25% variance

# Step 10: AI assistant — ask what to do
curl -X POST http://localhost:8000/projects/$PROJECT_ID/ai-chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"message":"What are the top 3 things I should do this week?"}'
# → 200, specific actionable recommendations from risk data
```

---

## Step 8 — Final Checklist

**Objective:** Verify everything is production-ready for the demo.

```bash
# Run all checks in sequence:
cd backend

# 1. Fresh database
python seed_demo.py

# 2. Server starts clean
uvicorn app.main:app --reload --port 8000

# 3. All endpoints respond
python check_endpoints.py

# 4. API docs load
# Open http://localhost:8000/docs in browser

# 5. API summary
curl http://localhost:8000/summary
```

**Backend checklist:**
- [ ] `python seed_demo.py` runs without errors
- [ ] `python check_endpoints.py` shows all endpoints passing
- [ ] Server starts on port 8000 without errors
- [ ] Swagger docs at `/docs` load and show all 27+ endpoints
- [ ] `/health` returns `{"status":"ok"}`
- [ ] `/summary` lists all endpoints
- [ ] CORS headers present (frontend can reach backend)
- [ ] Global exception handler returns JSON, not HTML
- [ ] Login works for both users
- [ ] Dashboard shows real risk data (Delayed + Over status)
- [ ] AI assistant gives grounded answers referencing real numbers
- [ ] Human chat messages persist and display correctly
- [ ] All owner-only endpoints reject contributor (403)
- [ ] All authenticated endpoints reject unauthenticated requests (401)
- [ ] No Python errors in terminal when navigating through demo flow

---

## Backend Complete — All Phases Summary

| Phase | Endpoints Added | Tables Added | Key Feature |
|---|---|---|---|
| 1 | 8 | 3 (users, projects, project_members) | Auth + Project CRUD |
| 2 | +7 | 5 (documents, extractions, wbs, milestones, baselines) | Document upload + AI extraction + baseline lock |
| 3 | +1 | 0 | Dashboard aggregation |
| 4 | +4 | 2 (progress_reports, report_media) | Progress reporting |
| 5 | +3 | 1 (risk_assessments) | AI risk analysis + cascading |
| 6 | +4 | 3 (messages, ai_conversations, ai_messages) | Human chat + AI assistant |
| 7 | +1 | 0 | Polish, error handling, demo prep |
| **Total** | **28** | **14** | **Full construction intelligence platform** |
