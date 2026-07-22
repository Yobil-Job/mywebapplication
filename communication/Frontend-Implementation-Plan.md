# Sitesense Frontend — Complete Implementation Plan

## Current State Summary

### Backend (DONE)
- 28 API endpoints across 8 modules (auth, projects, documents, extraction, baseline, dashboard, reports, risk, chat)
- JWT auth, SQLite dev, AI integration (gpt-4o via GitHub Models)
- All endpoints verified: 20/20 health check, 36/36 demo flow

### Frontend (Current)
The frontend is a **fully mock SPA** using `src/lib/store.ts` — a client-side store with localStorage persistence. No backend calls exist. All data is seed data, all actions are local state mutations.

**Tech stack already installed (all unused or underused):**
- React 19 + Vite 8 + TypeScript
- TanStack Router (file-based routing, 6 routes exist)
- TanStack React Query (installed, NOT wired up — the mock store uses `useSyncExternalStore`)
- Tailwind CSS 4 with a custom dark blueprint/amber construction theme
- shadcn/ui full component suite (dialog, tabs, select, slider, badge, input, button, textarea, etc.)
- Recharts (installed, unused)
- Zod + react-hook-form (installed, unused)
- sonner toasts, lucide-react icons

**Existing pages:** login, register, projects list, project detail (6 tabs: overview, documents, reports, risks, chat, assistant)

**The ENTIRE store (`src/lib/store.ts`, 1007 lines) must be replaced with real API calls.**

---

## Architecture Overview

```
src/
  lib/
    api.ts              ← NEW: Fetch wrapper with JWT auth, base URL, error handling
    types.ts            ← NEW: TypeScript types matching backend OpenAPI schemas
    store.ts            ← REWRITE: Auth-only state (current user, token) via React Context
    queries.ts          ← NEW: All React Query hooks (one per endpoint)
    utils.ts            ← KEEP: existing cn() utility
  features/
    auth/
      LoginPage.tsx     ← REWRITE: Call POST /auth/login, store JWT
      RegisterPage.tsx  ← REWRITE: Call POST /auth/register, store JWT
    project/
      OverviewTab.tsx   ← REWRITE: Fetch from GET /dashboard
      DocumentsTab.tsx  ← REWRITE: Fetch/upload via documents + extraction endpoints
      ReportsTab.tsx    ← REWRITE: Fetch/submit via reports endpoints
      RisksTab.tsx      ← REWRITE: Fetch from risk endpoints
      ChatTab.tsx       ← REWRITE: Fetch/send via messages endpoints
      AssistantTab.tsx  ← REWRITE: Fetch/send via AI chat endpoints
      MembersDialog.tsx ← REWRITE: Fetch/add via members endpoints
  components/
    AppHeader.tsx       ← REWRITE: Read from auth context instead of mock store
    GanttStrip.tsx      ← MINOR UPDATE: Accept backend types instead of mock types
    LoadingSpinner.tsx  ← NEW: Reusable loading state
    ErrorBoundary.tsx   ← NEW: API error display
  routes/
    __root.tsx          ← UPDATE: Wrap with AuthProvider
    index.tsx           ← KEEP: redirect logic
    login.tsx           ← REDIRECT to features/auth/
    register.tsx        ← REDIRECT to features/auth/
    projects.index.tsx  ← REWRITE: Fetch from GET /projects
    projects.$id.tsx    ← REWRITE: Fetch project detail + route tabs
```

---

## Phase 1: Foundation Layer

### Step 1.1 — TypeScript Types (`src/lib/types.ts`)

Create types that exactly match the backend's Pydantic response models. Every field name, every type must match the JSON the backend returns.

