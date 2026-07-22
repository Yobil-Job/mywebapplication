import type {
  User,
  LoginResponse,
  ProjectListItem,
  ProjectDetail,
  Project,
  MemberListItem,
  MemberResponse,
  DocumentResponse,
  ExtractionResult,
  DashboardResponse,
  ReportListItem,
  ReportDetail,
  ReportMedia,
  RiskAssessment,
  ChatMessage,
  AiChatResponse,
  AiConversationHistory,
  AnalyticsResponse,
} from "./types";

const BASE = "http://localhost:8000";

// ─── Token helpers ──────────────────────────────────────
let _token: string | null = localStorage.getItem("sitesense_token");

export function getToken(): string | null {
  return _token;
}

export function setToken(token: string) {
  _token = token;
  localStorage.setItem("sitesense_token", token);
}

export function clearToken() {
  _token = null;
  localStorage.removeItem("sitesense_token");
}

// ─── Core fetch wrapper ─────────────────────────────────
class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };

  if (_token) {
    headers["Authorization"] = `Bearer ${_token}`;
  }

  // Don't set Content-Type for FormData (browser sets it with boundary)
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${BASE}${path}`, { ...options, headers });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    const message =
      typeof body.detail === "string"
        ? body.detail
        : JSON.stringify(body.detail ?? body);
    throw new ApiError(message, res.status);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

// ─── Auth ───────────────────────────────────────────────
export const auth = {
  register(data: { name: string; email: string; password: string; role: string }) {
    return request<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  login(data: { email: string; password: string }) {
    return request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  me() {
    return request<User>("/auth/me");
  },
};

// ─── Projects ───────────────────────────────────────────
export const projects = {
  list() {
    return request<ProjectListItem[]>("/projects");
  },

  get(id: string) {
    return request<ProjectDetail>(`/projects/${id}`);
  },

  create(data: { name: string; location?: string; budget?: number; duration_months?: number }) {
    return request<Project>("/projects", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  members(id: string) {
    return request<MemberListItem[]>(`/projects/${id}/members`);
  },

  addMember(id: string, data: { email: string; role?: string }) {
    return request<MemberResponse>(`/projects/${id}/members`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  removeMember(projectId: string, memberId: string) {
    return request<void>(`/projects/${projectId}/members/${memberId}`, {
      method: "DELETE",
    });
  },
};

// ─── Documents ──────────────────────────────────────────
export const documents = {
  list(projectId: string) {
    return request<DocumentResponse[]>(`/projects/${projectId}/documents`);
  },

  upload(projectId: string, file: File, type: string) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("type", type);
    return request<DocumentResponse>(`/projects/${projectId}/documents`, {
      method: "POST",
      body: formData,
    });
  },

  delete(projectId: string, docId: string) {
    return request<void>(`/projects/${projectId}/documents/${docId}`, {
      method: "DELETE",
    });
  },
};

// ─── Extraction ─────────────────────────────────────────
export const extraction = {
  run(projectId: string) {
    return request<ExtractionResult>(`/projects/${projectId}/documents/extract`, {
      method: "POST",
    });
  },

  get(projectId: string) {
    return request<ExtractionResult>(`/projects/${projectId}/extraction`);
  },

  update(projectId: string, data: {
    extracted_project_info?: Record<string, unknown>;
    wbs_phases?: Array<{
      id: string | null;
      name: string;
      planned_duration_weeks: number;
      planned_budget: number;
      planned_start_offset_weeks: number;
    }>;
    schedule_milestones?: Array<{
      id: string | null;
      wbs_phase_id: string;
      title: string;
      period_type: string;
      period_label: string;
      expected_percent_complete: number;
    }>;
  }) {
    return request<ExtractionResult>(`/projects/${projectId}/extraction`, {
      method: "PUT",
      body: JSON.stringify(data),
    });
  },
};

// ─── Baseline ───────────────────────────────────────────
export const baseline = {
  lock(projectId: string) {
    return request<{ message: string; locked_at: string }>(`/projects/${projectId}/baseline`, {
      method: "POST",
    });
  },

  get(projectId: string) {
    return request<ExtractionResult>(`/projects/${projectId}/baseline`);
  },
};

// ─── Dashboard ──────────────────────────────────────────
export const dashboard = {
  get(projectId: string) {
    return request<DashboardResponse>(`/projects/${projectId}/dashboard`);
  },
};

// ─── Reports ────────────────────────────────────────────
export const reports = {
  list(projectId: string) {
    return request<ReportListItem[]>(`/projects/${projectId}/reports`);
  },

  get(projectId: string, reportId: string) {
    return request<ReportDetail>(`/projects/${projectId}/reports/${reportId}`);
  },

  create(projectId: string, data: {
    wbs_phase_id: string;
    period_label: string;
    completed_text?: string;
    not_completed_text?: string;
    reason_text?: string;
    reported_percent_complete: number;
  }) {
    return request<ReportDetail>(`/projects/${projectId}/reports`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  uploadMedia(projectId: string, reportId: string, file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return request<ReportMedia>(`/projects/${projectId}/reports/${reportId}/media`, {
      method: "POST",
      body: formData,
    });
  },
};

// ─── Risks ──────────────────────────────────────────────
export const risks = {
  list(projectId: string) {
    return request<RiskAssessment[]>(`/projects/${projectId}/risks`);
  },

  latest(projectId: string) {
    return request<RiskAssessment[]>(`/projects/${projectId}/risks/latest`);
  },

  analyze(projectId: string, reportId: string) {
    return request<RiskAssessment>(`/projects/${projectId}/reports/${reportId}/analyze`, {
      method: "POST",
    });
  },
};

// ─── Chat ───────────────────────────────────────────────
export const chat = {
  list(projectId: string, limit = 50, offset = 0) {
    return request<ChatMessage[]>(
      `/projects/${projectId}/messages?limit=${limit}&offset=${offset}`,
    );
  },

  send(projectId: string, content: string) {
    return request<ChatMessage>(`/projects/${projectId}/messages`, {
      method: "POST",
      body: JSON.stringify({ content }),
    });
  },
};

// ─── Analytics ──────────────────────────────────────────
export const analytics = {
  get(projectId: string) {
    return request<AnalyticsResponse>(`/projects/${projectId}/analytics`);
  },
};

// ─── AI Assistant ───────────────────────────────────────
export const aiChat = {
  ask(projectId: string, message: string) {
    return request<AiChatResponse>(`/projects/${projectId}/ai-chat`, {
      method: "POST",
      body: JSON.stringify({ message }),
    });
  },

  history(projectId: string) {
    return request<AiConversationHistory>(`/projects/${projectId}/ai-chat/history`);
  },
};
