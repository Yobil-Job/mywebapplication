import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useAuth } from "@/lib/auth-context";
import {
  HardHat, ArrowRight, Sparkles, Shield, BarChart3, MessageSquare,
  FileText, Clock, CheckCircle2, ChevronRight, LayoutGrid, LogOut,
} from "lucide-react";
import { Button } from "@/components/ui/button";

export const Route = createFileRoute("/")({
  component: LandingPage,
});

function LandingPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-blueprint">
      {/* ── Nav ── */}
      <header className="sticky top-0 z-50 border-b border-border/50 bg-background/70 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-[var(--shadow-glow)]">
              <HardHat className="h-5 w-5" strokeWidth={2.5} />
            </div>
            <div>
              <div className="font-display text-lg font-semibold tracking-tight">Sitesense</div>
              <div className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">Construction Intelligence</div>
            </div>
          </Link>
          <div className="flex items-center gap-2">
            {user ? (
              <>
                <Link
                  to="/projects"
                  className="inline-flex items-center gap-1.5 rounded-md px-4 py-2 text-sm font-medium text-muted-foreground transition hover:text-foreground"
                >
                  <LayoutGrid className="h-4 w-4" />
                  My projects
                </Link>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => { logout(); navigate({ to: "/login" }); }}
                >
                  <LogOut className="h-4 w-4" />
                </Button>
              </>
            ) : (
              <>
                <Link to="/login" className="rounded-md px-4 py-2 text-sm font-medium text-muted-foreground transition hover:text-foreground">
                  Sign in
                </Link>
                <Link to="/register" className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition hover:opacity-90">
                  Get started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* ── Hero ── */}
      <section className="relative overflow-hidden px-6 pt-20 pb-24 lg:pt-32 lg:pb-36">
        <div className="pointer-events-none absolute left-1/2 top-0 h-[600px] w-[900px] -translate-x-1/2 rounded-full bg-primary/10 blur-[120px]" />
        <div className="pointer-events-none absolute right-0 top-20 h-[300px] w-[300px] rounded-full bg-accent/15 blur-[100px]" />

        <div className="relative mx-auto max-w-4xl text-center">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-4 py-1.5 text-xs font-medium text-primary">
            <Sparkles className="h-3 w-3" />
            AI-powered construction project intelligence
          </div>

          <h1 className="font-display text-5xl font-bold leading-tight tracking-tight lg:text-7xl">
            Turn contracts and site reports into{" "}
            <span className="text-gradient-primary">live project intelligence.</span>
          </h1>

          <p className="mx-auto mt-6 max-w-2xl text-lg leading-relaxed text-muted-foreground">
            Sitesense reads your baseline plan, compares it to weekly progress reports, and flags
            risk before it hits your critical path — grounded in the actual numbers on your project.
          </p>

          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            {user ? (
              <Link
                to="/projects"
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground shadow-[var(--shadow-glow)] transition hover:opacity-90"
              >
                My projects <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 rounded-lg bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground shadow-[var(--shadow-glow)] transition hover:opacity-90"
                >
                  Start for free <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  to="/login"
                  className="inline-flex items-center gap-2 rounded-lg border border-border bg-surface/60 px-6 py-3 text-sm font-medium text-muted-foreground transition hover:bg-muted hover:text-foreground"
                >
                  Sign in to demo
                </Link>
              </>
            )}
          </div>

          {/* ── Floating stat cards ── */}
          <div className="mx-auto mt-16 grid max-w-3xl grid-cols-3 gap-3">
            <div className="glass-card p-4 text-center">
              <div className="font-display text-2xl font-bold text-primary">AI</div>
              <div className="mt-1 text-xs text-muted-foreground">Extraction</div>
              <div className="text-[10px] text-muted-foreground/60">Contracts to structured baselines</div>
            </div>
            <div className="glass-card p-4 text-center">
              <div className="font-display text-2xl font-bold text-warning">Live</div>
              <div className="mt-1 text-xs text-muted-foreground">Risk Scoring</div>
              <div className="text-[10px] text-muted-foreground/60">Grounded in schedule variance</div>
            </div>
            <div className="glass-card p-4 text-center">
              <div className="font-display text-2xl font-bold text-success">Smart</div>
              <div className="mt-1 text-xs text-muted-foreground">Assistant</div>
              <div className="text-[10px] text-muted-foreground/60">Data-cited project answers</div>
            </div>
          </div>
        </div>
      </section>

      {/* ── Features ── */}
      <section className="px-6 py-20">
        <div className="mx-auto max-w-6xl">
          <div className="mb-12 text-center">
            <h2 className="font-display text-3xl font-bold">Everything you need to track</h2>
            <p className="mt-2 text-muted-foreground">One platform that replaces spreadsheets, scattered docs, and guesswork.</p>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <div key={f.title} className="glass-card group p-6 transition hover:border-primary/40">
                <div className={`mb-4 flex h-10 w-10 items-center justify-center rounded-lg ${f.iconBg}`}>
                  {f.icon}
                </div>
                <h3 className="font-display text-base font-semibold">{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── How it works ── */}
      <section className="px-6 py-20">
        <div className="mx-auto max-w-4xl">
          <div className="mb-12 text-center">
            <h2 className="font-display text-3xl font-bold">How it works</h2>
            <p className="mt-2 text-muted-foreground">From upload to insight in minutes.</p>
          </div>

          <div className="space-y-6">
            {STEPS.map((s, i) => (
              <div key={i} className="glass-card flex items-start gap-5 p-6">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary/15 font-display text-sm font-bold text-primary">
                  {i + 1}
                </div>
                <div>
                  <h3 className="font-display text-base font-semibold">{s.title}</h3>
                  <p className="mt-1 text-sm text-muted-foreground">{s.desc}</p>
                </div>
                <ChevronRight className="ml-auto mt-2 h-4 w-4 text-muted-foreground/40" />
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA ── */}
      <section className="px-6 py-20">
        <div className="glass-card mx-auto max-w-3xl p-10 text-center">
          <h2 className="font-display text-2xl font-bold">Ready to see your project differently?</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Sign up free. Upload your contract and schedule. Get AI-powered risk tracking in minutes.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            {user ? (
              <Link
                to="/projects"
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground shadow-[var(--shadow-glow)] transition hover:opacity-90"
              >
                My projects <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 rounded-lg bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground shadow-[var(--shadow-glow)] transition hover:opacity-90"
                >
                  Create free account <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  to="/login"
                  className="inline-flex items-center gap-2 rounded-lg border border-border bg-surface/60 px-6 py-3 text-sm font-medium text-muted-foreground transition hover:bg-muted hover:text-foreground"
                >
                  Try the demo
                </Link>
              </>
            )}
          </div>
          {!user && (
            <div className="mt-4 font-mono text-[10px] uppercase tracking-widest text-muted-foreground/50">
              No credit card required
            </div>
          )}
        </div>
      </section>

      {/* ── Footer ── */}
      <footer className="border-t border-border/50 px-6 py-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between text-xs text-muted-foreground">
          <div className="flex items-center gap-2">
            <HardHat className="h-4 w-4" />
            <span>Sitesense</span>
          </div>
          <div>AI-powered construction intelligence</div>
        </div>
      </footer>
    </div>
  );
}

