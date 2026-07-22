# Sitesense - Full System Test Guide

> Step-by-step guide to test every feature of the Sitesense app.
> Check each step as you go. Mark status: **PASS**, **FAIL**, or **MISSING**.
> Fill in the Notes column with details if something fails.

---

## Prerequisites

Before starting, ensure both servers are running:

```
# Terminal 1 - Backend (port 8000)
cd C:\Users\Eyobw\OneDrive\Desktop\construction\backend
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 - Frontend (port 5174)
cd C:\Users\Eyobw\OneDrive\Desktop\construction\Frontend\plan-whisperer-65-main
npm run dev
```

Verify both are up:
- Backend: open http://localhost:8000/docs in browser -> Swagger UI loads
- Frontend: open http://localhost:5174 in browser -> Login page loads

---

## Section 1 - Authentication

### 1.1 Login Page Loads

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 1 | Open http://localhost:5174 | Redirects to /login | | |
| 2 | Check left panel (desktop only) | Shows marketing copy + 3 feature cards | | |
| 3 | Check form fields | Email (pre-filled: owner@demo.com), Password (pre-filled: pass123), Sign In button | | |
| 4 | Check demo accounts shown | Shows owner@demo.com/pass123 and site@demo.com/pass123 | | |
| 5 | Check "No account?" link | Link to /register | | |

### 1.2 Login Success

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 6 | Click "Sign In" | Shows "Signing in..." spinner on button | | |
| 7 | After login | Toast shows "Welcome back" | | |
| 8 | After login | Navigates to /projects | | |
| 9 | Check header | Shows Sitesense logo, Projects link, user avatar with name/role, logout button | | |

### 1.3 Login Failure

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 10 | Log out, then enter wrong password | Toast shows error message | | |
| 11 | Enter invalid email (nonexistent) | Toast shows error message | | |

### 1.4 Register Page

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 12 | Navigate to /register | Form with Name, Email, Password + role toggle (owner/contributor) | | |
| 13 | Fill valid data, click Create | Shows "Creating..." spinner, then toast "Account created", goes to /projects | | |
| 14 | Try registering with existing email | Toast shows error | | |

### 1.5 Auth Persistence

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 15 | After login, refresh the page | Stays logged in, navigates to /projects | | |
| 16 | Dev tools > Application > Local Storage | Key sitesense_token exists with JWT value | | |

### 1.6 Logout

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 17 | Click logout button in header | Navigates to /login, token removed from localStorage | | |
| 18 | After logout, try /projects directly | Redirects back to /login | | |

---

## Section 2 - Project Management

### 2.1 Projects List Page

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 19 | Log in as owner@demo.com | Projects list loads | | |
| 20 | Check page title | Shows "Workspace / Projects" | | |
| 21 | Check project count | Shows count of active projects | | |
| 22 | Check user info in header | Shows signed-in user name | | |
| 23 | Check project cards | Each card: status badge, role badge, name, location, budget, duration, created date | | |

### 2.2 Create New Project (Owner Only)

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 24 | Click "New project" button | Dialog opens with form | | |
| 25 | Check form fields | Name (required), Location (optional), Budget (optional), Duration (optional) | | |
| 26 | Fill name only, submit | Project created, navigates to detail page | | |
| 27 | Check header | "Baseline pending" badge visible | | |
| 28 | Go back to projects list | New project appears in list | | |

### 2.3 Contributor View

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 29 | Log out, log in as site@demo.com | Projects list loads | | |
| 30 | Check "New project" button | Should NOT be visible for contributors | | |
| 31 | Check project card | Shows project with role "contributor" | | |

### 2.4 Navigate to Project Detail

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 32 | Click on a project card | Navigates to /projects/$id | | |
| 33 | Check project header | Back link, baseline badge, name, location, budget, duration, team button | | |
| 34 | Check tab bar | 6 tabs: Overview, Documents, Reports, Risks, Team Chat, AI Assistant | | |
| 35 | Check active tab | Overview tab is active by default | | |

---

## Section 3 - Member Management

### 3.1 View Members

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 36 | Click "Team (N)" button | Dialog opens showing member list | | |
| 37 | Check member cards | Each: avatar (initial), name, email, role badge (owner/contributor) | | |
| 38 | Check seed data | Shows John Owner (owner) + Jane Site (contributor) | | |