```ts
// Auth
export interface UserResponse { id: string; name: string; email: string; role: "owner"|"contributor"; created_at: string; }
export interface LoginResponse { access_token: string; token_type: string; user: UserResponse; }

// Projects
export interface ProjectResponse { id: string; owner_id: string; name: string; location: string|null; budget: number|null; duration_months: number|null; status: string; created_at: string; }
export interface ProjectListItem extends ProjectResponse { role: string; }
export interface ProjectDetail extends ProjectResponse { current_user_role: string; member_count: number; }
export interface MemberListItem { id: string; user_id: string; name: string; email: string; role: string; joined_at: string; }

// Documents
export interface DocumentResponse { id: string|null; type: string; file_name: string|null; file_size: number|null; extraction_status: string|null; extraction_error: string|null; uploaded_by: string|null; created_at: string|null; }

// Extraction
export interface ExtractionData { id: string; project_id: string; extracted_project_info: Record<string,any>; wbs_phases: WbsPhase[]; schedule_milestones: ScheduleMilestone[]; raw_ai_output: string|null; created_at: string; }

// Baseline
export interface BaselineData { id: string; project_id: string; locked_by: string; locked_at: string; wbs_phases: WbsPhase[]; schedule_milestones: ScheduleMilestone[]; }

// WBS
export interface WbsPhase { id: string; project_id: string; name: string; order_index: number; planned_duration_weeks: number; planned_budget: number; planned_start_offset_weeks: number; }
export interface ScheduleMilestone { id: string; wbs_phase_id: string; title: string; period_type: string; period_label: string; expected_percent_complete: number; }

// Dashboard
export interface DashboardResponse { project_id: string; project_name: string; has_baseline: boolean; has_reports: boolean; project_info: Record<string,any>; summary: DashboardSummary; phase_breakdown: DashboardPhase[]; budget_breakdown: DashboardBudgetItem[]; risk_summary: RiskSummaryItem[]; total_planned_budget: number; computed_at: string; }

// Reports
export interface ReportListItem { id: string; project_id: string; wbs_phase_id: string; wbs_phase_name: string; submitted_by: string; submitted_by_name: string; period_label: string; completed_text: string; not_completed_text: string; reason_text: string; reported_percent_complete: number; submitted_at: string; media_count: number; media_thumbnails: string[]; }
export interface ReportDetail extends ReportListItem { media: ReportMedia[]; }

// Risks
export interface RiskAssessmentResponse { id: string|null; report_id: string|null; project_id: string; wbs_phase_id: string; wbs_phase_name: string; expected_percent: number|null; reported_percent: number|null; variance: number|null; consistency_flag: string|null; consistency_note: string|null; risk_level: string|null; risk_reason: string|null; recommended_action: string|null; cascading_impact: {phase_id:string;phase_name:string;note:string}[]|null; created_at: string|null; }

// Chat
export interface MessageResponse { id: string; project_id: string; sender_id: string; sender_name: string; sender_type: string; content: string; created_at: string; }
export interface AiChatMessage { id: string; role: string; content: string; created_at: string; }
export interface AiChatResponse { conversation_id: string; user_message: AiChatMessage; assistant_message: AiChatMessage; }
export interface AiConversationHistory { conversation_id: string; messages: AiChatMessage[]; }
```

**Key difference from mock:** All fields use `snake_case` (matching Python/Pydantic), not `camelCase`.

### Step 1.2 — API Client (`src/lib/api.ts`)

A thin fetch wrapper that:
- Reads JWT from localStorage
- Sets `Authorization: Bearer <token>` header
- Sets `Content-Type: application/json` (except file uploads)
- Handles 401 → redirect to login
- Returns typed responses
- Handles file upload via `FormData`

