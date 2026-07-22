# Sitesense Frontend — Phased Implementation Plan

> **Goal:** Build a production-quality React SPA that consumes the Sitesense backend API, delivering a demo-ready construction project intelligence platform that will impress hackathon judges, investors, and the Ministry of Innovation.

> **Design DNA:** The existing frontend (`Frontend/plan-whisperer-65-main/`) provides the visual language — dark blueprint theme, amber/construction accents, glass-card aesthetics, shadcn/ui components, lucide icons. We preserve this identity entirely while rebuilding the data layer from scratch.

---

## Technology Stack (Locked)

| Layer | Choice | Why |
|-------|--------|-----|
| Framework | React 19 + Vite 8 | Fast HMR, modern React |
| Routing | TanStack Router (file-based) | Already set up, type-safe params/search |
| State | TanStack React Query | Server state cache, optimistic updates, polling |
| Auth State | React Context (thin) | Token + user only — all other state from React Query |
| Styling | Tailwind CSS 4 + custom theme | Dark blueprint, amber accents — already designed |
| Components | shadcn/ui (Radix primitives) | Full suite already installed |
| Forms | react-hook-form + Zod | Validated forms for report submission, project creation |
| Charts | Recharts | Dashboard visualizations |
| Validation | Zod | Shared schemas between forms and API |
| Toasts | sonner | Already configured |
| Icons | lucide-react | Already used throughout |

---

## Backend API Surface (28 endpoints)

| # | Method | Path | Purpose |
|---|--------|------|---------|
| 1 | POST | `/auth/register` | Create user account |
| 2 | POST | `/auth/login` | Get JWT token |
| 3 | GET | `/auth/me` | Get current user profile |
| 4 | POST | `/projects` | Create project |
| 5 | GET | `/projects` | List user's projects |
| 6 | GET | `/projects/{id}` | Project detail |
| 7 | POST | `/projects/{id}/members` | Add member (owner only) |
| 8 | GET | `/projects/{id}/members` | List members |
| 9 | POST | `/projects/{id}/documents` | Upload document (owner only) |
| 10 | GET | `/projects/{id}/documents` | List document slots |
| 11 | POST | `/projects/{id}/documents/extract` | Trigger AI extraction (owner only) |
| 12 | GET | `/projects/{id}/extraction` | Get draft extraction |
| 13 | PUT | `/projects/{id}/extraction` | Edit extraction (owner only) |
| 14 | POST | `/projects/{id}/baseline` | Lock baseline (owner only) |
| 15 | GET | `/projects/{id}/baseline` | Get locked baseline |
| 16 | GET | `/projects/{id}/dashboard` | Computed dashboard |
| 17 | POST | `/projects/{id}/reports` | Submit progress report |
| 18 | GET | `/projects/{id}/reports` | List reports |
| 19 | GET | `/projects/{id}/reports/{rid}` | Report detail |
| 20 | POST | `/projects/{id}/reports/{rid}/media` | Attach media |
| 21 | POST | `/projects/{id}/reports/{rid}/analyze` | Trigger risk analysis |
| 22 | GET | `/projects/{id}/risks` | List all risk assessments |
| 23 | GET | `/projects/{id}/risks/latest` | Latest risk per phase |
| 24 | POST | `/projects/{id}/messages` | Send chat message |
| 25 | GET | `/projects/{id}/messages` | Get message history |
| 26 | POST | `/projects/{id}/ai-chat` | Chat with AI assistant |
| 27 | GET | `/projects/{id}/ai-chat/history` | Get AI conversation |
| 28 | GET | `/summary` | Endpoint summary |

---

## Phases

### Phase 1 — Foundation Layer
**What:** Build the invisible infrastructure that every other phase depends on.

**Why first:** Without types, API client, auth context, and React Query hooks, nothing else can connect to the backend. This is the bedrock.

**Deliverables:**
- `src/lib/types.ts` — TypeScript interfaces matching every backend response model (snake_case preserved, then mapped)
- `src/lib/api.ts` — Typed fetch wrapper with JWT injection, error handling, 401 redirect, file upload support
- `src/contexts/AuthContext.tsx` — Auth provider: token persistence, `login()`, `register()`, `logout()`, `user` state
- `src/lib/queries.ts` — React Query hooks for all 28 endpoints: query factories + mutation factories with proper cache invalidation
- `src/lib/store.ts` — Gutted from 1007 lines to ~60 lines (auth context only)
- Remove dead code: `error-capture.ts`, `lovable-error-reporting.ts`, `error-page.ts`

