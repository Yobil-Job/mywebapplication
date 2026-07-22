# Phase 10 — Polish & Production Readiness

> Final cleanup, error handling, loading states, responsive design, dark mode, performance.

## Overview

This is the final polish phase. No new features — just hardening the existing implementation for demo readiness and production quality.

## Steps

### Step 10.1 — Global Error Boundary

Create `src/components/ErrorBoundary.tsx`:

```tsx
import React from "react";

interface Props {
  children: React.ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends React.Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex h-screen items-center justify-center bg-background p-8">
          <div className="glass-card max-w-md p-8 text-center">
            <h2 className="font-display text-xl font-semibold text-destructive">Something went wrong</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              {this.state.error?.message ?? "An unexpected error occurred."}
            </p>
            <button
              onClick={() => {
                this.setState({ hasError: false, error: null });
                window.location.href = "/";
              }}
              className="mt-4 rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground hover:opacity-90"
            >
              Reload app
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
```

### Step 10.2 — Wrap App in Error Boundary

In `src/main.tsx`:
```tsx
import { ErrorBoundary } from "@/components/ErrorBoundary";

// Wrap RouterProvider with ErrorBoundary
<ErrorBoundary>
  <RouterProvider router={router} />
</ErrorBoundary>
```

### Step 10.3 — Consistent Loading Skeletons

Ensure every data-fetching component has a skeleton state:

| Component | Skeleton |
|-----------|----------|
| ProjectsPage | 3 card grid skeletons |
| ProjectDetailTabs | Tab skeleton + content skeleton |
| OverviewTab | 4 stat cards + gantt + budget bars |
| DocumentsTab | Document list skeletons |
| ReportsTab | 3 report card skeletons |
| RisksTab | 3 risk card skeletons |
| ChatTab | 3 chat bubble skeletons |
| AssistantTab | None (shows empty state with suggestions) |

### Step 10.4 — Responsive Design Audit

Verify these breakpoints work:

| Breakpoint | Layout |
|------------|--------|
| Desktop (≥1280px) | Full dashboard, 4-column stat cards |
| Laptop (≥1024px) | 2-column stat cards |
| Tablet (≥768px) | 2-column stat cards, collapsible sidebar |
| Mobile (<768px) | Single column, full-width cards |

Check on these pages:
- [ ] Projects list — cards should stack on mobile
- [ ] Project detail — tabs should scroll horizontally
- [ ] Dashboard — stat cards should stack
- [ ] Reports form — fields should stack
- [ ] Chat — should be full-width

### Step 10.5 — Empty State Consistency

Every list/view should have a clear empty state:

| View | Empty State |
|------|-------------|
| Projects list | "No projects yet. Create your first project to get started." |
| Members | "No members yet. Invite your first team member." |
| Documents | "No documents uploaded yet." |
| Reports | "No reports yet. Submit the first one to kick off risk tracking." |
| Risks | "No risk assessments yet. Submit a progress report to trigger AI analysis." |
| Chat | "Start the conversation — ask a question about project status." |
| AI Assistant | "Ask about your project" + suggestion buttons |

### Step 10.6 — Toast Notification Audit

Ensure all mutations show toast notifications:

| Action | Success Toast | Error Toast |
|--------|---------------|-------------|
| Login | "Welcome back, {name}!" | "Invalid email or password" |
| Register | "Account created. Welcome to Sitesense!" | "Registration failed" |
| Create project | "Project created" | "Failed to create project" |
| Update project | "Project updated" | "Failed to update project" |
| Add member | "{email} added as {role}" | "Failed to add member" |
| Remove member | "{email} removed" | "Failed to remove member" |
| Upload document | "Document uploaded" | "Upload failed" |
| Lock baseline | "Baseline locked" | "Failed to lock baseline" |
| Submit report | "Report submitted — AI risk analysis complete" | "Failed to submit report" |
| Send chat | (no toast) | (console error) |
| AI question | (no toast, inline loading) | "Sorry, I couldn't process that" |

### Step 10.7 — Performance Optimization

#### React Query Configuration

In `src/lib/queries.ts`, configure defaults:

```tsx
// Global defaults for all queries
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,      // 30 seconds before data is considered stale
      gcTime: 5 * 60_000,     // 5 minutes before garbage collection
      retry: 1,               // Retry failed requests once
      refetchOnWindowFocus: false,  // Don't refetch on tab switch
    },
  },
});
```

#### Specific Query Strategies

| Query | staleTime | gcTime | Why |
|-------|-----------|--------|-----|
| Projects list | 30s | 5m | Changes infrequently |
| Dashboard | 15s | 5m | Changes on report/risk submission |
| Reports list | 30s | 5m | Append-only |
| Risks list | 30s | 5m | Append-only |
| Chat messages | 10s | 5m | More "real-time" feel |
| AI conversations | 60s | 10m | Rarely changes |