### 3.2 Add Member

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 39 | Type email in input (e.g. site@demo.com) | Input accepts text | | |
| 40 | Click "Add" button | Spinner, then toast "Contributor added" | | |
| 41 | Check member list | New member appears | | |
| 42 | Try adding non-existent email | Toast shows error | | |
| 43 | Try adding already-member email | Toast shows error | | |
| 44 | Log in as contributor, try adding | Should fail (only owner can add) | | |

---

## Section 4 - Document Upload

### 4.1 Documents Tab

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 45 | Navigate to Documents tab | 4 slots: Contract, Schedule, BOQ, Budget | | |
| 46 | Check each empty slot | Icon, label, description, "Upload" button | | |
| 47 | Check seed data | 4 uploaded files with extraction status "done" | | |

### 4.2 Upload Document

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 48 | Click "Upload" on Contract slot | File picker opens | | |
| 49 | Select a PDF | Upload starts, shows spinner | | |
| 50 | After upload | Filename, size (KB), extraction status "pending" badge | | |
| 51 | Upload to occupied slot | Old file replaced, new file appears | | |

### 4.3 File Type Validation

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 52 | Try uploading .txt file | Error (only PDF, DOCX, XLSX allowed) | | |
| 53 | Try uploading .exe file | Error | | |

### 4.4 Extraction Trigger

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 54 | All 4 docs uploaded (status: pending) | "Run AI extraction" button visible | | |
| 55 | Click "Run AI extraction" | Shows spinner, waits for AI | | |
| 56 | After extraction | Toast "AI extraction complete", all doc statuses -> "done" | | |
| 57 | Check extraction review section | Gantt chart, WBS phases table, project info fields | | |

### 4.5 Extraction Review

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 58 | Check "AI Extracted Baseline" heading | Shows with "Draft" badge | | |
| 59 | Check project info fields | Contractor name, Start date, Completion date, Total budget | | |
| 60 | Check Gantt chart | Phase bars positioned correctly | | |
| 61 | Check WBS phases table | Columns: #, Phase name, Duration, Budget, Start offset | | |
| 62 | Check schedule milestones list | Title, period, expected % | | |

### 4.6 Extraction Edit (Before Baseline Lock)

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 63 | Edit "Contractor name" field | Saves on change (PUT to /extraction) | | |
| 64 | Edit "Start date" | Saves immediately | | |
| 65 | Edit "Total budget" | Saves immediately | | |

---

## Section 5 - Baseline Lock

### 5.1 Lock Baseline

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 66 | Check "Lock baseline" section | Shows "Confirm & Lock Baseline" with explanation | | |
| 67 | Click "Lock baseline" button | Shows spinner | | |
| 68 | After lock | Toast "Baseline locked", navigates to Overview tab | | |
| 69 | Check header badge | Changes to "Baseline locked" (green) with lock icon | | |

### 5.2 Baseline Locked Behavior

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 70 | Go to Documents tab | Shows "Locked baseline - read-only" | | |
| 71 | Try editing project info | Fields are read-only | | |
| 72 | PUT /extraction API | Returns 400 "Cannot edit after baseline locked" | | |
| 73 | POST /baseline again | Returns 400 "Baseline already locked" | | |

### 5.3 Dashboard After Lock

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 74 | Navigate to Overview tab | Dashboard loads with data | | |
| 75 | "No baseline" CTA | NOT visible (baseline is locked) | | |
| 76 | "Plan-only view" banner | Shows when no reports exist | | |

---

## Section 6 - Dashboard (Overview Tab)

### 6.1 Stat Cards

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 77 | Health Score card | SVG ring with number, label (Healthy/Watch closely/Critical) | | |
| 78 | Timeline card | Badge: On Track (green) / At Risk (yellow) / Delayed (red) | | |
| 79 | Budget card | Badge: Normal (green) / Warning (yellow) / Over (red) | | |
| 80 | Current Phase card | Phase name + "Phase X of Y" | | |

### 6.2 Gantt Chart

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 81 | Phase Timeline section | Gantt chart with all WBS phases | | |
| 82 | Phase bars | Correct width proportional to duration | | |
| 83 | Current phase highlight | Primary border/glow on current bar | | |
| 84 | Week labels | "Week 0" left, "Week N" right | | |

