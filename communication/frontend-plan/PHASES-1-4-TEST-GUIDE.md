# Phases 1-4 Test Guide

## How to Run

### 1. Start Backend (if not running)
```powershell
cd "C:\Users\Eyobw\OneDrive\Desktop\construction\backend"
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
python -m alembic upgrade head
python seed_demo.py
python -m uvicorn app.main:app --reload --port 8000
```

### 2. Start Frontend
```powershell
cd "C:\Users\Eyobw\OneDrive\Desktop\construction\Frontend\plan-whisperer-65-main"
npm run dev
```

### 3. Open Browser
Go to `http://localhost:5174`

---

## Test Checklist

### Phase 1 -- Foundation Layer
- [ ] No import errors in console
- [ ] `src/lib/types.ts` exists with all interfaces
- [ ] `src/lib/api.ts` exists with all endpoint functions
- [ ] `src/lib/auth-context.tsx` exists with AuthProvider
- [ ] `src/lib/queries.ts` exists with React Query hooks
- [ ] `src/lib/store.ts` is deleted (no old mock data)
- [ ] Dead files deleted: `error-capture.ts`, `error-page.ts`, `lovable-error-reporting.ts`, `router.tsx`, `server.ts`, `start.ts`
- [ ] Vite config uses port 5174

### Phase 2 -- Auth Flow
- [ ] **Login page loads** at `http://localhost:5174/login`
- [ ] Split-panel layout visible (left: hero text, right: form)
- [ ] Default credentials: `owner@demo.com` / `pass123`
- [ ] Click "Sign in" -> loading spinner -> redirects to `/projects`
- [ ] **Register page** at `/register` -- form with name, email, password, role
- [ ] Register a new user -> auto-login -> redirects to `/projects`
- [ ] **AppHeader** shows user name, role badge, logout button
- [ ] Logout -> redirects to `/login`
- [ ] Try accessing `/projects` while logged out -> redirects to `/login`
- [ ] Token persists on page refresh (stay logged in)

### Phase 3 -- Projects
- [ ] **Project list** shows all projects for the logged-in user
- [ ] Project cards show: name, location, status badge, role badge, budget, duration
- [ ] Click a project card -> navigates to `/projects/$id`
- [ ] **"New project" button** visible for owners only
- [ ] Create a new project -> form with name, location, budget, duration
- [ ] After creation -> redirects to the new project detail page
- [ ] **Project detail page** shows: name, location, budget, duration, baseline badge
- [ ] 6 tabs visible: Overview, Documents, Reports, Risks, Chat, AI Assistant
- [ ] **MembersDialog** opens when clicking "Team" button
- [ ] Members list shows existing members with role badges
- [ ] Add a member by email -> member appears in list
- [ ] "All projects" back button returns to project list

### Phase 4 -- Documents & Extraction
- [ ] **Documents tab** shows 4 upload slots: Contract, Schedule, BOQ, Budget
- [ ] Each slot shows "Upload" button when empty
- [ ] Upload a file -> slot shows filename, size, extraction status badge
- [ ] Upload all 4 documents -> "Run AI extraction" button appears
- [ ] Click "Run AI extraction" -> loading spinner -> extraction results appear
- [ ] **Extraction review** shows: contractor, dates, budget (editable fields)
- [ ] WBS Gantt chart shows all phases as horizontal bars
- [ ] WBS table shows: phase name, duration, budget, start week
- [ ] Schedule milestones listed with expected percentages
- [ ] **Lock Baseline** button visible when extraction exists
- [ ] Click "Lock baseline" -> confirmation -> baseline locked
- [ ] After lock: fields become read-only, badge changes to "Baseline locked"
- [ ] Navigate to Overview tab -> dashboard loads with real data

---

## What Each Phase Files

### Phase 1 Files Created
| File | Lines | Purpose |
|------|-------|---------|
| `src/lib/types.ts` | ~200 | All TypeScript interfaces matching backend schemas |
| `src/lib/api.ts` | ~230 | Typed API client for all 28 endpoints |
| `src/lib/auth-context.tsx` | ~60 | React Context for auth state + login/register/logout |
| `src/lib/queries.ts` | ~200 | React Query hooks for all data fetching + mutations |

### Phase 1 Files Deleted
| File | Reason |
|------|--------|
| `src/lib/store.ts` | 1007 lines of mock data -- replaced by real API |
| `src/lib/error-capture.ts` | SSR-only, not needed for SPA |
| `src/lib/error-page.ts` | SSR-only, not needed for SPA |
| `src/lib/lovable-error-reporting.ts` | Lovable platform, not needed |
| `src/router.tsx` | Server-side router factory -- SPA uses main.tsx |
| `src/server.ts` | SSR server wrapper -- not needed for SPA |
| `src/start.ts` | TanStack Start instance -- not needed for SPA |