**Design preserved:** Nothing visual changes. All existing components keep working with mock data until their specific phase rewires them.

**Verification:** App boots, login/register still work (now hitting real API), no console errors.

---

### Phase 2 — Authentication Flow
**What:** Wire login and register pages to the real backend. Establish the JWT auth lifecycle.

**Endpoints consumed:**
- `POST /auth/register` → stores token, returns user
- `POST /auth/login` → stores token, returns user
- `GET /auth/me` → validates token on app load

**Deliverables:**
- `src/routes/login.tsx` — Rewired: calls `api.login()`, stores JWT, fetches user profile, redirects to `/projects`
- `src/routes/register.tsx` — Rewired: calls `api.register()`, stores JWT, redirects
- `src/routes/__root.tsx` — Updated: wraps app in `AuthProvider`, validates token on mount via `GET /auth/me`
- `src/components/AppHeader.tsx` — Reads user from auth context (not mock store), logout clears token
- Demo credentials pre-filled: `owner@demo.com` / `pass123`
- Loading spinner during auth check on app boot
- Error toasts on invalid credentials

**Design preserved:** Login page split layout (left branding panel, right form), register card layout, header user badge — all identical to current.

**Verification:** Fresh browser → redirect to login → sign in as owner → JWT stored → header shows user → refresh page → stays logged in.

---

### Phase 3 — Project Management
**What:** Project list, project creation, project detail shell, member management.

**Endpoints consumed:**
- `GET /projects` → list user's projects
- `POST /projects` → create new project
- `GET /projects/{id}` → project detail
- `GET /projects/{id}/members` → list members
- `POST /projects/{id}/members` → add member

**Deliverables:**
- `src/routes/projects.index.tsx` — Rewired: fetches from `GET /projects`, maps `ProjectListItem` to cards, create dialog calls `POST /projects`
- `src/routes/projects.$id.tsx` — Rewired: fetches from `GET /projects/{id}`, fetches baseline status via `GET /projects/{id}/baseline` (200=locked, 404=not), member count from detail response
- `src/features/project/MembersDialog.tsx` — Rewired: `GET /members` for list, `POST /members` for add, shows `name`/`email`/`role` from `MemberListItem`
- Project cards show: `name`, `location`, `budget`, `duration_months`, `role`, `status`
- Baseline badge: green lock if baseline exists, yellow "pending" if not

**Design preserved:** Project card grid, glass-card styling, progress ring (computed from report count or baseline status), empty state, new project dialog — all identical patterns.

**Verification:** Login → see seeded project "Skyline Tower Complex" → click into it → see 6 tabs → Team button shows 2 members → add a member by email.

---

### Phase 4 — Document Management & AI Extraction
**What:** Upload project documents, trigger AI extraction, review extracted baseline, lock baseline.

**Endpoints consumed:**
- `GET /projects/{id}/documents` → list 4 document slots
- `POST /projects/{id}/documents` → upload file (FormData)
- `POST /projects/{id}/documents/extract` → trigger GPT-4o extraction
- `GET /projects/{id}/extraction` → get extraction results
- `PUT /projects/{id}/extraction` → edit extraction fields
- `POST /projects/{id}/baseline` → lock baseline
- `GET /projects/{id}/baseline` → get locked baseline

**Deliverables:**
- `src/features/project/DocumentsTab.tsx` — Rewired:
  - Upload slots: real file upload via `FormData` (not just name tracking)
  - Extraction button: calls `POST /extract`, shows loading spinner during AI call (5-15s)
  - Extraction review: shows `extracted_project_info` (contractor, dates, budget), `wbs_phases` table, `schedule_milestones` list
  - Edit extraction: `PUT /extraction` with modified fields (owner only, pre-lock)
  - Baseline lock: `POST /baseline`, one-way, invalidates dashboard cache
  - GanttStrip component reused for phase visualization
- Real file upload progress indication
- Extraction loading state with animated AI indicator
- Baseline locked state: green badge, immutable extraction display

**Design preserved:** 4 upload slot grid, extraction review section with Gantt + WBS table + milestones, lock baseline CTA — same layout and component patterns.