### 6.3 Budget Breakdown

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 85 | Budget by Phase section | Horizontal bars for each phase | | |
| 86 | Budget values | Phase name, amount ($), percentage | | |
| 87 | Total | "Total: $X" in subtitle | | |

### 6.4 Risk Summary

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 88 | No reports submitted | Risk Summary NOT visible | | |
| 89 | After reports with risks | Risk Summary appears with phase risk levels | | |

---

## Section 7 - Progress Reports

### 7.1 Reports Tab - No Baseline

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 90 | Navigate to Reports (before baseline) | "Baseline required" with warning icon | | |
| 91 | Check message | "Lock the baseline plan before contributors can submit..." | | |

### 7.2 Reports Tab - After Baseline

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 92 | Navigate to Reports (after baseline) | "Progress Reports" heading + "New report" button | | |
| 93 | With no reports | "No reports yet. Submit the first one to kick off risk tracking." | | |

### 7.3 Submit Report Form

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 94 | Click "New report" | Form appears, button changes to "Cancel" | | |
| 95 | Check form fields | Phase dropdown, Period label, Completed text, Not completed text, Percent slider, File area | | |
| 96 | Check phase dropdown | Lists all WBS phases from baseline | | |
| 97 | Check default percent | 50% | | |
| 98 | Check file attachment | "+ Add file" dashed button | | |

### 7.4 Report Validation

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 99 | Submit with empty phase | Toast error "Select a phase" | | |
| 100 | Percent < 60%, no reason | Toast error "A reason is required when reporting a gap" | | |
| 101 | Percent < 60%, with reason | Submits successfully | | |
| 102 | Fill "not completed", no reason | Reason field appears (warning style) | | |

### 10.5 Report Submission Flow

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 103 | Fill form, click "Submit report" | Spinner "Submitting..." | | |
| 104 | After submission | Toast "Report submitted - AI risk analysis complete" | | |
| 105 | Form closes | Returns to reports list | | |
| 106 | Check reports list | New report at top of list | | |
| 107 | Check report card | Author avatar, phase name, period, percent, text (truncated), date | | |
| 108 | Expand report | Full details: Completed, Not completed, Reason | | |

### 7.6 File Attachment

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 109 | Click "+ Add file" | File picker opens | | |
| 110 | Select image file | Chip appears with filename + X to remove | | |
| 111 | Add another file | Second chip appears | | |
| 112 | Click X on chip | File removed | | |

---

## Section 8 - Risk Assessments

### 8.1 Risks Tab - Empty State

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 113 | Navigate to Risks (before reports) | Shield icon + "No risk data yet" | | |
| 114 | Check message | "Risk assessments are generated automatically when contributors submit reports." | | |

### 8.2 Risks Tab - After Reports

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 115 | After submitting reports | Risk cards appear | | |
| 116 | Check risk card | Warning icon, phase name, risk level badge (HIGH/MEDIUM/LOW), reason, variance, date | | |
| 117 | Expand risk card | Risk reason, Recommended action, Consistency, Cascading impact, Confidence % | | |

### 8.3 Filter & Sort

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 118 | Filter dropdown | All levels, High, Medium, Low | | |
| 119 | Select "High" | Only high-risk shown | | |
| 120 | Select "All levels" | All risks shown | | |
| 121 | Sort toggle button | Ascending/descending toggle | | |
| 122 | Empty filter result | "No risks at this level." | | |

---

## Section 9 - Team Chat

### 9.1 Chat Tab - Empty State

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 123 | Navigate to Team Chat tab | Chat interface with "Team chat" header + message count badge | | |
| 124 | Empty state | "Start the conversation - ask a question about project status or report progress." | | |

### 9.2 Send Message

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 125 | Type a message | Text appears in input | | |
| 126 | Click Send (or Enter) | Spinner on send button | | |
| 127 | After send | Input clears, message appears in chat | | |
| 128 | Own message | Right-aligned, primary bg, sender name + timestamp | | |

### 9.3 Chat Behavior

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 129 | Send multiple messages | Chronological order (oldest first) | | |
| 130 | Auto-scroll | Scrolls to bottom on new message | | |
| 131 | Shift+Enter | Newline inserted (not sent) | | |
| 132 | Enter alone | Message sent | | |
| 133 | Send button empty input | Disabled | | |
| 134 | Refresh page | Messages persist | | |

