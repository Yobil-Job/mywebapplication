import { createFileRoute, Link, redirect, useNavigate } from "@tanstack/react-router";
import { useState, useMemo } from "react";
import { toast } from "sonner";
import {
  MapPin, Plus, DollarSign, Calendar, ArrowUpRight, ArrowRight,
  Loader2, HardHat, Users, FileText, Building2, FolderOpen, Sparkles,
  Zap, BarChart3, MessageSquare,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { getToken } from "@/lib/api";
import { useProjects, useCreateProject } from "@/lib/queries";
import type { ProjectListItem } from "@/lib/types";
import { AppHeader } from "@/components/AppHeader";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

export const Route = createFileRoute("/projects/")({
  beforeLoad: () => {
    if (!getToken()) throw redirect({ to: "/login" });
  },
  head: () => ({
    meta: [
      { title: "Projects — Sitesense" },
      { name: "description", content: "Your active construction projects." },
    ],
  }),
  component: ProjectsPage,
});

function ProjectsPage() {
  const { user } = useAuth();
  const { data: projects = [], isLoading } = useProjects();
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  const stats = useMemo(() => {
    const totalBudget = projects.reduce((sum, p) => sum + (p.budget ?? 0), 0);
    const activeCount = projects.filter((p) => p.status === "active").length;
    return { totalBudget, activeCount };
  }, [projects]);

  if (!user) return null;

  return (
    <div className="min-h-screen bg-blueprint">
      <AppHeader />
      <main className="mx-auto max-w-7xl px-6 py-10">

        {/* ── Header + Stats Row ── */}
        <div className="mb-8 grid grid-cols-1 gap-4 lg:grid-cols-3">
          {/* Welcome card */}
          <div className="lg:col-span-1 glass-card relative overflow-hidden p-6">
            <div className="pointer-events-none absolute -right-20 -top-20 h-56 w-56 rounded-full bg-primary/10 blur-3xl" />
            <div className="relative">
              <div className="font-mono text-[11px] uppercase tracking-[0.2em] text-muted-foreground">
                Workspace
              </div>
              <h1 className="mt-1 font-display text-2xl font-semibold">
                {user.name}
              </h1>
              <p className="mt-1 text-sm text-muted-foreground">
                {isLoading ? (
                  <Skeleton className="inline-block h-4 w-48" />
                ) : (
                  <>
                    {projects.length} {projects.length === 1 ? "project" : "projects"} — signed in as{" "}
                    <span className="text-foreground">{user.role}</span>
                  </>
                )}
              </p>
              {user.role === "owner" && (
                <Button size="lg" className="mt-4" onClick={() => setOpen(true)}>
                  <Plus className="h-4 w-4" /> New project
                </Button>
              )}
            </div>
          </div>

          {/* Total budget */}
          <div className="glass-card flex items-center gap-4 p-5">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <Building2 className="h-6 w-6" />
            </div>
            <div>
              <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">Total budget</div>
              <div className="font-display text-2xl font-bold">
                {isLoading ? <Skeleton className="inline-block h-7 w-28" /> : formatBudget(stats.totalBudget)}
              </div>
              <div className="text-[11px] text-muted-foreground/60">
                {projects.length} project{projects.length !== 1 ? "s" : ""}
              </div>
            </div>
          </div>

          {/* Active projects */}
          <div className="glass-card flex items-center gap-4 p-5">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-success/15 text-success">
              <Zap className="h-6 w-6" />
            </div>
            <div>
              <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">Active</div>
              <div className="font-display text-2xl font-bold">
                {isLoading ? <Skeleton className="inline-block h-7 w-16" /> : stats.activeCount}
              </div>
              <div className="text-[11px] text-muted-foreground/60">
                of {projects.length} total
              </div>
            </div>
          </div>
        </div>

        {/* ── Section header ── */}
        {!isLoading && (
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="font-display text-lg font-semibold">Your projects</h2>
              <p className="text-xs text-muted-foreground">Click a project to open its dashboard.</p>
            </div>
          </div>
        )}

        {/* ── Content ── */}
        {isLoading ? (
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <div key={i} className="glass-card overflow-hidden">
                <div className="h-1.5 bg-muted animate-pulse" />
                <div className="p-5 space-y-4">
                  <Skeleton className="h-5 w-24" />
                  <Skeleton className="h-6 w-48" />
                  <Skeleton className="h-4 w-32" />
                  <div className="grid grid-cols-3 gap-3 pt-4 border-t border-border">
                    <Skeleton className="h-10" />
                    <Skeleton className="h-10" />
                    <Skeleton className="h-10" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : projects.length === 0 ? (
          <EmptyState onCreate={() => setOpen(true)} canCreate={user.role === "owner"} />
        ) : (
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
            {projects.map((p) => (
              <ProjectCard
                key={p.id}
                project={p}
                onOpen={() => navigate({ to: "/projects/$id", params: { id: p.id } })}
              />
            ))}
          </div>
        )}

        {/* ── Dialog ── */}
        {user.role === "owner" && (
          <Dialog open={open} onOpenChange={setOpen}>
            <NewProjectDialog onCreate={() => setOpen(false)} />
          </Dialog>
        )}
      </main>
    </div>
  );
}

/* ── Project Card ── */
function ProjectCard({ project, onOpen }: { project: ProjectListItem; onOpen: () => void }) {
  const ageDays = Math.floor(
    (Date.now() - new Date(project.created_at).getTime()) / 86400000,
  );

  return (
    <div className="glass-card group relative overflow-hidden transition hover:border-primary/50 hover:shadow-[var(--shadow-glow)]">
      {/* Top accent strip */}
      <div className="h-1 bg-gradient-to-r from-primary/60 via-primary to-primary/60 opacity-0 transition group-hover:opacity-100" />

      <div className="p-5">
        {/* Header */}
        <div className="flex items-start justify-between">
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <Badge
                variant="outline"
                className={
                  project.status === "active"
                    ? "border-success/40 bg-success/10 text-success"
                    : "border-muted text-muted-foreground"
                }
              >
                {project.status}
              </Badge>
              <Badge variant="outline" className="capitalize">
                {project.role}
              </Badge>
            </div>
            <button onClick={onOpen} className="mt-3 block text-left">
              <h3 className="truncate font-display text-lg font-semibold transition group-hover:text-primary">
                {project.name}
              </h3>
            </button>
            <div className="mt-1 flex items-center gap-1.5 text-xs text-muted-foreground">
              <MapPin className="h-3 w-3" /> {project.location || "No location"}
            </div>
          </div>

          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
            <HardHat className="h-5 w-5" />
          </div>
        </div>

        {/* Stats row */}
        <div className="mt-4 grid grid-cols-3 gap-3 border-t border-border pt-4 text-xs">
          <Stat
            icon={<DollarSign className="h-3 w-3" />}
            label="Budget"
            value={formatBudget(project.budget)}
          />
          <Stat
            icon={<Calendar className="h-3 w-3" />}
            label="Duration"
            value={project.duration_months ? `${project.duration_months} mo` : "--"}
          />
          <Stat
            icon={<ArrowUpRight className="h-3 w-3" />}
            label="Created"
            value={`${ageDays}d ago`}
          />
        </div>

        {/* Per-project quick actions */}
        <div className="mt-4 grid grid-cols-3 gap-2 border-t border-border pt-4">
          <CardAction
            icon={<FileText className="h-3.5 w-3.5" />}
            label="Docs"
            onClick={onOpen}
          />
          <CardAction
            icon={<BarChart3 className="h-3.5 w-3.5" />}
            label="Dashboard"
            onClick={onOpen}
          />
          <CardAction
            icon={<MessageSquare className="h-3.5 w-3.5" />}
            label="Chat"
            onClick={onOpen}
          />
        </div>

        {/* Open link */}
        <button
          onClick={onOpen}
          className="mt-3 flex w-full items-center justify-between rounded-md px-3 py-2 text-xs font-medium text-muted-foreground transition hover:bg-muted hover:text-foreground"
        >
          Open project
          <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  );
}

/* ── Stat ── */
function Stat({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div>
      <div className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-muted-foreground">
        {icon} {label}
      </div>
      <div className="mt-0.5 font-mono text-sm font-semibold">{value}</div>
    </div>
  );
}

/* ── Card Action ── */
function CardAction({ icon, label, onClick }: { icon: React.ReactNode; label: string; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="flex flex-col items-center gap-1 rounded-md border border-border/50 bg-surface/40 px-2 py-2 text-[11px] text-muted-foreground transition hover:border-primary/40 hover:bg-primary/10 hover:text-primary"
    >
      {icon}
      <span>{label}</span>
    </button>
  );
}

/* ── Empty State ── */
function EmptyState({ onCreate, canCreate }: { onCreate: () => void; canCreate: boolean }) {
  return (
    <div className="relative overflow-hidden rounded-2xl border border-dashed border-border bg-surface/40 px-10 py-20 text-center">
      <div className="pointer-events-none absolute -left-20 -top-20 h-60 w-60 rounded-full bg-primary/8 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-16 -right-16 h-48 w-48 rounded-full bg-accent/10 blur-3xl" />

      <div className="relative mx-auto max-w-md">
        <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-primary shadow-[var(--shadow-glow)]">
          <HardHat className="h-8 w-8" />
        </div>
        <h3 className="font-display text-2xl font-bold">Start your first project</h3>
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
          Create a project, upload your contract and schedule, and let Sitesense
          extract your baseline automatically.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          {canCreate && (
            <Button size="lg" onClick={onCreate}>
              <Plus className="h-4 w-4" /> Create project
            </Button>
          )}
          <Button size="lg" variant="outline" asChild>
            <Link to="/login">Sign in with demo account</Link>
          </Button>
        </div>
        <p className="mt-4 font-mono text-[10px] uppercase tracking-widest text-muted-foreground/50">
          owner@demo.com / pass123
        </p>
      </div>
    </div>
  );
}

/* ── New Project Dialog ── */
function NewProjectDialog({ onCreate }: { onCreate: () => void }) {
  const [name, setName] = useState("");
  const [location, setLocation] = useState("");
  const [budget, setBudget] = useState("");
  const [duration, setDuration] = useState("");
  const createProject = useCreateProject();
  const navigate = useNavigate();

  function submit(e: React.FormEvent) {
    e.preventDefault();
    createProject.mutate(
      {
        name,
        location: location || undefined,
        budget: Number(budget) || undefined,
        duration_months: Number(duration) || undefined,
      },
      {
        onSuccess: (project) => {
          toast.success("Project created");
          onCreate();
          navigate({ to: "/projects/$id", params: { id: project.id } });
        },
        onError: (err) => {
          toast.error(err.message || "Failed to create project");
        },
      },
    );
  }

  return (
    <DialogContent className="sm:max-w-lg">
      <DialogHeader>
        <DialogTitle>New project</DialogTitle>
      </DialogHeader>
      <form onSubmit={submit} className="space-y-4">
        <div className="space-y-2">
          <Label>Project name</Label>
          <Input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Marina Bay Tower B"
          />
        </div>
        <div className="space-y-2">
          <Label>Location</Label>
          <Input
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="Doha, Qatar"
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-2">
            <Label>Budget (USD)</Label>
            <Input
              type="number"
              value={budget}
              onChange={(e) => setBudget(e.target.value)}
              placeholder="18500000"
            />
          </div>
          <div className="space-y-2">
            <Label>Duration (months)</Label>
            <Input
              type="number"
              value={duration}
              onChange={(e) => setDuration(e.target.value)}
              placeholder="14"
            />
          </div>
        </div>
        <DialogFooter>
          <Button type="submit" size="lg" className="w-full" disabled={createProject.isPending}>
            {createProject.isPending ? (
              <><Loader2 className="mr-1 h-4 w-4 animate-spin" /> Creating...</>
            ) : (
              "Create project"
            )}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  );
}

/* ── Helpers ── */
function formatBudget(value: number | null): string {
  if (!value) return "--";
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `$${(value / 1_000).toFixed(0)}K`;
  return `$${value.toLocaleString()}`;
}