**Verification:** As owner → upload 4 documents → click "Run AI extraction" → wait → see extracted WBS phases + milestones → review → lock baseline → tab shows "Baseline locked" badge.

---

### Phase 5 — Project Dashboard
**What:** The hero view — computed project intelligence with health score, timeline status, budget status, phase breakdown, risk summary.

**Endpoints consumed:**
- `GET /projects/{id}/dashboard` → full computed dashboard
- `GET /projects/{id}/risks/latest` → risk data per phase (for Gantt coloring)

**Deliverables:**
- `src/features/project/OverviewTab.tsx` — Rewired:
  - Fetches `DashboardResponse` — **all computation is server-side**, no client logic needed
  - Health score ring: `summary.health_score` (0-100)
  - Timeline status card: `summary.timeline_status` ("On Track" / "At Risk" / "Delayed") + `summary.timeline_color`
  - Budget status card: `summary.budget_status` ("Under" / "On Budget" / "Over") + `summary.budget_color`
  - Current phase card: `summary.current_phase.name`, `summary.current_phase.phase_x_of_y`
  - Gantt strip: `phase_breakdown` array → `GanttStrip` component (adapted for backend types)
  - Budget breakdown bars: `budget_breakdown` array → horizontal bars
  - Risk summary panel: `risk_summary` array → phase risk indicators
  - "Plan-only view" banner: `has_reports === false`
  - "No baseline" state: `has_baseline === false`
- `src/components/GanttStrip.tsx` — Updated to accept backend `DashboardPhase[]` type
- Recharts integration: optional health score trend chart if time permits

**Design preserved:** 4 stat cards grid, Gantt phase strip, budget bars with phase labels, risk summary section — all the same visual hierarchy.

**Verification:** Login → open project → Overview tab → see health score (e.g., 62), timeline "Delayed", budget "Over", Foundation phase highlighted in Gantt, risk summary shows Foundation=HIGH.

---

### Phase 6 — Progress Reports
**What:** Submit weekly progress reports, view report history, attach media, see AI risk analysis per report.

**Endpoints consumed:**
- `GET /projects/{id}/reports` → list reports
- `GET /projects/{id}/reports/{rid}` → report detail with media
- `POST /projects/{id}/reports` → submit report (triggers auto risk analysis)
- `POST /projects/{id}/reports/{rid}/media` → upload photo/video

**Deliverables:**
- `src/features/project/ReportsTab.tsx` — Rewired:
  - Reports list: fetches from `GET /reports`, sorted by most recent
  - Report cards: show `wbs_phase_name`, `submitted_by_name`, `period_label`, `reported_percent_complete`, `media_count`
  - Submit form: react-hook-form with Zod validation
    - Phase select (from baseline data)
    - Period label input
    - Completed / Not completed / Reason textareas
    - Percent slider (0-100)
    - File attachment (real upload via `POST /reports/{rid}/media`)
  - After submit: toast shows "Report submitted — AI: {risk_level} risk"
  - Expandable report detail: full text + AI risk analysis card
  - Media thumbnails: `media_thumbnails` from list response
- Form validation: reason required when percent < 60 or "not completed" is filled
- Optimistic update: new report appears in list immediately

**Design preserved:** Report list with expandable cards, submit form with slider, media thumbnail strip, AI risk analysis callout — identical layout.

**Verification:** Login → Reports tab → click "New report" → fill form → submit → see "HIGH risk" toast → report appears in list with risk badge → expand to see AI analysis.

---

### Phase 7 — AI Risk Analysis
**What:** Risk heatmap, variance visualization, risk timeline with cascading impact.

**Endpoints consumed:**
- `GET /projects/{id}/risks` → all risk assessments
- `GET /projects/{id}/risks/latest` → latest risk per phase
- `POST /projects/{id}/reports/{rid}/analyze` → manual re-analysis

**Deliverables:**
- `src/features/project/RisksTab.tsx` — Rewired:
  - Phase risk heatmap: Gantt strip colored by `risk_level` from `GET /risks/latest`
  - Variance bars: `reported_percent` vs `expected_percent` for each phase
  - Risk timeline: all assessments from `GET /risks`, sorted newest first
  - Each risk card shows: phase name, risk level badge, variance delta, consistency flag
  - Recommended action box: highlighted with primary accent
  - Cascading impact section: list of affected downstream phases with `phase_name` + `note`
  - Manual re-analyze button per report (optional, if time permits)