### 9.4 Multi-User Chat

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 135 | Log in as contributor, send message | Message with contributor's name | | |
| 136 | Log back in as owner | Both users' messages visible | | |

---

## Section 10 - AI Assistant

### 10.1 Empty State

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 137 | Navigate to AI Assistant tab | Bot icon + "Ask about your project" heading | | |
| 138 | Check description | "The AI has context from your WBS phases, schedule, budget, reports, and risk assessments." | | |
| 139 | Check suggestion buttons | 6 suggestion buttons visible | | |

### 10.2 Ask Question

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 140 | Click suggestion button | Text appears in input | | |
| 141 | Type custom question | Text appears in input | | |
| 142 | Press Enter or click Send | User message appears (right-aligned, primary bg) | | |
| 143 | While waiting | "Thinking..." with spinner + bot icon | | |
| 144 | After response | AI response (left-aligned, bot icon) with grounded answer | | |
| 145 | Check answer quality | References actual phase names, budgets, dates | | |

### 10.3 AI Context Verification

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 146 | Ask "What is the total budget?" | Correct total budget amount | | |
| 147 | Ask "List all WBS phases" | Actual phase names from extraction | | |
| 148 | Ask "What risks exist?" | References actual risk assessments (or says none) | | |
| 149 | Ask "What reports have been submitted?" | Actual report data (or says none) | | |

### 10.4 Conversation Persistence

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 150 | Ask question, get answer | Conversation visible | | |
| 151 | Refresh page | Previous conversation loads | | |
| 152 | Ask another question | Continues same conversation | | |

### 10.5 Error Handling

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 153 | If AI fails | "Sorry, I couldn't process that question. Please try again." | | |
| 154 | Send button while AI responding | Disabled | | |
| 155 | Send empty message | Button disabled | | |

---

## Section 11 - Global UI