```ts
const BASE = "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(public status: number, public detail: string) { super(detail); }
}

async function request<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem("sitesense_token");
  const headers: Record<string,string> = { ...opts.headers as Record<string,string> };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (opts.body && !(opts.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`${BASE}${path}`, { ...opts, headers });
  if (res.status === 401 || res.status === 403) {
    localStorage.removeItem("sitesense_token");
    window.location.href = "/login";
    throw new ApiError(res.status, "Unauthorized");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new ApiError(res.status, body.detail || "Request failed");
  }
  return res.json();
}

export const api = {
  // Auth
  register: (data: {name:string;email:string;password:string;role:string}) => request<LoginResponse>("/auth/register", { method:"POST", body: JSON.stringify(data) }),
  login: (data: {email:string;password:string}) => request<LoginResponse>("/auth/login", { method:"POST", body: JSON.stringify(data) }),
  me: () => request<UserResponse>("/auth/me"),

  // Projects
  listProjects: () => request<ProjectListItem[]>("/projects"),
  createProject: (data: {name:string;location?:string;budget?:number;duration_months?:number}) => request<ProjectResponse>("/projects", { method:"POST", body: JSON.stringify(data) }),
  getProject: (id: string) => request<ProjectDetail>(`/projects/${id}`),
  listMembers: (pid: string) => request<MemberListItem[]>(`/projects/${pid}/members`),
  addMember: (pid: string, email: string, role: string) => request<MemberListItem>(`/projects/${pid}/members`, { method:"POST", body: JSON.stringify({email, role}) }),

  // Documents
  listDocuments: (pid: string) => request<DocumentResponse[]>(`/projects/${pid}/documents`),
  uploadDocument: (pid: string, type: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("type", type);
    return request<DocumentResponse>(`/projects/${pid}/documents`, { method:"POST", body: fd });
  },

  // Extraction
  runExtraction: (pid: string) => request<any>(`/projects/${pid}/documents/extract`, { method:"POST" }),
  getExtraction: (pid: string) => request<ExtractionData>(`/projects/${pid}/extraction`),
  updateExtraction: (pid: string, data: any) => request<any>(`/projects/${pid}/extraction`, { method:"PUT", body: JSON.stringify(data) }),

  // Baseline
  lockBaseline: (pid: string) => request<any>(`/projects/${pid}/baseline`, { method:"POST" }),
  getBaseline: (pid: string) => request<BaselineData>(`/projects/${pid}/baseline`),

  // Dashboard
  getDashboard: (pid: string) => request<DashboardResponse>(`/projects/${pid}/dashboard`),

  // Reports
  listReports: (pid: string) => request<ReportListItem[]>(`/projects/${pid}/reports`),
  getReport: (pid: string, rid: string) => request<ReportDetail>(`/projects/${pid}/reports/${rid}`),
  submitReport: (pid: string, data: any) => request<ReportDetail>(`/projects/${pid}/reports`, { method:"POST", body: JSON.stringify(data) }),
  uploadMedia: (pid: string, rid: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<any>(`/projects/${pid}/reports/${rid}/media`, { method:"POST", body: fd });
  },

  // Risks
  listRisks: (pid: string) => request<RiskAssessmentResponse[]>(`/projects/${pid}/risks`),
  getLatestRisks: (pid: string) => request<RiskAssessmentResponse[]>(`/projects/${pid}/risks/latest`),

  // Chat
  listMessages: (pid: string, limit=50, offset=0) => request<MessageResponse[]>(`/projects/${pid}/messages?limit=${limit}&offset=${offset}`),
  sendMessage: (pid: string, content: string) => request<MessageResponse>(`/projects/${pid}/messages`, { method:"POST", body: JSON.stringify({content}) }),

  // AI Assistant
  aiChat: (pid: string, message: string) => request<AiChatResponse>(`/projects/${pid}/ai-chat`, { method:"POST", body: JSON.stringify({message}) }),
  getAiHistory: (pid: string) => request<AiConversationHistory>(`/projects/${pid}/ai-chat/history`),
};
```

### Step 1.3 — Auth Store (Rewrite `src/lib/store.ts`)

Replace the 1000-line mock store with a thin auth-only context:

```ts
// AuthProvider wraps the app, provides: { user, token, login, register, logout, isLoading }
// Token stored in localStorage as "sitesense_token"
// User fetched from GET /auth/me on mount (if token exists)
// All other data comes from React Query hooks, NOT from this store
```

**The old store's `AppState`, `makeSeed()`, all mock actions, all selectors — all deleted.**

### Step 1.4 — React Query Hooks (`src/lib/queries.ts`)

One hook per endpoint. All use the api client. Examples:

```ts
// Projects
useProjects() → queryKey: ["projects"], queryFn: api.listProjects
useProject(id) → queryKey: ["project", id], queryFn: () => api.getProject(id)
useCreateProject() → mutation → invalidates ["projects"]

// Dashboard
useDashboard(pid) → queryKey: ["dashboard", pid], queryFn: () => api.getDashboard(pid), staleTime: 30s

// Reports
useReports(pid) → queryKey: ["reports", pid]
useSubmitReport(pid) → mutation → invalidates ["reports", "dashboard", "risks"]

// Risks
useRisks(pid) → queryKey: ["risks", pid]
useLatestRisks(pid) → queryKey: ["risks-latest", pid]

// Chat
useMessages(pid) → queryKey: ["messages", pid], refetchInterval: 5s (for real-time feel)
useSendMessage(pid) → mutation → invalidates ["messages"]

// AI
useAiHistory(pid) → queryKey: ["ai", pid]
useAiChat(pid) → mutation → appends to ["ai", pid] cache

// Documents
useDocuments(pid) → queryKey: ["documents", pid]
useUploadDocument(pid) → mutation → invalidates ["documents"]

// Baseline / Extraction
useExtraction(pid) → queryKey: ["extraction", pid]
useBaseline(pid) → queryKey: ["baseline", pid]
useLockBaseline(pid) → mutation → invalidates ["baseline", "dashboard", "extraction"]
```