- Risk level colors: low=success/green, medium=warning/amber, high=destructive/red
- Variance visualization: dual-bar (expected vs reported) with color coding

**Design preserved:** Gantt heatmap, variance bars with legend, risk timeline cards with level badges, cascading impact arrows — same visual language.

**Verification:** Login → Risks tab → see Foundation phase with HIGH risk, variance -18pts, cascading impact on Superstructure → recommended action displayed.

---

### Phase 8 — Team Chat
**What:** Real-time team messaging between project members.

**Endpoints consumed:**
- `GET /projects/{id}/messages` → message history
- `POST /projects/{id}/messages` → send message

**Deliverables:**
- `src/features/project/ChatTab.tsx` — Rewired:
  - Message history: `GET /messages` with `limit=50`
  - Send message: `POST /messages` with `{content}`
  - Auto-refresh: `refetchInterval: 5000` for near-real-time feel
  - Sender identification: use `sender_name` from response (no user lookup needed)
  - "Mine" detection: compare `sender_id` with current user ID from auth context
  - Message bubbles: own = primary color (right-aligned), others = surface color (left-aligned)
  - Sender avatar: first letter of `sender_name`
  - Timestamp: format `created_at` as time string
  - Auto-scroll to bottom on new messages
  - Empty state: "No messages yet. Say hello."
- Optimistic update: sent message appears immediately while API call completes

**Design preserved:** Chat bubble layout, avatar circles, message input bar, auto-scroll — identical UX.

**Verification:** Login → Chat tab → see seeded messages → type and send → message appears → switch to contributor login → see messages from both users.

---

### Phase 9 — AI Assistant
**What:** ChatGPT-like assistant grounded in real project data (baseline, reports, risks).

**Endpoints consumed:**
- `GET /projects/{id}/ai-chat/history` → conversation history
- `POST /projects/{id}/ai-chat` → send question, get AI response

**Deliverables:**
- `src/features/project/AssistantTab.tsx` — Rewired:
  - Load history: `GET /ai-chat/history` → renders all messages
  - Send question: `POST /ai-chat` → returns `AiChatResponse` with `user_message` + `assistant_message`
  - Append both messages to React Query cache
  - Thinking indicator: animated dots during API call
  - Suggestion chips: "Is my project on schedule?", "What's my biggest risk?", "What should I do next?", "How is the budget tracking?"
  - Message rendering: markdown-like parsing for **bold**, *italic*, risk level badges
  - AI responses cite real data: phase names, risk levels, variance numbers, recommended actions
  - Conversation persists across page navigations (server-side)

**Design preserved:** Chat interface with bot/user avatars, suggestion chips, thinking animation, markdown rendering — same polished UI.

**Verification:** Login → AI Assistant tab → ask "Is my project on schedule?" → get real answer citing Foundation phase, 18% variance, steel delivery delay → follow up "What should I do?" → get specific recommendation.

---

### Phase 10 — Polish & Demo Readiness
**What:** Loading states, error handling, edge cases, demo flow rehearsal.

**Deliverables:**
- Loading skeletons for every data-fetching view (dashboard, reports, risks, chat)
- Error boundaries with retry buttons
- Empty states for every tab (no baseline, no reports, no risks, no messages)
- 401 auto-redirect to login (already in api.ts)
- Responsive design check: mobile, tablet, desktop
- Keyboard navigation: tab through forms, enter to submit
- Demo flow script:
  1. Login as `owner@demo.com`
  2. See "Skyline Tower Complex" in project list
  3. Open project → Overview tab (see dashboard)
  4. Documents tab (see uploaded docs + extraction)
  5. Reports tab (see 4 seeded reports)
  6. Risks tab (see risk heatmap + timeline)
  7. Chat tab (see 6 seeded messages)
  8. AI Assistant tab (ask questions, get grounded answers)
  9. Switch to `site@demo.com` → contributor view
- Performance: React Query stale times tuned for demo (30s for dashboard, 10s for reports)
- Console clean: no warnings, no errors

---

## File Change Summary