### 11.1 Header

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 156 | Logo area | HardHat icon + "Sitesense" + "Construction Intelligence" | | |
| 157 | Authenticated state | Projects link, user avatar (initial+name+role), logout button | | |
| 158 | Unauthenticated state | "Sign in" and "Get started" buttons | | |
| 159 | Projects link active | Highlighted on /projects/* routes | | |

### 11.2 Tab Navigation

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 160 | Tab bar | 6 tabs, horizontally scrollable on mobile | | |
| 161 | Active tab indicator | Primary-colored underline | | |
| 162 | Click each tab | URL updates ?tab= param, correct content renders | | |
| 163 | AI badge | Risks and AI Assistant tabs show "AI" badge | | |
| 164 | Direct URL with tab param | /projects/$id?tab=reports loads Reports tab | | |

### 11.3 Loading States

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 165 | Projects list loading | 3 skeleton cards (animated pulse) | | |
| 166 | Dashboard loading | 4 stat card skeletons + gantt + budget | | |
| 167 | Reports loading | 3 report card skeletons | | |
| 168 | Risks loading | 3 risk card skeletons | | |

### 11.4 Empty States

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 169 | No projects (new user) | "No projects yet. Create your first project to get started." | | |
| 170 | Contributor no projects | "You're not linked to any projects yet..." | | |
| 171 | No reports | "No reports yet. Submit the first one to kick off risk tracking." | | |
| 172 | No risk data | "No risk data yet. Risk assessments are generated automatically..." | | |
| 173 | No chat messages | "Start the conversation..." | | |
| 174 | AI assistant empty | Bot icon + suggestion buttons | | |

### 11.5 Error Boundary

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 175 | Component throws error | "Something went wrong" + error message + "Reload app" button | | |
| 176 | Click "Reload app" | Navigates to /, error cleared | | |

### 11.6 404 Page

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 177 | Navigate to /nonexistent | "404 / Off the blueprint" + "Return home" link | | |

### 11.7 Responsive Design

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 178 | Mobile (<768px) | Single column, stat cards stack, tabs scroll | | |
| 179 | Tablet (768-1024px) | 2-column stat cards | | |
| 180 | Desktop (>1280px) | Full layout, 4-column stat cards | | |

---

## Section 12 - Swagger / API Docs

### 12.1 Swagger UI

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 181 | Open http://localhost:8000/docs | Swagger UI loads | | |
| 182 | Check endpoint count | 28 endpoints across all tags | | |
| 183 | Bearer Auth | "Authorize" button, accepts JWT | | |
| 184 | Try It Out on GET /projects | Returns project list | | |

### 12.2 ReDoc

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 185 | Open http://localhost:8000/redoc | ReDoc documentation loads | | |

### 12.3 Health Check

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 186 | Open http://localhost:8000/health | {"status": "ok"} | | |

---

## Section 13 - End-to-End Demo Flow

Full happy path test as a demo.

| # | Step | Expected | Status | Notes |
|---|------|----------|--------|-------|
| 187 | Reset: cd backend && python seed_demo.py | Database reset | | |
| 188 | Restart backend if needed | Running on port 8000 | | |
| 189 | Log in as owner@demo.com | Login successful, projects list | | |
| 190 | Click "Skyline Tower Complex" | Project detail loads, 6 tabs | | |
| 191 | Overview tab | Dashboard: health=75, timeline="Delayed", budget="Over", 9 phases | | |
| 192 | Documents tab | 4 uploaded docs, extraction "done" | | |
| 193 | Click Gantt chart | Phase timeline visible with bars | | |
| 194 | Reports tab | Seed reports listed, expand one | | |
| 195 | Risks tab | Risk assessments listed, filter by level | | |
| 196 | Team Chat tab | Seed chat messages visible | | |
| 197 | Send a new message | Message appears in chat | | |
| 198 | AI Assistant tab | Suggestion buttons visible | | |
| 199 | Ask "What is the current status?" | AI gives grounded answer with phase names, dates, budget | | |
| 200 | Go to Reports > New report | Fill form, submit report | | |
| 201 | Check Risks tab | New risk assessment appears after report | | |
| 202 | Go to Overview | Dashboard updated with new risk data | | |

---

## Section 14 - Known Limitations

These are NOT bugs, but known incomplete features:

| # | Item | Status | Notes |
|---|------|--------|-------|
| L1 | No delete button for documents | BY DESIGN | Upload replaces existing doc of same type |
| L2 | No remove member button | BY DESIGN | Backend has no DELETE /members endpoint |
| L3 | Report file upload not wired to backend media API | PARTIAL | Files selected client-side but not uploaded via /media endpoint after report creation |
| L4 | AI Assistant has single conversation per project | BY DESIGN | No conversation switching/sidebar (API returns one conversation) |
| L5 | Contributor cannot upload documents | BY DESIGN | Only owners can upload |
| L6 | Contributor cannot trigger extraction or lock baseline | BY DESIGN | Owner-only actions |

---

## Summary Scorecard

| Section | Total Tests | PASS | FAIL | MISSING | N/A |
|---------|-------------|------|------|---------|-----|
| 1 - Authentication | 18 | | | | |
| 2 - Project Management | 17 | | | | |
| 3 - Member Management | 9 | | | | |
| 4 - Document Upload | 22 | | | | |
| 5 - Baseline Lock | 13 | | | | |
| 6 - Dashboard | 13 | | | | |
| 7 - Progress Reports | 19 | | | | |
| 8 - Risk Assessments | 10 | | | | |
| 9 - Team Chat | 12 | | | | |
| 10 - AI Assistant | 19 | | | | |
| 11 - Global UI | 25 | | | | |
| 12 - Swagger / API Docs | 6 | | | | |
| 13 - E2E Demo Flow | 16 | | | | |
| **TOTAL** | **199** | | | | |

---

## Quick Reset Commands

```powershell
# Full reset (destructive - resets all data)
cd C:\Users\Eyobw\OneDrive\Desktop\construction\backend
Get-Process python | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
python seed_demo.py
python -m uvicorn app.main:app --reload --port 8000

# Frontend (if not running)
cd C:\Users\Eyobw\OneDrive\Desktop\construction\Frontend\plan-whisperer-65-main
npm run dev
```

## Test Accounts

| Email | Password | Role |
|-------|----------|------|
| owner@demo.com | pass123 | Owner |
| site@demo.com | pass123 | Contributor |

## Key URLs

| URL | Purpose |
|-----|---------|
| http://localhost:5174 | Frontend |
| http://localhost:8000/docs | Swagger UI |
| http://localhost:8000/redoc | ReDoc |
| http://localhost:8000/health | Health check |
| http://localhost:8000/summary | API summary |
