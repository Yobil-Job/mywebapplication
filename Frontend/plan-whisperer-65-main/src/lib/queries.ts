import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  projects,
  documents,
  extraction,
  baseline,
  dashboard,
  reports,
  risks,
  chat,
  aiChat,
  analytics,
} from "./api";
import type {
  ProjectListItem,
  ProjectDetail,
  MemberListItem,
  DocumentResponse,
  ExtractionResult,
  DashboardResponse,
  ReportListItem,
  ReportDetail,
  RiskAssessment,
  ChatMessage,
  AiChatResponse,
  AiConversationHistory,
  AnalyticsResponse,
} from "./types";

// ─── Projects ───────────────────────────────────────────
export function useProjects() {
  return useQuery<ProjectListItem[]>({
    queryKey: ["projects"],
    queryFn: projects.list,
  });
}

export function useProject(id: string) {
  return useQuery<ProjectDetail>({
    queryKey: ["project", id],
    queryFn: () => projects.get(id),
  });
}

export function useCreateProject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: projects.create,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });
}

// ─── Members ────────────────────────────────────────────
export function useMembers(projectId: string) {
  return useQuery<MemberListItem[]>({
    queryKey: ["members", projectId],
    queryFn: () => projects.members(projectId),
  });
}

export function useAddMember(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { email: string; role?: string }) =>
      projects.addMember(projectId, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["members", projectId] }),
  });
}

export function useRemoveMember(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (memberId: string) => projects.removeMember(projectId, memberId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["members", projectId] }),
  });
}

// ─── Documents ──────────────────────────────────────────
export function useDocuments(projectId: string) {
  return useQuery<DocumentResponse[]>({
    queryKey: ["documents", projectId],
    queryFn: () => documents.list(projectId),
  });
}

export function useUploadDocument(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ file, type }: { file: File; type: string }) =>
      documents.upload(projectId, file, type),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents", projectId] }),
  });
}

export function useDeleteDocument(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (docId: string) => documents.delete(projectId, docId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents", projectId] }),
  });
}

// ─── Extraction ─────────────────────────────────────────
export function useExtraction(projectId: string) {
  return useQuery<ExtractionResult>({
    queryKey: ["extraction", projectId],
    queryFn: () => extraction.get(projectId),
    retry: false,
  });
}

export function useRunExtraction(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => extraction.run(projectId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["extraction", projectId] }),
  });
}

export function useUpdateExtraction(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Parameters<typeof extraction.update>[1]) =>
      extraction.update(projectId, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["extraction", projectId] }),
  });
}

// ─── Baseline ───────────────────────────────────────────
export function useBaseline(projectId: string) {
  return useQuery<ExtractionResult>({
    queryKey: ["baseline", projectId],
    queryFn: () => baseline.get(projectId),
    retry: false,
  });
}

export function useLockBaseline(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => baseline.lock(projectId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["baseline", projectId] });
      qc.invalidateQueries({ queryKey: ["project", projectId] });
      qc.invalidateQueries({ queryKey: ["extraction", projectId] });
    },
  });
}

// ─── Dashboard ──────────────────────────────────────────
export function useDashboard(projectId: string) {
  return useQuery<DashboardResponse>({
    queryKey: ["dashboard", projectId],
    queryFn: () => dashboard.get(projectId),
  });
}

// ─── Analytics ──────────────────────────────────────────
export function useAnalytics(projectId: string) {
  return useQuery<AnalyticsResponse>({
    queryKey: ["analytics", projectId],
    queryFn: () => analytics.get(projectId),
    retry: false,
  });
}

// ─── Reports ────────────────────────────────────────────
export function useReports(projectId: string) {
  return useQuery<ReportListItem[]>({
    queryKey: ["reports", projectId],
    queryFn: () => reports.list(projectId),
  });
}

export function useSubmitReport(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      wbs_phase_id: string;
      period_label: string;
      completed_text?: string;
      not_completed_text?: string;
      reason_text?: string;
      reported_percent_complete: number;
    }) => reports.create(projectId, data),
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
    mutationFn: (file: File) => reports.uploadMedia(projectId, reportId, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["reports", projectId] }),
  });
}

export function useReportDetail(projectId: string, reportId: string) {
  return useQuery<ReportDetail>({
    queryKey: ["report-detail", projectId, reportId],
    queryFn: () => reports.get(projectId, reportId),
  });
}

// ─── Risks ──────────────────────────────────────────────
export function useRiskAssessments(projectId: string) {
  return useQuery<RiskAssessment[]>({
    queryKey: ["risks", projectId],
    queryFn: () => risks.list(projectId),
  });
}

export function useLatestRisks(projectId: string) {
  return useQuery<RiskAssessment[]>({
    queryKey: ["risks-latest", projectId],
    queryFn: () => risks.latest(projectId),
  });
}

// ─── Chat ───────────────────────────────────────────────
export function useChatMessages(projectId: string) {
  return useQuery<ChatMessage[]>({
    queryKey: ["chat", projectId],
    queryFn: () => chat.list(projectId),
    refetchInterval: 10_000,
  });
}

export function useSendMessage(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (content: string) => chat.send(projectId, content),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["chat", projectId] }),
  });
}

// ─── AI Assistant ───────────────────────────────────────
export function useAiConversations(projectId: string) {
  return useQuery<AiConversationHistory>({
    queryKey: ["ai-chat", projectId],
    queryFn: () => aiChat.history(projectId),
    retry: false,
  });
}

export function useAiMessage(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (message: string) => aiChat.ask(projectId, message),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["ai-chat", projectId] }),
  });
}
