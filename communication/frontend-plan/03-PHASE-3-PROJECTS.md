# Phase 3 — Project Management

> Project list, project creation, project detail shell, member management.

## Overview

This phase rewrites 3 files. After this phase, the project list page and project detail shell are fully API-connected. The 6 tabs inside the project detail still use mock data (fixed in Phases 4-9).

## Steps

### Step 3.1 — Rewrite `src/routes/projects.index.tsx`

Replace mock `useStore(selectUserProjects)` with `useProjects()` React Query hook.

**Changes:**
1. Remove all imports from `@/lib/store` (actions, getState, selectCurrentUser, selectUserProjects, useStore, Project)
2. Add imports:
   ```ts
   import { useProjects, useCreateProject } from "@/lib/queries";
   import { useAuth } from "@/contexts/AuthContext";
   import type { ProjectListItem } from "@/lib/types";
   ```
3. Replace the `useStore` calls:
   ```tsx
   const { user } = useAuth();
   const { data: projects = [], isLoading } = useProjects();
   const createProject = useCreateProject();
   ```
4. Update `ProjectCard` to accept `ProjectListItem` instead of mock `Project`:
   - `project.name` → same
   - `project.location` → same (may be null, handle with "—" fallback)
   - `project.budget` → same (may be null, format with `$`)
   - `project.duration_months` → was `durationMonths`
   - `project.role` → shows "Owner" or "Contributor"
   - Remove `status` badge (backend uses "active" for all seeded projects)
   - Remove `baselineLocked` badge (not in list response)
   - Remove computed `progress` from report count (not available in list)
5. Update `NewProjectDialog` submit:
   ```tsx
   createProject.mutate(
     { name, location, budget: Number(budget), duration_months: Number(duration) },
     {
       onSuccess: (project) => {
         toast.success("Project created");
         onCreate();
         navigate({ to: "/projects/$id", params: { id: project.id } });
       },
       onError: (err) => toast.error(err.message),
     }
   );
   ```
6. Add loading state: if `isLoading`, show skeleton cards
7. Update `statusMeta` function: backend returns `"active"` → show "Active" badge with green styling

**Verify:** Login → see "Skyline Tower Complex" project card → shows name, location, budget, duration → click → navigates to `/projects/{id}`.

---

### Step 3.2 — Rewrite `src/routes/projects.$id.tsx`

Replace mock store lookups with API queries.

**Changes:**
1. Remove all imports from `@/lib/store` (getState, useStore, selectCurrentUser)
2. Add imports:
   ```ts
   import { useProject, useBaseline } from "@/lib/queries";
   import { useAuth } from "@/contexts/AuthContext";
   ```
3. Replace store lookups:
   ```tsx
   const { user } = useAuth();
   const { id } = Route.useParams();
   const { data: project, isLoading, error } = useProject(id);
   const { data: baseline } = useBaseline(id);
   const hasBaseline = !!baseline;
   ```
4. Update the header section:
   - `project.name` → same
   - `project.location` → handle null
   - `project.budget` → format with `$`
   - `project.duration_months` → was `durationMonths`
   - Baseline badge: `hasBaseline ? "Baseline locked" : "Baseline pending"` (green/yellow)
   - Remove `extraction?.contractor` display (not available here, shown in Documents tab)
5. Loading state: while `isLoading`, show skeleton
6. Error state: if `error`, show "Project not found" with back button
7. Pass `hasBaseline` to tabs that need it (Overview, Documents, Reports)

**Verify:** Click project → see header with name, location, budget, duration, baseline badge → 6 tabs render.

---

### Step 3.3 — Rewrite `src/features/project/MembersDialog.tsx`

Replace mock member data with API.

**Changes:**
1. Remove imports from `@/lib/store` (actions, selectProjectMembers, useStore)
2. Add imports:
   ```ts
   import { useMembers, useAddMember } from "@/lib/queries";
   ```
3. Replace store lookups:
   ```tsx
   const { data: members = [], isLoading } = useMembers(projectId);
   const addMember = useAddMember(projectId);
   ```
4. Update member list rendering:
   - `member.name` → `m.name` (from `MemberListItem`)
   - `member.email` → `m.email`
   - `member.role` → `m.role`
   - Avatar: first letter of `m.name`
5. Update add member form:
   ```tsx
   addMember.mutate(
     { email },
     {
       onSuccess: () => {
         toast.success("Contributor added");
         setEmail("");
       },
       onError: (err) => toast.error(err.message),
     }
   );
   ```
6. Add loading state for member list

**Verify:** Click "Team" button → see 2 members (owner + contributor) → add a new member by email → member appears in list.

---

## Verification Checklist

- [ ] `npx tsc --noEmit` — zero errors
- [ ] Project list shows seeded project with correct data
- [ ] "New project" dialog creates project via API
- [ ] Click project → detail page loads with correct header
- [ ] Baseline badge shows correct state
- [ ] Members dialog shows real members
- [ ] Adding a member works via API
- [ ] Loading states show during data fetch
- [ ] Error states show when project not found