### Step 10.8 — Build Verification

Run these commands and ensure zero errors:

```powershell
cd "C:\Users\Eyobw\OneDrive\Desktop\construction\Frontend\plan-whisperer-65-main"
npm run build
npm run lint
npx tsc --noEmit
```

### Step 10.9 — Final File Count

After all 10 phases, the `src/` directory should have:

```
src/
  main.tsx                    (entry point — updated)
  App.tsx                     (keep as-is)
  routeTree.gen.ts            (regenerated — simplified)
  styles.css                  (keep as-is)
  index.html                  (updated — SPA)
  lib/
    types.ts                  (NEW — 25+ interfaces)
    api.ts                    (NEW — typed API client)
    auth-context.tsx          (NEW — React Context)
    queries.ts                (NEW — React Query hooks)
    utils.ts                  (keep)
    store.ts                  (DELETED)
  features/
    project/
      DocumentsTab.tsx        (REWRITTEN — real API)
      GanttStrip.tsx          (MINOR UPDATE — risk map)
      OverviewTab.tsx         (REWRITTEN — real API)
      ReportsTab.tsx          (REWRITTEN — real API)
      RisksTab.tsx            (REWRITTEN — real API)
      ChatTab.tsx             (REWRITTEN — real API)
      AssistantTab.tsx        (REWRITTEN — real API)
      MembersDialog.tsx       (NEW — project members UI)
  components/
    AppHeader.tsx             (UPDATED — auth context)
    ErrorBoundary.tsx         (NEW — global error boundary)
    ui/                       (keep all 30+ shadcn components)
```

**Files deleted:**
- `src/lib/store.ts` (1007 lines of mock data — completely removed)

**Net change:**
- 5 new files (types.ts, api.ts, auth-context.tsx, queries.ts, MembersDialog.tsx, ErrorBoundary.tsx)
- 7 files rewritten (all tabs + AppHeader)
- 1 file deleted (store.ts)
- ~1000 lines removed (mock data), ~800 lines added (real API integration)

### Step 10.10 — Demo Day Checklist

Before the demo:

1. **Reset demo data:**
   ```powershell
   cd "C:\Users\Eyobw\OneDrive\Desktop\construction\backend"
   python seed_demo.py
   ```

2. **Start backend:**
   ```powershell
   cd "C:\Users\Eyobw\OneDrive\Desktop\construction\backend"
   python -m uvicorn app.main:app --reload --port 8000
   ```

3. **Start frontend:**
   ```powershell
   cd "C:\Users\Eyobw\OneDrive\Desktop\construction\Frontend\plan-whisperer-65-main"
   npm run dev
   ```

4. **Verify both servers:**
   - Backend: `http://localhost:8000/docs` → Swagger UI loads
   - Frontend: `http://localhost:5174` → Login page loads

5. **Demo flow:**
   - Login as `owner@demo.com` / `pass123`
   - Show project list → Skyline Tower Complex
   - Overview tab → dashboard with health score, timeline, budget
   - Documents tab → uploaded files + extraction + baseline locked
   - Reports tab → submitted reports with AI risk analysis
   - Risks tab → filtered risk assessments
   - Chat tab → team messages
   - AI Assistant → ask "What's the current project status?" → grounded answer
   - Upload new document → extraction runs
   - Submit new report → risk analysis triggers → dashboard updates

6. **Show Swagger docs:**
   - Navigate to `http://localhost:8000/docs`
   - Show all 28 endpoints with descriptions
   - Show Try It Out on a few endpoints
   - Show ReDoc at `http://localhost:8000/redoc`

---

## Verification Checklist

- [ ] `npm run build` — zero errors
- [ ] `npm run lint` — zero errors
- [ ] `npx tsc --noEmit` — zero errors
- [ ] All 7 tabs work with real backend data
- [ ] No mock data anywhere in the codebase
- [ ] No console errors in browser
- [ ] Loading skeletons show during data fetch
- [ ] Empty states show when no data exists
- [ ] Toast notifications on all mutations
- [ ] Responsive on mobile, tablet, desktop
- [ ] Dark mode (existing theme) works everywhere
- [ ] Error boundary catches rendering errors
- [ ] Login/logout flow works end-to-end
- [ ] Project creation with date validation
- [ ] Member management with role badges
- [ ] Document upload with FormData
- [ ] Extraction preview with phase comparison
- [ ] Baseline lock with confirmation
- [ ] Report submission with validation
- [ ] Risk analysis appears after report
- [ ] Chat messages persist
- [ ] AI assistant answers grounded in project data
- [ ] Dashboard refreshes after mutations
- [ ] Demo reset: `python seed_demo.py` works
- [ ] Demo flow: all 10 steps complete