### Phase 2 Files Modified
| File | Change |
|------|--------|
| `src/main.tsx` | Added AuthProvider wrapper, QueryClient defaults |
| `src/routes/__root.tsx` | Removed Lovable error reporting, simplified |
| `src/routes/index.tsx` | Uses `getToken()` instead of `getState()` |
| `src/routes/login.tsx` | Uses `useAuth().login` instead of `actions.login` |
| `src/routes/register.tsx` | Uses `useAuth().register` instead of `actions.register` |
| `src/components/AppHeader.tsx` | Uses `useAuth()` instead of store selectors |

### Phase 3 Files Modified
| File | Change |
|------|--------|
| `src/routes/projects.index.tsx` | Uses `useProjects()`, `useCreateProject()` |
| `src/routes/projects.$id.tsx` | Uses `useProject()`, `useExtraction()`, `useBaseline()` |
| `src/features/project/MembersDialog.tsx` | Uses `useMembers()`, `useAddMember()` |

### Phase 4 Files Modified
| File | Change |
|------|--------|
| `src/features/project/OverviewTab.tsx` | Uses `useDashboard()`, `useBaseline()` |
| `src/features/project/DocumentsTab.tsx` | Uses `useDocuments()`, `useUploadDocument()`, `useRunExtraction()` |
| `src/features/project/ReportsTab.tsx` | Uses `useReports()`, `useSubmitReport()` |
| `src/features/project/RisksTab.tsx` | Uses `useRiskAssessments()` |
| `src/features/project/ChatTab.tsx` | Uses `useChatMessages()`, `useSendMessage()` |
| `src/features/project/AssistantTab.tsx` | Uses `useAiConversations()`, `useAiMessage()` |
| `src/components/GanttStrip.tsx` | Uses `GanttPhase` and `RiskMap` types |

---

## Common Issues

### "Failed to fetch" / Network error
- Backend not running on port 8000
- Fix: Start backend with `python -m uvicorn app.main:app --reload --port 8000`

### "Unauthorized" / 403 error
- Token expired or not sent
- Fix: Log out and log back in

### Dashboard shows "No baseline locked"
- Baseline not locked yet
- Fix: Go to Documents tab, upload files, run extraction, lock baseline

### Projects list is empty
- No projects created yet, or wrong user
- Fix: Log in as `owner@demo.com` / `pass123` (has seeded project)

### Old mock data still showing
- Store.ts not deleted, or browser cache
- Fix: Clear browser cache, verify `src/lib/store.ts` is deleted

---

## Architecture Summary

```
src/
  main.tsx                     -- Entry: QueryClient + AuthProvider + Router
  lib/
    types.ts                   -- All TypeScript interfaces (maps to backend schemas)
    api.ts                     -- Typed fetch wrapper for all 28 API endpoints
    auth-context.tsx           -- React Context for auth (user, login, register, logout)
    queries.ts                 -- React Query hooks (useProjects, useDashboard, etc.)
    utils.ts                   -- cn() utility (unchanged)
  routes/
    __root.tsx                 -- Root layout with Outlet
    index.tsx                  -- Redirect: token -> /projects, no token -> /login
    login.tsx                  -- Login form (async backend call)
    register.tsx               -- Register form (async backend call)
    projects.index.tsx         -- Project list (useProjects query)
    projects.$id.tsx           -- Project detail (6 tabs)
  features/project/
    OverviewTab.tsx            -- Dashboard (useDashboard query)
    DocumentsTab.tsx           -- Upload + extraction (useDocuments, useUploadDocument)
    ReportsTab.tsx             -- Reports (useReports, useSubmitReport)
    RisksTab.tsx               -- Risks (useRiskAssessments)
    ChatTab.tsx                -- Team chat (useChatMessages, useSendMessage)
    AssistantTab.tsx           -- AI assistant (useAiConversations, useAiMessage)
    MembersDialog.tsx          -- Members (useMembers, useAddMember)
  components/
    AppHeader.tsx              -- Global nav (uses useAuth)
    GanttStrip.tsx             -- Gantt bar chart (uses GanttPhase type)
    ui/                        -- shadcn/ui components (unchanged)
```

**Data flow:** Component -> React Query hook -> api.ts fetch function -> Backend API -> Response -> React Query cache -> Component re-renders
