# Phase 1 — Foundation Layer

> Build the invisible infrastructure that every other phase depends on.

## Overview

This phase creates 4 new files and rewrites 1 existing file. Nothing visual changes — all existing components keep working with mock data until their specific phase rewires them. The goal is to have a fully typed API client, auth context, and React Query hook library ready for Phase 2+.

## Steps

### Step 1.1 — Create `src/lib/types.ts`

Create TypeScript interfaces that exactly match the backend's Pydantic response models. Every field name must match the JSON the backend returns (snake_case).

```ts
// ─── Auth ───
export interface UserResponse {
  id: string;
  name: string;
  email: string;
  role: "owner" | "contributor";
  created_at: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: UserResponse;
}

export interface UserRegister {
  name: string;
  email: string;
  password: string;
  role?: string;
}

export interface UserLogin {
  email: string;
  password: string;
}

// ─── Projects ───
export interface ProjectResponse {
  id: string;
  owner_id: string;
  name: string;
  location: string | null;
  budget: number | null;
  duration_months: number | null;
  status: string;
  created_at: string;
}

export interface ProjectListItem extends ProjectResponse {
  role: string;
}

export interface ProjectDetail extends ProjectResponse {
  current_user_role: string;
  member_count: number;
}

export interface ProjectCreate {
  name: string;
  location?: string;
  budget?: number;
  duration_months?: number;
}

// ─── Members ───
export interface MemberListItem {
  id: string;
  user_id: string;
  name: string;
  email: string;
  role: string;
  joined_at: string;
}

export interface MemberAdd {
  email: string;
  role?: string;
}

// ─── Documents ───
export interface DocumentResponse {
  id: string | null;
  type: string;
  file_name: string | null;
  file_size: number | null;
  extraction_status: string | null;
  extraction_error: string | null;
  uploaded_by: string | null;
  created_at: string | null;
}

// ─── Extraction ───
export interface ExtractionPhaseInput {
  id: string | null;
  name: string;
  planned_duration_weeks: number;
  planned_budget: number;
  planned_start_offset_weeks: number;
}

export interface ExtractionMilestoneInput {
  id: string | null;
  wbs_phase_id: string;
  title: string;
  period_type: string;
  period_label: string;
  expected_percent_complete: number;
}

export interface ExtractionData {
  id: string;
  project_id: string;
  extracted_project_info: Record<string, unknown>;
  wbs_phases: ExtractionPhaseInput[];
  schedule_milestones: ExtractionMilestoneInput[];
  raw_ai_output: string | null;
  created_at: string;
}

export interface ExtractionUpdate {
  extracted_project_info?: Record<string, unknown>;
  wbs_phases?: ExtractionPhaseInput[];
  schedule_milestones?: ExtractionMilestoneInput[];
}

// ─── Baseline ───
export interface BaselineData {
  id: string;
  project_id: string;
  locked_by: string;
  locked_at: string;
  wbs_phases: WbsPhase[];
  schedule_milestones: ScheduleMilestone[];
}

// ─── WBS ───
export interface WbsPhase {
  id: string;
  project_id: string;
  name: string;
  order_index: number;
  planned_duration_weeks: number;
  planned_budget: number;
  planned_start_offset_weeks: number;
}

export interface ScheduleMilestone {
  id: string;
  wbs_phase_id: string;
  title: string;
  period_type: string;
  period_label: string;
  expected_percent_complete: number;
}

// ─── Dashboard ───
export interface DashboardResponse {
  project_id: string;
  project_name: string;
  has_baseline: boolean;
  has_reports: boolean;
  project_info: Record<string, unknown>;
  summary: DashboardSummary;
  phase_breakdown: DashboardPhase[];
  budget_breakdown: DashboardBudgetItem[];
  risk_summary: DashboardRiskItem[];
  total_planned_budget: number;
  computed_at: string;
}

export interface DashboardSummary {
  health_score: number | null;
  timeline_status: string;
  timeline_color: string;
  budget_status: string;
  budget_color: string;
  current_phase: {
    name: string | null;
    order_index: number | null;
    phase_x_of_y: string;
  } | null;
  total_phases: number;
}

export interface DashboardPhase {
  id: string;
  name: string;
  order_index: number;
  planned_duration_weeks: number;
  planned_budget: number;
  planned_start_offset_weeks: number;
  planned_start_date: string | null;
  planned_end_date: string | null;
  expected_percent: number;
  is_current: boolean;
  milestones: DashboardMilestone[];
}

export interface DashboardMilestone {
  id: string;
  title: string;
  period_type: string;
  period_label: string;
  expected_percent_complete: number;
}

export interface DashboardBudgetItem {
  phase_name: string;
  planned_budget: number;
  budget_percent: number;
}

export interface DashboardRiskItem {
  phase_id: string;
  phase_name: string;
  risk_level: string | null;
  variance: number | null;
}

// ─── Reports ───
export interface ReportCreate {
  wbs_phase_id: string;
  period_label: string;
  completed_text: string;
  not_completed_text?: string;
  reason_text?: string;
  reported_percent_complete: number;
}

export interface ReportListItem {
  id: string;
  project_id: string;
  wbs_phase_id: string;
  wbs_phase_name: string;
  submitted_by: string;
  submitted_by_name: string;
  period_label: string;
  completed_text: string;
  not_completed_text: string;
  reason_text: string;
  reported_percent_complete: number;
  submitted_at: string;
  media_count: number;
  media_thumbnails: string[];
}

export interface ReportMedia {
  id: string;
  file_url: string;
  file_name: string;
  file_size: number;
  media_type: string;
  uploaded_at: string;
}

export interface ReportDetail extends ReportListItem {
  media: ReportMedia[];
}

// ─── Risks ───
export interface RiskAssessmentResponse {
  id: string | null;
  report_id: string | null;
  project_id: string;
  wbs_phase_id: string;
  wbs_phase_name: string;
  expected_percent: number | null;
  reported_percent: number | null;
  variance: number | null;
  consistency_flag: string | null;
  consistency_note: string | null;
  risk_level: string | null;
  risk_reason: string | null;
  recommended_action: string | null;
  cascading_impact: { phase_id: string; phase_name: string; note: string }[] | null;
  created_at: string | null;
}

// ─── Chat ───
export interface MessageResponse {
  id: string;
  project_id: string;
  sender_id: string;
  sender_name: string;
  sender_type: string;
  content: string;
  created_at: string;
}

export interface MessageSend {
  content: string;
}

export interface AiChatMessage {
  id: string;
  role: string;
  content: string;
  created_at: string;
}

export interface AiChatResponse {
  conversation_id: string;
  user_message: AiChatMessage;
  assistant_message: AiChatMessage;
}

export interface AiConversationHistory {
  conversation_id: string;
  messages: AiChatMessage[];
}

// ─── System ───
export interface HealthCheck {
  status: string;
}

export interface ApiInfo {
  name: string;
  version: string;
  docs: string;
  redoc: string;
  health: string;
}
```