---

## Phase 2: Auth Pages (login + register)

### Step 2.1 — Login Page
- Replace `actions.login(email, password)` with `api.login({email, password})`
- Store `access_token` in localStorage
- Store `user` in auth context
- Default demo credentials: `owner@demo.com` / `pass123`
- Loading state during API call
- Error toast on failure

### Step 2.2 — Register Page
- Replace `actions.register(...)` with `api.register({name, email, password, role})`
- Same token/user storage as login

### Step 2.3 — Root Route Auth Check
- On mount, if token exists → call `api.me()` to validate and load user
- If 401 → clear token, redirect to login
- If valid → populate auth context

---

## Phase 3: Project List Page

### Step 3.1 — Projects List
- Replace `useStore(selectUserProjects)` with `useProjects()` React Query hook
- Map backend `ProjectListItem` → card (adapt field names: `budget` → display, `duration_months`, `role`)
- "New project" dialog → call `useCreateProject()` mutation
- Status badge: backend returns `"active"` → display "Active" (not mock's "in_progress"/"at_risk")
- Remove mock's `baselineLocked` from card — it's not in the list response
- Show `role` badge on each card

---

## Phase 4: Project Detail Shell

### Step 4.1 — Project Detail Header
- Replace `useStore(s => s.projects.find(...))` with `useProject(id)` React Query hook
- Adapt field names: `owner_id`, `duration_months`, `created_at`
- Baseline badge: check via `useBaseline(id)` — if 200 → locked, if 404 → not locked
- Members button → `useMembers(id)` + `useAddMember(id)` mutation

---

## Phase 5: Overview/Dashboard Tab

### Step 5.1 — Dashboard
- Replace `computeDashboard(s, projectId)` with `useDashboard(pid)` React Query hook
- The backend returns the FULL computed dashboard — health_score, timeline_status, budget_status, phase_breakdown, budget_breakdown, risk_summary
- **No client-side computation needed** — the backend does all of it
- Map backend response directly to existing HealthCard, StatusCard, CurrentPhaseCard, GanttStrip, budget bars
- GanttStrip: adapt `phase_breakdown` items (snake_case → component props)
- Risk summary: use `risk_summary` array from dashboard response
- The "Plan-only view" banner → check `has_reports` boolean from dashboard

### Step 5.2 — Adapt GanttStrip
- Change props from `WbsPhase[]` (mock) to backend `DashboardPhase[]`
- Map `planned_start_offset_weeks`, `planned_duration_weeks`, `order_index`
- Risk colors: use `risk_summary` from dashboard to map phase → risk_level

---

## Phase 6: Documents Tab

### Step 6.1 — Document Upload Slots
- Replace `useStore(s => s.documents.filter(...))` with `useDocuments(pid)` React Query hook
- Upload: `useUploadDocument(pid)` mutation with `FormData` (real file upload!)
- Backend returns `DocumentResponse` with `type`, `file_name`, `file_size`, `extraction_status`
- Map backend types: `"contract"`, `"schedule"`, `"boq"`, `"budget"` — same as mock
- File size display: backend returns bytes, mock had bytes too
- Extraction status: backend uses `"pending"`, `"done"`, `"error"` vs mock's `"pending"`, `"processing"`, `"done"`, `"failed"`

### Step 6.2 — AI Extraction
- Replace `actions.runExtraction(projectId)` with `useRunExtraction(pid)` mutation
- Backend: `POST /projects/{id}/documents/extract` → returns full extraction object
- Show loading spinner during extraction (real AI call, may take 5-15 seconds)
- After extraction: fetch via `useExtraction(pid)` to get results
- Display: `extracted_project_info`, `wbs_phases`, `schedule_milestones`

### Step 6.3 — Baseline Lock
- Replace `actions.lockBaseline(projectId)` with `useLockBaseline(pid)` mutation
- Backend: `POST /projects/{id}/baseline` → one-way operation
- After lock: invalidate `["baseline", pid]`, `["dashboard", pid]`
- Show locked state: `useBaseline(pid)` returns 200 if locked, 404 if not

---

## Phase 7: Reports Tab

### Step 7.1 — Reports List
- Replace `useStore(s => s.reports.filter(...))` with `useReports(pid)` React Query hook
- Backend `ReportListItem` has: `wbs_phase_name`, `submitted_by_name`, `media_count`, `media_thumbnails`
- Expand to detail: `useReport(pid, rid)` for full report with media

### Step 7.2 — Submit Report Form
- Replace `actions.submitReport(...)` with `useSubmitReport(pid)` mutation
- Backend: `POST /projects/{id}/reports` → returns `ReportDetail`
- Auto-risk-analysis happens server-side after submission
- After submit: invalidate `["reports", pid]`, `["dashboard", pid]`, `["risks", pid]`
- Media upload: use `useUploadMedia(pid, rid)` mutation per file (real upload)

### Step 7.3 — Risk Integration in Report Cards
- Report card risk badge → fetch from `useLatestRisks(pid)` or inline in report detail
- Backend's `ReportListItem` doesn't include risk inline — need to cross-reference with risks list

---

## Phase 8: Risks Tab

### Step 8.1 — Risk Data
- Replace `useStore(s => s.risks.filter(...))` with `useRisks(pid)` React Query hook
- Backend `RiskAssessmentResponse` has: `wbs_phase_name`, `cascading_impact` (list of objects with `phase_id`, `phase_name`, `note`)
- Risk timeline: same pattern, adapt field names

### Step 8.2 — Phase Risk Heatmap
- GanttStrip with risk colors from `useLatestRisks(pid)`
- Variance bars: `reported_percent` vs `expected_percent` from risk data
- Legend: same as current

---

## Phase 9: Team Chat Tab

### Step 9.1 — Chat Messages
- Replace `useStore(s => s.messages.filter(...))` with `useMessages(pid)` React Query hook
- Backend `MessageResponse` has: `sender_name`, `sender_type`, `created_at`
- Send: `useSendMessage(pid)` mutation → invalidates `["messages", pid]`
- Auto-refresh: `refetchInterval: 5000` for real-time feel
- Sender lookup: use `sender_name` directly from response (no need to look up users array)
- Distinguish "mine" by comparing `sender_id` with current user ID

---

## Phase 10: AI Assistant Tab

### Step 10.1 — AI Chat
- Replace `useStore(s => s.aiMessages.filter(...))` with `useAiHistory(pid)` for initial load
- Send: `useAiChat(pid)` mutation → returns `AiChatResponse` with `user_message` + `assistant_message`
- Append both messages to the React Query cache optimistically
- Suggestion chips: same 4 presets
- Thinking state: true during mutation `isPending`
- Message bubbles: use `role` from `AiChatMessage` to render user vs assistant
- Bold/italic/risk highlighting: same markdown parsing logic

---

## Phase 11: Polish & Demo Readiness

### Step 11.1 — Loading States
- Skeleton loaders for dashboard, reports list, risk list
- Spinner for extraction, baseline lock, report submission
- `isFetching` overlay for initial page loads

### Step 11.2 — Error Handling
- Toast notifications for all API errors (already using sonner)
- Empty states: "No reports yet", "No risk data", "No messages" — same as current
- 401 → redirect to login (handled in api.ts)

### Step 11.3 — Optimistic Updates
- Send message → immediately show in chat while API call in flight
- Submit report → show report card while API call completes
- Add member → show in member list immediately

### Step 11.4 — Demo Flow Polish
- Login as `owner@demo.com` / `pass123` → pre-populated project with data
- Walk through: Overview → Documents → Reports → Risks → Chat → AI Assistant
- Every tab should have rich data from the backend
- AI assistant should give real, grounded answers
- Risk analysis should show real variance calculations

---

## Implementation Order (Build Order)

| Phase | What | Files Changed | Estimated Complexity |
|-------|------|---------------|---------------------|
| **P1** | Foundation (types, API client, auth store, query hooks) | `lib/types.ts`, `lib/api.ts`, `lib/store.ts`, `lib/queries.ts` | High — foundation for everything |
| **P2** | Auth pages (login, register) | `routes/login.tsx`, `routes/register.tsx` | Low — straightforward API calls |
| **P3** | Project list page | `routes/projects.index.tsx` | Medium — adapt types, create project dialog |
| **P4** | Project detail shell + header | `routes/projects.$id.tsx` | Medium — baseline badge, members |
| **P5** | Dashboard/Overview tab | `features/project/OverviewTab.tsx` | Medium — map backend dashboard to cards |
| **P6** | Documents tab (upload, extract, baseline) | `features/project/DocumentsTab.tsx` | High — file uploads, extraction flow |
| **P7** | Reports tab (list, submit, media) | `features/project/ReportsTab.tsx` | Medium — form + real file upload |
| **P8** | Risks tab | `features/project/RisksTab.tsx` | Low — mostly data display |
| **P9** | Team chat tab | `features/project/ChatTab.tsx` | Low — simple CRUD |
| **P10** | AI assistant tab | `features/project/AssistantTab.tsx` | Medium — history + mutation |
| **P11** | Members dialog | `features/project/MembersDialog.tsx` | Low — add member API call |
| **P12** | Polish (loading, errors, optimistic) | All files | Medium — cross-cutting concerns |

---

## Key Mock → Backend Field Mappings

| Mock Field | Backend Field | Notes |
|------------|---------------|-------|
| `project.baselineLocked` | `GET /baseline` returns 200 or 404 | Check via separate API call |
| `project.status: "at_risk"` | `project.status: "active"` | Backend doesn't compute status client-side |
| `project.durationMonths` | `project.duration_months` | snake_case |
| `doc.name` | `doc.file_name` | Different field name |
| `doc.extractionStatus: "processing"` | `doc.extraction_status: "pending"` | Different enum values |
| `risk.cascadingImpact[].phaseId` | `risk.cascading_impact[].phase_id` | snake_case + different structure |
| `risk.cascadingImpact[].note` | `risk.cascading_impact[].phase_name` + `.note` | Extra field from backend |
| `chat.senderId` → lookup users | `msg.sender_name` | Backend includes name inline |
| `aiMessages[].projectId` | `AiConversationHistory.messages[]` | No project_id on individual messages |
| `computeDashboard()` client-side | `GET /dashboard` server-side | **Eliminates 100+ lines of client logic** |
| `selectLatestRiskPerPhase()` | `GET /risks/latest` | Server provides this directly |

---

## Files to Delete

- `src/lib/store.ts` → Replace entirely (keep only auth portion)
- `src/lib/error-capture.ts` → Remove Lovable error reporting (not needed)
- `src/lib/lovable-error-reporting.ts` → Remove
- `src/lib/error-page.ts` → Remove

## Files to Create

- `src/lib/types.ts` — Backend response types
- `src/lib/api.ts` — Fetch wrapper
- `src/lib/queries.ts` — React Query hooks
- `src/contexts/AuthContext.tsx` — Auth provider

## Files to Rewrite (same path, complete replacement)

- `src/lib/store.ts` → Auth-only context
- `src/routes/login.tsx` → API-backed login
- `src/routes/register.tsx` → API-backed register
- `src/routes/projects.index.tsx` → API-backed project list
- `src/routes/projects.$id.tsx` → API-backed project detail
- `src/features/project/OverviewTab.tsx` → Dashboard API
- `src/features/project/DocumentsTab.tsx` → Documents API + real uploads
- `src/features/project/ReportsTab.tsx` → Reports API
- `src/features/project/RisksTab.tsx` → Risks API
- `src/features/project/ChatTab.tsx` → Messages API
- `src/features/project/AssistantTab.tsx` → AI Chat API
- `src/features/project/MembersDialog.tsx` → Members API
- `src/components/AppHeader.tsx` → Auth context

## Files to Keep Unchanged

- `src/main.tsx` — Entry point (minor update for AuthProvider)
- `src/router.tsx` — Router setup
- `src/styles.css` — Theme (already beautiful)
- `src/components/GanttStrip.tsx` — Minor prop type changes only
- `src/hooks/use-mobile.tsx` — Keep
- `src/lib/utils.ts` — Keep cn()
- All `src/components/ui/*` — Keep shadcn components
- `index.html` — Keep
- `vite.config.ts` — Keep (may add proxy)
- `tailwind.config.*` — Keep
- `tsconfig.json` — Keep