const FEATURES = [
  {
    icon: <FileText className="h-5 w-5 text-primary" />,
    iconBg: "bg-primary/15",
    title: "AI Document Extraction",
    desc: "Upload your contract, schedule, BOQ, and budget. GPT-4o extracts a structured baseline with WBS phases, budgets, and milestones.",
  },
  {
    icon: <BarChart3 className="h-5 w-5 text-info" />,
    iconBg: "bg-info/15",
    title: "Live Dashboard",
    desc: "Health score, budget tracking, timeline status, and phase progress — all computed from your actual data in real time.",
  },
  {
    icon: <Shield className="h-5 w-5 text-warning" />,
    iconBg: "bg-warning/15",
    title: "AI Risk Analysis",
    desc: "Every progress report is automatically analyzed for schedule variance, consistency, and cascading impact on downstream phases.",
  },
  {
    icon: <MessageSquare className="h-5 w-5 text-success" />,
    iconBg: "bg-success/15",
    title: "Team Chat",
    desc: "Discuss progress, share updates, and get AI-powered risk notifications pushed directly into the conversation thread.",
  },
  {
    icon: <Clock className="h-5 w-5 text-accent" />,
    iconBg: "bg-accent/15",
    title: "Progress Reports",
    desc: "Contributors submit weekly status with photos and video. Each report triggers automatic risk scoring against the baseline.",
  },
  {
    icon: <CheckCircle2 className="h-5 w-5 text-primary" />,
    iconBg: "bg-primary/15",
    title: "AI Assistant",
    desc: "Ask questions in natural language. The assistant answers from your project data — budgets, risks, phases, and reports.",
  },
];

const STEPS = [
  {
    title: "Create your project",
    desc: "Set the name, budget, duration, and invite your team.",
  },
  {
    title: "Upload core documents",
    desc: "Contract, schedule, BOQ, and budget. Sitesense reads PDFs, Excel, and Word files.",
  },
  {
    title: "AI extracts your baseline",
    desc: "GPT-4o pulls out WBS phases, milestones, budgets, and dates into a structured plan you review.",
  },
  {
    title: "Lock the baseline",
    desc: "Confirm the plan. This becomes the immutable reference for all future progress tracking.",
  },
  {
    title: "Submit progress reports",
    desc: "Team members report weekly status with completion %, photos, and descriptions.",
  },
  {
    title: "AI scores every report",
    desc: "Automatic risk analysis flags variance, inconsistency, and cascading schedule impact.",
  },
];