**Verify:** `npx tsc --noEmit` passes with no errors.

---

### Step 1.2 — Create `src/lib/api.ts`

Typed fetch wrapper. All backend calls go through this file.

```ts
import type {
  LoginResponse,
  UserResponse,
  ProjectResponse,
  ProjectListItem,
  ProjectDetail,
  ProjectCreate,
  MemberListItem,
  DocumentResponse,
  ExtractionData,
  ExtractionUpdate,
  BaselineData,
  DashboardResponse,
  ReportListItem,
  ReportDetail,
  ReportCreate,
  RiskAssessmentResponse,
  MessageResponse,
  AiChatResponse,
  AiConversationHistory,
} from "./types";

const BASE_URL = "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;
  detail: string;
  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

function getToken(): string | null {
  return localStorage.getItem("sitesense_token");
}

function setToken(token: string) {
  localStorage.setItem("sitesense_token", token);
}

function clearToken() {
  localStorage.removeItem("sitesense_token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {};

  // Copy existing headers
  if (options.headers) {
    if (options.headers instanceof Headers) {
      options.headers.forEach((v, k) => { headers[k] = v; });
    } else if (Array.isArray(options.headers)) {
      options.headers.forEach(([k, v]) => { headers[k] = v; });
    } else {
      Object.assign(headers, options.headers);
    }
  }

  // Add auth
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  // Content type (skip for FormData)
  if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers,
  });

  // Handle auth errors
  if (res.status === 401 || res.status === 403) {
    clearToken();
    window.location.href = "/login";
    throw new ApiError(res.status, "Unauthorized — please sign in again");
  }

  // Handle other errors
  if (!res.ok) {
    let detail = "Request failed";
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch {
      detail = res.statusText || "Request failed";
    }
    throw new ApiError(res.status, detail);
  }

  // Handle 204 No Content
  if (res.status === 204) {
    return undefined as T;
  }

  return res.json();
}

// ─── Auth ───
export const authApi = {
  register: (data: { name: string; email: string; password: string; role?: string }) =>
    request<LoginResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  login: (data: { email: string; password: string }) =>
    request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  me: () => request<UserResponse>("/auth/me"),
};

// ─── Projects ───
export const projectsApi = {
  list: () => request<ProjectListItem[]>("/projects"),

  create: (data: ProjectCreate) =>
    request<ProjectResponse>("/projects", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  get: (id: string) => request<ProjectDetail>(`/projects/${id}`),
};

// ─── Members ───
export const membersApi = {
  list: (projectId: string) =>
    request<MemberListItem[]>(`/projects/${projectId}/members`),

  add: (projectId: string, email: string, role = "contributor") =>
    request<MemberListItem>(`/projects/${projectId}/members`, {
      method: "POST",
      body: JSON.stringify({ email, role }),
    }),
};

// ─── Documents ───
export const documentsApi = {
  list: (projectId: string) =>
    request<DocumentResponse[]>(`/projects/${projectId}/documents`),

  upload: (projectId: string, type: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("type", type);
    return request<DocumentResponse>(`/projects/${projectId}/documents`, {
      method: "POST",
      body: fd,
    });
  },
};

// ─── Extraction ───
export const extractionApi = {
  run: (projectId: string) =>
    request<ExtractionData>(`/projects/${projectId}/documents/extract`, {
      method: "POST",
    }),

  get: (projectId: string) =>
    request<ExtractionData>(`/projects/${projectId}/extraction`),

  update: (projectId: string, data: ExtractionUpdate) =>
    request<ExtractionData>(`/projects/${projectId}/extraction`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),
};

// ─── Baseline ───
export const baselineApi = {
  lock: (projectId: string) =>
    request<BaselineData>(`/projects/${projectId}/baseline`, {
      method: "POST",
    }),

  get: (projectId: string) =>
    request<BaselineData>(`/projects/${projectId}/baseline`),
};

// ─── Dashboard ───
export const dashboardApi = {
  get: (projectId: string) =>
    request<DashboardResponse>(`/projects/${projectId}/dashboard`),
};

// ─── Reports ───
export const reportsApi = {
  list: (projectId: string) =>
    request<ReportListItem[]>(`/projects/${projectId}/reports`),

  get: (projectId: string, reportId: string) =>
    request<ReportDetail>(`/projects/${projectId}/reports/${reportId}`),

  create: (projectId: string, data: ReportCreate) =>
    request<ReportDetail>(`/projects/${projectId}/reports`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  uploadMedia: (projectId: string, reportId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ id: string; file_url: string; file_name: string }>(
      `/projects/${projectId}/reports/${reportId}/media`,
      { method: "POST", body: fd }
    );
  },
};

// ─── Risks ───
export const risksApi = {
  list: (projectId: string) =>
    request<RiskAssessmentResponse[]>(`/projects/${projectId}/risks`),

  latest: (projectId: string) =>
    request<RiskAssessmentResponse[]>(`/projects/${projectId}/risks/latest`),

  analyze: (projectId: string, reportId: string) =>
    request<RiskAssessmentResponse>(
      `/projects/${projectId}/reports/${reportId}/analyze`,
      { method: "POST" }
    ),
};

// ─── Chat ───
export const chatApi = {
  listMessages: (projectId: string, limit = 50, offset = 0) =>
    request<MessageResponse[]>(
      `/projects/${projectId}/messages?limit=${limit}&offset=${offset}`
    ),

  sendMessage: (projectId: string, content: string) =>
    request<MessageResponse>(`/projects/${projectId}/messages`, {
      method: "POST",
      body: JSON.stringify({ content }),
    }),
};

// ─── AI Assistant ───
export const aiApi = {
  chat: (projectId: string, message: string) =>
    request<AiChatResponse>(`/projects/${projectId}/ai-chat`, {
      method: "POST",
      body: JSON.stringify({ message }),
    }),

  history: (projectId: string) =>
    request<AiConversationHistory>(`/projects/${projectId}/ai-chat/history`),
};
```

