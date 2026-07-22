// ─── Auth ───────────────────────────────────────────────
export interface User {
  id: string;
  name: string;
  email: string;
  role: "owner" | "contributor";
  created_at: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

// ─── Projects ───────────────────────────────────────────
export interface Project {
  id: string;
  owner_id: string;
  name: string;
  location: string | null;
  budget: number | null;
  duration_months: number | null;
  status: "active" | "completed" | "archived";
  created_at: string;
}

export interface ProjectListItem {
  id: string;
  name: string;
  location: string | null;
  budget: number | null;
  duration_months: number | null;
  status: string;
  role: string;
  created_at: string;
}

export interface ProjectDetail {
  id: string;
  owner_id: string;
  name: string;
  location: string | null;
  budget: number | null;
  duration_months: number | null;
  status: string;
  created_at: string;
  current_user_role: string;
  member_count: number;
}

// ─── Members ────────────────────────────────────────────
export interface MemberListItem {
  id: string;
  user_id: string;
  name: string;
  email: string;
  role: "owner" | "contributor";
  joined_at: string;
}

export interface MemberResponse {
  id: string;
  project_id: string;
  user_id: string;
  role: string;
  user: { id: string; name: string; email: string };
  created_at: string;
}

// ─── Documents ──────────────────────────────────────────
export type DocumentType = "contract" | "schedule" | "boq" | "budget";

export interface DocumentResponse {
  id: string | null;
  type: DocumentType;
  file_name: string | null;
  file_size: number | null;
  extraction_status: string | null;
  extraction_error: string | null;
  uploaded_by: string | null;
  created_at: string | null;
}

// ─── Extraction ─────────────────────────────────────────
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

export interface ExtractionResult {
  extracted_project_info: Record<string, unknown>;
  wbs_phases: Array<{
    id: string;
    name: string;
    order_index: number;
    planned_duration_weeks: number;
    planned_budget: number;
    planned_start_offset_weeks: number;
  }>;
  schedule_milestones: Array<{
    id: string;
    wbs_phase_id: string;
    title: string;
    period_type: string;
    period_label: string;
    expected_percent_complete: number;
  }>;
  baseline_locked: boolean;
  locked_at: string | null;
}

// ─── Baseline ───────────────────────────────────────────
export interface BaselineResult {
  id: string;
  project_id: string;
  wbs_phases: ExtractionResult["wbs_phases"];
  schedule_milestones: ExtractionResult["schedule_milestones"];
  extracted_project_info: Record<string, unknown>;
  locked_at: string;
}

// ─── Dashboard ──────────────────────────────────────────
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

export interface DashboardResponse {
  project_id: string;
  project_name: string;
  has_baseline: boolean;
  has_reports: boolean;
  project_info: Record<string, unknown>;
  summary: {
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
  };
  phase_breakdown: DashboardPhase[];
  budget_breakdown: DashboardBudgetItem[];
  risk_summary: DashboardRiskItem[];
  total_planned_budget: number;
  computed_at: string;
}

// ─── Reports ────────────────────────────────────────────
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

export interface ReportDetail extends ReportListItem {
  media: ReportMedia[];
}

export interface ReportMedia {
  id: string;
  file_url: string;
  file_name: string;
  file_size: number;
  media_type: string;
  order_index: number;
  uploaded_at: string;
}

// ─── Risks ──────────────────────────────────────────────
export interface RiskAssessment {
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
  cascading_impact: Array<{ phase_id: string; phase_name: string; note: string }> | null;
  overall_confidence: number | null;
  created_at: string | null;
}

// ─── Chat ───────────────────────────────────────────────
export interface ChatMessage {
  id: string;
  project_id: string;
  sender_id: string;
  sender_name: string;
  sender_type: string;
  content: string;
  created_at: string;
}

// ─── AI Assistant ───────────────────────────────────────
export interface AiMessage {
  id: string;
  role: string;
  content: string;
  created_at: string;
}

export interface AiChatResponse {
  conversation_id: string;
  user_message: AiMessage;
  assistant_message: AiMessage;
}

export interface AiConversationHistory {
  conversation_id: string;
  messages: AiMessage[];
}

// ─── Gantt Strip ────────────────────────────────────────
export interface GanttPhase {
  id: string;
  name: string;
  order_index: number;
  planned_duration_weeks: number;
  planned_budget: number;
  planned_start_offset_weeks: number;
  status?: string;
}

export interface RiskMap {
  risk_level: string | null;
}

// ─── Analytics ─────────────────────────────────────────
export interface AnalyticsResponse {
  project_id: string;
  has_baseline: boolean;
  days_elapsed: number;
  days_remaining: number;
  total_days: number;
  timeline_percent: number;
  total_budget: number;
  report_count: number;
  team_size: number;
  risk_distribution: { high: number; medium: number; low: number };
  total_risks: number;
  phase_progress: Array<{
    phase_id: string;
    phase_name: string;
    order_index: number;
    expected_percent: number;
    reported_percent: number | null;
    variance: number | null;
    risk_level: string | null;
    planned_budget: number;
  }>;
  recent_reports: Array<{
    id: string;
    wbs_phase_id: string;
    period_label: string;
    reported_percent_complete: number;
    submitted_at: string;
  }>;
}
