import { createFileRoute, redirect, useNavigate } from "@tanstack/react-router";
import { z } from "zod";
import { ArrowLeft, MapPin, DollarSign, Calendar, Users, Lock, Loader2 } from "lucide-react";
import { getToken } from "@/lib/api";
import { useProject, useExtraction, useBaseline } from "@/lib/queries";
import { AppHeader } from "@/components/AppHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { OverviewTab } from "@/features/project/OverviewTab";
import { DocumentsTab } from "@/features/project/DocumentsTab";
import { ReportsTab } from "@/features/project/ReportsTab";
import { PhotosTab } from "@/features/project/PhotosTab";
import { RisksTab } from "@/features/project/RisksTab";
import { ChatTab } from "@/features/project/ChatTab";
import { AssistantTab } from "@/features/project/AssistantTab";
import { MembersDialog } from "@/features/project/MembersDialog";

const TABS = ["overview", "documents", "reports", "photos", "risks", "chat", "assistant"] as const;
type Tab = (typeof TABS)[number];

const searchSchema = z.object({
  tab: z.enum(TABS).optional().default("overview"),
});

export const Route = createFileRoute("/projects/$id")({
  validateSearch: searchSchema,
  beforeLoad: () => {
    if (!getToken()) throw redirect({ to: "/login" });
  },
  head: ({ params }) => ({
    meta: [
      { title: `Project -- Sitesense` },
      { name: "description", content: "Project workspace: baseline, reports, and AI risk analysis." },
    ],
  }),
  component: ProjectDetailPage,
});

const TAB_META: Record<Tab, { label: string; hint?: string; badge?: string }> = {
  overview: { label: "Overview" },
  documents: { label: "Documents" },
  reports: { label: "Reports" },
  photos: { label: "Site Photos", hint: "Gallery" },
  risks: { label: "Risks", hint: "AI" },
  chat: { label: "Team Chat" },
  assistant: { label: "AI Assistant", badge: "AI" },
};

function ProjectDetailPage() {
  const { id } = Route.useParams();
  const { tab } = Route.useSearch();
  const navigate = useNavigate();
  const { data: project, isLoading: projectLoading } = useProject(id);
  const { data: extraction } = useExtraction(id);
  const { data: baselineData } = useBaseline(id);

  if (projectLoading) {
    return (
      <div className="min-h-screen bg-blueprint">
        <AppHeader />
        <div className="border-b border-border/70 bg-surface/40 backdrop-blur">
          <div className="mx-auto max-w-7xl px-6 pt-6">
            <Skeleton className="mb-4 h-4 w-24" />
            <Skeleton className="h-8 w-64" />
            <Skeleton className="mt-2 h-4 w-48" />
          </div>
        </div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="min-h-screen bg-blueprint">
        <AppHeader />
        <div className="mx-auto max-w-3xl px-6 py-20 text-center">
          <h1 className="font-display text-2xl font-semibold">Project not found</h1>
          <Button className="mt-4" onClick={() => navigate({ to: "/projects" })}>
            <ArrowLeft className="h-4 w-4" /> Back to projects
          </Button>
        </div>
      </div>
    );
  }

  const hasBaseline = !!baselineData;
  const projectInfo = extraction?.extracted_project_info ?? {};

  const setTab = (t: Tab) =>
    navigate({ to: "/projects/$id", params: { id }, search: { tab: t } });

  return (
    <div className="min-h-screen bg-blueprint">
      <AppHeader />

      <div className="border-b border-border/70 bg-surface/40 backdrop-blur">
        <div className="mx-auto max-w-7xl px-6 pt-6">
          <button
            onClick={() => navigate({ to: "/projects" })}
            className="mb-4 inline-flex items-center gap-1 text-xs text-muted-foreground transition hover:text-foreground"
          >
            <ArrowLeft className="h-3 w-3" /> All projects
          </button>

          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <Badge
                  variant="outline"
                  className={
                    hasBaseline
                      ? "border-success/40 bg-success/10 text-success"
                      : "border-warning/40 bg-warning/10 text-warning"
                  }
                >
                  {hasBaseline ? (
                    <><Lock className="h-3 w-3" /> Baseline locked</>
                  ) : (
                    "Baseline pending"
                  )}
                </Badge>
                {(projectInfo as Record<string, string>).contractor && (
                  <span className="font-mono text-[11px] uppercase tracking-widest text-muted-foreground">
                    {(projectInfo as Record<string, string>).contractor}
                  </span>
                )}
              </div>
              <h1 className="mt-2 font-display text-3xl font-semibold">{project.name}</h1>
              <div className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-sm text-muted-foreground">
                <span className="flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5" /> {project.location ?? "No location"}
                </span>
                <span className="flex items-center gap-1.5">
                  <DollarSign className="h-3.5 w-3.5" />
                  {project.budget ? `$${project.budget.toLocaleString()}` : "--"}
                </span>
                <span className="flex items-center gap-1.5">
                  <Calendar className="h-3.5 w-3.5" />
                  {project.duration_months ? `${project.duration_months} months` : "--"}
                </span>
              </div>
            </div>

            <MembersDialog projectId={project.id}>
              <Button variant="outline" size="sm">
                <Users className="h-4 w-4" /> Team ({project.member_count})
              </Button>
            </MembersDialog>
          </div>

          <nav className="mt-6 flex gap-1 overflow-x-auto">
            {TABS.map((t) => {
              const meta = TAB_META[t];
              const active = tab === t;
              return (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`relative shrink-0 rounded-t-md px-4 py-2.5 text-sm font-medium transition ${
                    active
                      ? "text-foreground"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  <span className="flex items-center gap-1.5">
                    {meta.label}
                    {meta.badge && (
                      <span className="rounded bg-primary/20 px-1.5 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-wider text-primary">
                        {meta.badge}
                      </span>
                    )}
                  </span>
                  {active && (
                    <span className="absolute inset-x-2 bottom-0 h-0.5 rounded-full bg-primary" />
                  )}
                </button>
              );
            })}
          </nav>
        </div>
      </div>

      <main className="mx-auto max-w-7xl px-6 py-8">
        {tab === "overview" && <OverviewTab projectId={project.id} />}
        {tab === "documents" && <DocumentsTab projectId={project.id} />}
        {tab === "reports" && <ReportsTab projectId={project.id} />}
        {tab === "photos" && <PhotosTab projectId={project.id} />}
        {tab === "risks" && <RisksTab projectId={project.id} />}
        {tab === "chat" && <ChatTab projectId={project.id} />}
        {tab === "assistant" && <AssistantTab projectId={project.id} />}
      </main>
    </div>
  );
}