**Verify:** `npx tsc --noEmit` passes.

---

### Step 1.3 — Create `src/contexts/AuthContext.tsx`

Thin auth context. Token + user only. All other state comes from React Query.

```tsx
import { createContext, useContext, useEffect, useState, useCallback } from "react";
import type { UserResponse } from "@/lib/types";
import { authApi, ApiError } from "@/lib/api";

interface AuthState {
  user: UserResponse | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string, role?: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserResponse | null>(null);
  const [token, setTokenState] = useState<string | null>(() =>
    typeof window !== "undefined" ? localStorage.getItem("sitesense_token") : null
  );
  const [isLoading, setIsLoading] = useState(true);

  // Validate token on mount
  useEffect(() => {
    if (!token) {
      setIsLoading(false);
      return;
    }
    authApi.me()
      .then((u) => {
        setUser(u);
        setIsLoading(false);
      })
      .catch(() => {
        // Token invalid — clear it
        localStorage.removeItem("sitesense_token");
        setTokenState(null);
        setUser(null);
        setIsLoading(false);
      });
  }, [token]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await authApi.login({ email, password });
    localStorage.setItem("sitesense_token", res.access_token);
    setTokenState(res.access_token);
    setUser(res.user);
  }, []);

  const register = useCallback(async (name: string, email: string, password: string, role?: string) => {
    const res = await authApi.register({ name, email, password, role });
    localStorage.setItem("sitesense_token", res.access_token);
    setTokenState(res.access_token);
    setUser(res.user);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem("sitesense_token");
    setTokenState(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
```