### Files to Create
| File | Purpose |
|------|---------|
| `src/lib/types.ts` | Backend response TypeScript interfaces |
| `src/lib/api.ts` | Typed HTTP client with JWT auth |
| `src/lib/queries.ts` | React Query hook factories |
| `src/contexts/AuthContext.tsx` | Auth provider + hook |

### Files to Rewrite (complete replacement)
| File | Change |
|------|--------|
| `src/lib/store.ts` | 1007 lines → ~60 lines (auth only) |
| `src/routes/login.tsx` | Mock login → API login |
| `src/routes/register.tsx` | Mock register → API register |
| `src/routes/__root.tsx` | Add AuthProvider wrapper |
| `src/routes/projects.index.tsx` | Mock data → `useProjects()` query |
| `src/routes/projects.$id.tsx` | Mock data → `useProject()` + `useBaseline()` queries |
| `src/components/AppHeader.tsx` | Mock store → auth context |
| `src/features/project/OverviewTab.tsx` | Client compute → `useDashboard()` query |
| `src/features/project/DocumentsTab.tsx` | Mock upload → real `FormData` upload |
| `src/features/project/ReportsTab.tsx` | Mock submit → `useSubmitReport()` mutation |
| `src/features/project/RisksTab.tsx` | Mock data → `useRisks()` query |
| `src/features/project/ChatTab.tsx` | Mock data → `useMessages()` + polling |
| `src/features/project/AssistantTab.tsx` | Mock data → `useAiChat()` mutation |
| `src/features/project/MembersDialog.tsx` | Mock data → `useMembers()` query |

### Files to Update (minor changes)
| File | Change |
|------|--------|
| `src/components/GanttStrip.tsx` | Accept backend types instead of mock types |
| `src/main.tsx` | Wrap with QueryClientProvider (already done) |

### Files to Delete
| File | Reason |
|------|--------|
| `src/lib/error-capture.ts` | Lovable error reporting, not needed |
| `src/lib/lovable-error-reporting.ts` | Lovable error reporting, not needed |
| `src/lib/error-page.ts` | Lovable error reporting, not needed |

### Files Unchanged
| File | Reason |
|------|--------|
| `src/styles.css` | Theme is perfect as-is |
| `src/components/ui/*` | shadcn components stay |
| `src/hooks/use-mobile.tsx` | Utility, keep |
| `src/lib/utils.ts` | `cn()` utility, keep |
| `vite.config.ts` | Config, keep |
| `tsconfig.json` | Config, keep |
| `index.html` | Entry, keep |

---

## Mock → Backend Field Mapping Reference

| Mock (camelCase) | Backend (snake_case) | Notes |
|-------------------|----------------------|-------|
| `project.ownerId` | `project.owner_id` | |
| `project.durationMonths` | `project.duration_months` | |
| `project.baselineLocked` | Check `GET /baseline` (200 vs 404) | Not a field — separate endpoint |
| `project.status: "at_risk"` | `project.status: "active"` | Backend uses simpler status |
| `doc.name` | `doc.file_name` | |
| `doc.size` | `doc.file_size` | |
| `doc.extractionStatus` | `doc.extraction_status` | Values: pending/done/error |
| `risk.cascadingImpact[].phaseId` | `risk.cascading_impact[].phase_id` | |
| `risk.cascadingImpact[].note` | `risk.cascading_impact[].phase_name` + `.note` | Extra field |
| `chat.senderId` → lookup users | `msg.sender_name` | Backend includes name inline |
| `computeDashboard()` (100 lines) | `GET /dashboard` | Server does all computation |
| `selectLatestRiskPerPhase()` | `GET /risks/latest` | Server provides this directly |

---

## Consistency Rules

1. **All API calls go through `src/lib/api.ts`** — no raw fetch anywhere else
2. **All server state via React Query** — no `useState` for fetched data
3. **Auth state via `AuthContext` only** — token, user, login/logout/register
4. **snake_case in transit, camelCase in components** — map at the hook boundary
5. **Error handling:** all API errors → `toast.error()` via sonner
6. **Loading states:** all data views show skeleton/spinner during fetch
7. **Empty states:** every list view has a meaningful empty state message
8. **Design tokens:** use existing CSS variables (`--color-primary`, `--color-success`, etc.)
9. **Font hierarchy:** `font-display` for headings, `font-sans` for body, `font-mono` for data
10. **Glass cards:** all content panels use the `glass-card` utility class