**Verify:** No TypeScript errors. Provider wraps app but nothing uses it yet.

---

### Step 1.4 — Create `src/lib/queries.ts`

React Query hooks for all endpoints. One hook per endpoint. Proper cache keys and invalidation.

```ts
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import type {
  ProjectListItem,
  ProjectDetail,
  ProjectCreate,
  MemberListItem,
  DocumentResponse,
  ExtractionData,
  ExtractionUpdate,
  BaselineData,
  DashboardResponse,
  ReportListItem,
  ReportDetail,
  ReportCreate,
  RiskAssessmentResponse,
  MessageResponse,
  AiChatResponse,
  AiConversationHistory,
} from "./types";
import {
  projectsApi,
  membersApi,
  documentsApi,
  extractionApi,
  baselineApi,
  dashboardApi,
  reportsApi,
  risksApi,
  chatApi,
  aiApi,
} from "./api";

// ─── Projects ───

export function useProjects() {
  return useQuery<ProjectListItem[]>({
    queryKey: ["projects"],
    queryFn: projectsApi.list,
  });
}

export function useProject(id: string) {
  return useQuery<ProjectDetail>({
    queryKey: ["project", id],
    queryFn: () => projectsApi.get(id),
    enabled: !!id,
  });
}

export function useCreateProject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ProjectCreate) => projectsApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });
}

// ─── Members ───

export function useMembers(projectId: string) {
  return useQuery<MemberListItem[]>({
    queryKey: ["members", projectId],
    queryFn: () => membersApi.list(projectId),
    enabled: !!projectId,
  });
}

export function useAddMember(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ email, role }: { email: string; role?: string }) =>
      membersApi.add(projectId, email, role),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["members", projectId] }),
  });
}

// ─── Documents ───

export function useDocuments(projectId: string) {
  return useQuery<DocumentResponse[]>({
    queryKey: ["documents", projectId],
    queryFn: () => documentsApi.list(projectId),
    enabled: !!projectId,
  });
}

export function useUploadDocument(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ type, file }: { type: string; file: File }) =>
      documentsApi.upload(projectId, type, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents", projectId] }),
  });
}

// ─── Extraction ───

export function useExtraction(projectId: string) {
  return useQuery<ExtractionData>({
    queryKey: ["extraction", projectId],
    queryFn: () => extractionApi.get(projectId),
    enabled: !!projectId,
    retry: false, // 404 if no extraction exists
  });
}

export function useRunExtraction(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => extractionApi.run(projectId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["extraction", projectId] }),
  });
}

export function useUpdateExtraction(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ExtractionUpdate) => extractionApi.update(projectId, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["extraction", projectId] }),
  });
}

// ─── Baseline ───

export function useBaseline(projectId: string) {
  return useQuery<BaselineData>({
    queryKey: ["baseline", projectId],
    queryFn: () => baselineApi.get(projectId),
    enabled: !!projectId,
    retry: false, // 404 if no baseline locked
  });
}

export function useLockBaseline(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => baselineApi.lock(projectId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["baseline", projectId] });
      qc.invalidateQueries({ queryKey: ["dashboard", projectId] });
      qc.invalidateQueries({ queryKey: ["extraction", projectId] });
    },
  });
}

// ─── Dashboard ───

export function useDashboard(projectId: string) {
  return useQuery<DashboardResponse>({
    queryKey: ["dashboard", projectId],
    queryFn: () => dashboardApi.get(projectId),
    enabled: !!projectId,
    staleTime: 30_000, // 30 seconds
  });
}

// ─── Reports ───

export function useReports(projectId: string) {
  return useQuery<ReportListItem[]>({
    queryKey: ["reports", projectId],
    queryFn: () => reportsApi.list(projectId),
    enabled: !!projectId,
  });
}

export function useReport(projectId: string, reportId: string) {
  return useQuery<ReportDetail>({
    queryKey: ["report", projectId, reportId],
    queryFn: () => reportsApi.get(projectId, reportId),
    enabled: !!projectId && !!reportId,
  });
}

export function useSubmitReport(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ReportCreate) => reportsApi.create(projectId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["reports", projectId] });
      qc.invalidateQueries({ queryKey: ["dashboard", projectId] });
      qc.invalidateQueries({ queryKey: ["risks", projectId] });
      qc.invalidateQueries({ queryKey: ["risks-latest", projectId] });
    },
  });
}

export function useUploadMedia(projectId: string, reportId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => reportsApi.uploadMedia(projectId, reportId, file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["reports", projectId] });
      qc.invalidateQueries({ queryKey: ["report", projectId, reportId] });
    },
  });
}

// ─── Risks ───

export function useRisks(projectId: string) {
  return useQuery<RiskAssessmentResponse[]>({
    queryKey: ["risks", projectId],
    queryFn: () => risksApi.list(projectId),
    enabled: !!projectId,
  });
}

export function useLatestRisks(projectId: string) {
  return useQuery<RiskAssessmentResponse[]>({
    queryKey: ["risks-latest", projectId],
    queryFn: () => risksApi.latest(projectId),
    enabled: !!projectId,
  });
}

// ─── Chat ───

export function useMessages(projectId: string) {
  return useQuery<MessageResponse[]>({
    queryKey: ["messages", projectId],
    queryFn: () => chatApi.listMessages(projectId),
    enabled: !!projectId,
    refetchInterval: 5_000, // Poll every 5 seconds
  });
}

export function useSendMessage(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (content: string) => chatApi.sendMessage(projectId, content),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["messages", projectId] }),
  });
}

// ─── AI Assistant ───

export function useAiHistory(projectId: string) {
  return useQuery<AiConversationHistory>({
    queryKey: ["ai", projectId],
    queryFn: () => aiApi.history(projectId),
    enabled: !!projectId,
  });
}

export function useAiChat(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (message: string) => aiApi.chat(projectId, message),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["ai", projectId] }),
  });
}
```

**Verify:** `npx tsc --noEmit` passes.

---

### Step 1.5 — Rewrite `src/lib/store.ts`

Replace the 1007-line mock store with a thin re-export from the auth context. Delete all mock data, selectors, actions.

```ts
// Store is now just auth context. All server state comes from React Query.
// This file exists for backward compatibility with existing imports.
// It re-exports everything from AuthContext.

export { AuthProvider, useAuth } from "@/contexts/AuthContext";
```

**Verify:** `npx tsc --noEmit` passes. App may break in components that import from `store.ts` — that's expected, those get fixed in their respective phases.

---

### Step 1.6 — Delete Dead Files

Delete these files that are Lovable-specific error reporting (not needed):
- `src/lib/error-capture.ts`
- `src/lib/lovable-error-reporting.ts`
- `src/lib/error-page.ts`

Update `src/routes/__root.tsx` to remove the `import { reportLovableError }` and the `reportLovableError` call in `ErrorComponent`. Replace with a simple `console.error(error)`.

**Verify:** `npx tsc --noEmit` passes. App compiles cleanly.

---

## What This Phase Does NOT Change

- No visual/UI changes
- No component rewrites (those happen in Phases 2-9)
- No routing changes
- No theme/CSS changes

## Verification Checklist

- [ ] `npx tsc --noEmit` — zero errors
- [ ] `npm run build` — builds successfully
- [ ] `npm run dev` — app starts, login page renders
- [ ] Existing mock login still works (components haven't been rewired yet)
- [ ] `src/lib/types.ts` contains all 25+ interfaces
- [ ] `src/lib/api.ts` has typed functions for all 28 endpoints
- [ ] `src/lib/queries.ts` has hooks for all endpoints
- [ ] `src/contexts/AuthContext.tsx` provides login/register/logout
