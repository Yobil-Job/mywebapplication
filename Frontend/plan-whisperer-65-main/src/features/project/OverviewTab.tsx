import { Link } from "@tanstack/react-router";
import {
  Activity, Calendar, DollarSign, Layers, Sparkles, TrendingUp, AlertTriangle,
  Clock, Users, FileText, BarChart3, PieChart as PieIcon,
} from "lucide-react";
import { useDashboard, useBaseline, useAnalytics } from "@/lib/queries";
import { GanttStrip } from "@/components/GanttStrip";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Bar, BarChart, Pie, PieChart, Area, AreaChart,
  XAxis, YAxis, CartesianGrid, Cell, ResponsiveContainer, Legend, Tooltip,
} from "recharts";
import type { DashboardBudgetItem, DashboardRiskItem, GanttPhase, RiskMap } from "@/lib/types";

const RISK_COLORS: Record<string, string> = { high: "oklch(0.62 0.22 25)", medium: "oklch(0.8 0.15 80)", low: "oklch(0.72 0.16 155)" };
const PHASE_PALETTE = ["oklch(0.7 0.14 250)", "oklch(0.65 0.16 160)", "oklch(0.78 0.14 65)", "oklch(0.6 0.15 280)", "oklch(0.7 0.12 190)", "oklch(0.62 0.2 0)", "oklch(0.65 0.14 140)", "oklch(0.78 0.13 90)", "oklch(0.58 0.16 310)", "oklch(0.65 0.12 230)"];

export function OverviewTab({ projectId }: { projectId: string }) {
  const { data: dashboard, isLoading } = useDashboard(projectId);
  const { data: baseline } = useBaseline(projectId);
  const { data: analytics } = useAnalytics(projectId);

  if (isLoading) return <DashboardSkeleton />;
  if (!dashboard) return null;

  if (!baseline && !dashboard.has_baseline) {
    return (
      <div className="glass-card p-10 text-center">
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-primary/15 text-primary">
          <Sparkles className="h-6 w-6" />
        </div>
        <h2 className="font-display text-xl font-semibold">Set up your baseline</h2>
        <p className="mx-auto mt-2 max-w-md text-sm text-muted-foreground">
          Upload your contract, schedule, BOQ, and budget on the Documents tab.
          Sitesense will extract a draft plan for you to review and lock in as the baseline.
        </p>
        <Link
          to="/projects/$id"
          params={{ id: projectId }}
          search={{ tab: "documents" }}
          className="mt-6 inline-flex items-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
        >
          Go to Documents {">"}
        </Link>
      </div>
    );
  }

  const { summary, phase_breakdown, budget_breakdown, risk_summary, has_reports } = dashboard;

  const riskMap = new Map<string, RiskMap>();
  for (const r of risk_summary) riskMap.set(r.phase_id, { risk_level: r.risk_level });

  const ganttPhases: GanttPhase[] = phase_breakdown.map((p) => ({
    id: p.id, name: p.name, order_index: p.order_index,
    planned_duration_weeks: p.planned_duration_weeks, planned_budget: p.planned_budget,
    planned_start_offset_weeks: p.planned_start_offset_weeks,
  }));

  const riskDist = analytics?.risk_distribution ?? { high: 0, medium: 0, low: 0 };
  const riskPieData = [
    { name: "High", value: riskDist.high, fill: RISK_COLORS.high },
    { name: "Medium", value: riskDist.medium, fill: RISK_COLORS.medium },
    { name: "Low", value: riskDist.low, fill: RISK_COLORS.low },
  ].filter((d) => d.value > 0);

  const budgetChartData = budget_breakdown.map((b, i) => ({
    name: b.phase_name.length > 16 ? b.phase_name.slice(0, 14) + "..." : b.phase_name,
    budget: b.planned_budget,
    fill: PHASE_PALETTE[i % PHASE_PALETTE.length],
  }));

  const phaseProgressData = (analytics?.phase_progress ?? []).map((p) => ({
    name: p.phase_name.length > 14 ? p.phase_name.slice(0, 12) + "..." : p.phase_name,
    expected: p.expected_percent,
    reported: p.reported_percent ?? 0,
  }));

  return (
    <div className="space-y-6">
      {!has_reports && (
        <div className="rounded-lg border border-info/30 bg-info/10 p-3 text-sm text-info-foreground/90">
          <strong>Plan-only view.</strong> No progress reports yet -- dashboard shows planned baseline.
        </div>
      )}

      {/* ── Key Metrics Row ── */}
      {analytics && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <MetricCard
            icon={<Clock className="h-4 w-4" />}
            label="Days Remaining"
            value={String(analytics.days_remaining)}
            sub={analytics.total_days > 0 ? `of ${analytics.total_days} total` : undefined}
            color="text-info"
          />
          <MetricCard
            icon={<DollarSign className="h-4 w-4" />}
            label="Total Budget"
            value={`$${(analytics.total_budget / 1000).toFixed(0)}k`}
            sub={`${analytics.report_count} report${analytics.report_count !== 1 ? "s" : ""}`}
            color="text-primary"
          />
          <MetricCard
            icon={<Users className="h-4 w-4" />}
            label="Team Size"
            value={String(analytics.team_size)}
            sub={`${analytics.total_risks} risk assessment${analytics.total_risks !== 1 ? "s" : ""}`}
            color="text-success"
          />
          <MetricCard
            icon={<BarChart3 className="h-4 w-4" />}
            label="Timeline"
            value={`${analytics.timeline_percent}%`}
            sub={`Day ${analytics.days_elapsed} of ${analytics.total_days}`}
            color="text-warning"
          />
        </div>
      )}

      {/* ── Status Cards ── */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        <HealthCard score={summary.health_score} />
        <StatusCard icon={<TrendingUp className="h-4 w-4" />} title="Timeline" status={summary.timeline_status} />
        <StatusCard icon={<DollarSign className="h-4 w-4" />} title="Budget" status={summary.budget_status} />
        <CurrentPhaseCard
          name={summary.current_phase?.name ?? "--"}
          phaseXofY={summary.current_phase?.phase_x_of_y ?? "No phases"}
        />
      </div>

      {/* ── Charts Row: Budget Bar + Risk Donut ── */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <section className="glass-card p-5 lg:col-span-2">
          <SectionHeader icon={<DollarSign className="h-4 w-4" />} title="Budget by Phase" subtitle={`Total: $${dashboard.total_planned_budget.toLocaleString()}`} />
          <div className="mt-4 h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={budgetChartData} layout="vertical" margin={{ left: 10, right: 20, top: 5, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="oklch(0.32 0.03 250)" horizontal={false} />
                <XAxis type="number" tick={{ fill: "oklch(0.65 0.03 250)", fontSize: 11 }} tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}k`} />
                <YAxis type="category" dataKey="name" width={110} tick={{ fill: "oklch(0.75 0.03 250)", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "oklch(0.2 0.03 250)", border: "1px solid oklch(0.35 0.03 250)", borderRadius: "8px", fontSize: 12 }} />
                <Bar dataKey="budget" radius={[0, 4, 4, 0]} barSize={20}>
                  {budgetChartData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="glass-card p-5">
          <SectionHeader icon={<PieIcon className="h-4 w-4" />} title="Risk Distribution" subtitle={`${analytics?.total_risks ?? 0} total assessments`} />
          <div className="mt-4 flex h-[260px] items-center justify-center">
            {riskPieData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={riskPieData} cx="50%" cy="50%" innerRadius={55} outerRadius={85} paddingAngle={4} dataKey="value">
                    {riskPieData.map((entry, i) => (
                      <Cell key={i} fill={entry.fill} stroke="transparent" />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ background: "oklch(0.2 0.03 250)", border: "1px solid oklch(0.35 0.03 250)", borderRadius: "8px", fontSize: 12 }} />
                  <Legend iconType="circle" iconSize={8} formatter={(value: string) => <span className="text-xs text-muted-foreground">{value}</span>} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-center text-sm text-muted-foreground">No risk data yet</div>
            )}
          </div>
        </section>
      </div>

      {/* ── Phase Timeline ── */}
      <section className="glass-card p-5">
        <SectionHeader icon={<Layers className="h-4 w-4" />} title="Phase Timeline" subtitle="Baseline schedule with current phase highlighted" />
        <div className="mt-4">
          <GanttStrip phases={ganttPhases} currentPhaseId={phase_breakdown.find((p) => p.is_current)?.id} latestRiskByPhase={riskMap} />
        </div>
      </section>

      {/* ── Phase Progress Grid ── */}
      {phaseProgressData.length > 0 && (
        <section className="glass-card p-5">
          <SectionHeader icon={<Activity className="h-4 w-4" />} title="Phase Progress" subtitle="Expected vs reported completion per phase" />
          <div className="mt-4 h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={phaseProgressData} margin={{ left: 0, right: 20, top: 5, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="oklch(0.32 0.03 250)" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: "oklch(0.65 0.03 250)", fontSize: 10 }} interval={0} angle={-25} textAnchor="end" height={60} />
                <YAxis tick={{ fill: "oklch(0.65 0.03 250)", fontSize: 11 }} domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} />
                <Tooltip contentStyle={{ background: "oklch(0.2 0.03 250)", border: "1px solid oklch(0.35 0.03 250)", borderRadius: "8px", fontSize: 12 }} />
                <Legend iconType="circle" iconSize={8} formatter={(value: string) => <span className="text-xs text-muted-foreground">{value}</span>} />
                <Bar name="Expected" dataKey="expected" fill="oklch(0.55 0.03 250)" radius={[3, 3, 0, 0]} barSize={16} />
                <Bar name="Reported" dataKey="reported" fill="oklch(0.78 0.16 65)" radius={[3, 3, 0, 0]} barSize={16} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {/* ── Timeline Area Chart ── */}
      {has_reports && phaseProgressData.some((p) => p.reported > 0) && (
        <section className="glass-card p-5">
          <SectionHeader icon={<TrendingUp className="h-4 w-4" />} title="Progress Trend" subtitle="Expected vs reported completion across phases" />
          <div className="mt-4 h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={phaseProgressData} margin={{ left: 0, right: 20, top: 5, bottom: 5 }}>
                <defs>
                  <linearGradient id="gradExpected" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="oklch(0.55 0.03 250)" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="oklch(0.55 0.03 250)" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gradReported" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="oklch(0.78 0.16 65)" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="oklch(0.78 0.16 65)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="oklch(0.32 0.03 250)" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: "oklch(0.65 0.03 250)", fontSize: 10 }} interval={0} angle={-25} textAnchor="end" height={60} />
                <YAxis tick={{ fill: "oklch(0.65 0.03 250)", fontSize: 11 }} domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} />
                <Tooltip contentStyle={{ background: "oklch(0.2 0.03 250)", border: "1px solid oklch(0.35 0.03 250)", borderRadius: "8px", fontSize: 12 }} />
                <Legend iconType="circle" iconSize={8} formatter={(value: string) => <span className="text-xs text-muted-foreground">{value}</span>} />
                <Area name="Expected" type="monotone" dataKey="expected" stroke="oklch(0.55 0.03 250)" fill="url(#gradExpected)" strokeWidth={2} />
                <Area name="Reported" type="monotone" dataKey="reported" stroke="oklch(0.78 0.16 65)" fill="url(#gradReported)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {/* ── Risk Summary ── */}
      {risk_summary.some((r) => r.risk_level !== null) && (
        <section className="glass-card p-5">
          <SectionHeader icon={<AlertTriangle className="h-4 w-4" />} title="Risk Summary" subtitle="Latest AI risk assessment per phase" />
          <div className="mt-4 space-y-2">
            {risk_summary.filter((r) => r.risk_level !== null).map((r) => (
              <RiskSummaryRow key={r.phase_id} item={r} />
            ))}
          </div>
        </section>
      )}

      {/* ── Recent Activity ── */}
      {analytics && analytics.recent_reports.length > 0 && (
        <section className="glass-card p-5">
          <SectionHeader icon={<FileText className="h-4 w-4" />} title="Recent Activity" subtitle="Latest progress reports" />
          <div className="mt-4 space-y-2">
            {analytics.recent_reports.map((r) => (
              <div key={r.id} className="flex items-center justify-between rounded-md border border-border bg-surface/60 px-3 py-2">
                <div className="flex items-center gap-3">
                  <div className="flex h-7 w-7 items-center justify-center rounded-full bg-primary/15 text-primary">
                    <FileText className="h-3.5 w-3.5" />
                  </div>
                  <div>
                    <span className="text-sm font-medium">{r.period_label}</span>
                    <span className="ml-2 text-xs text-muted-foreground">{r.reported_percent_complete}% complete</span>
                  </div>
                </div>
                <span className="font-mono text-[10px] text-muted-foreground">
                  {new Date(r.submitted_at).toLocaleDateString()}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

function MetricCard({ icon, label, value, sub, color }: { icon: React.ReactNode; label: string; value: string; sub?: string; color: string }) {
  return (
    <div className="glass-card p-4">
      <div className={`flex items-center gap-1.5 text-xs uppercase tracking-wider text-muted-foreground`}>
        <span className={color}>{icon}</span> {label}
      </div>
      <div className={`mt-2 font-display text-2xl font-bold ${color}`}>{value}</div>
      {sub && <div className="mt-0.5 text-[11px] text-muted-foreground">{sub}</div>}
    </div>
  );
}

function BudgetBar({ item }: { item: DashboardBudgetItem }) {
  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-xs">
        <span className="font-medium">{item.phase_name}</span>
        <span className="font-mono text-muted-foreground">
          ${item.planned_budget.toLocaleString()} ({item.budget_percent.toFixed(1)}%)
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-surface">
        <div
          className="h-full rounded-full bg-gradient-to-r from-primary/80 to-primary"
          style={{ width: `${item.budget_percent}%` }}
        />
      </div>
    </div>
  );
}

function RiskSummaryRow({ item }: { item: DashboardRiskItem }) {
  const color =
    item.risk_level === "high"
      ? "bg-destructive/15 text-destructive border-destructive/40"
      : item.risk_level === "medium"
        ? "bg-warning/15 text-warning border-warning/40"
        : "bg-success/15 text-success border-success/40";

  return (
    <div className="flex items-center justify-between rounded-md border border-border bg-surface/60 px-3 py-2">
      <span className="text-sm font-medium">{item.phase_name}</span>
      <div className="flex items-center gap-3">
        {item.variance !== null && (
          <span className="font-mono text-xs text-muted-foreground">
            {item.variance > 0 ? "+" : ""}{item.variance}%
          </span>
        )}
        <Badge className={`${color} border font-medium`} variant="outline">
          {(item.risk_level ?? "none").toUpperCase()}
        </Badge>
      </div>
    </div>
  );
}

function SectionHeader({ icon, title, subtitle }: { icon: React.ReactNode; title: string; subtitle?: string }) {
  return (
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary/15 text-primary">{icon}</div>
        <div>
          <h3 className="font-display font-semibold">{title}</h3>
          {subtitle && <p className="text-xs text-muted-foreground">{subtitle}</p>}
        </div>
      </div>
    </div>
  );
}

function HealthCard({ score }: { score: number | null }) {
  const size = 78;
  const stroke = 6;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const value = score ?? 0;
  const offset = c - (value / 100) * c;
  const color =
    score === null
      ? "oklch(0.5 0.03 250)"
      : score >= 80
        ? "var(--color-success)"
        : score >= 50
          ? "var(--color-warning)"
          : "var(--color-destructive)";

  return (
    <div className="glass-card flex items-center gap-4 p-5">
      <svg width={size} height={size}>
        <circle cx={size / 2} cy={size / 2} r={r} strokeWidth={stroke} stroke="oklch(0.32 0.03 250)" fill="none" />
        {score !== null && (
          <circle
            cx={size / 2} cy={size / 2} r={r} strokeWidth={stroke} stroke={color}
            strokeLinecap="round" fill="none" strokeDasharray={c} strokeDashoffset={offset}
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
          />
        )}
        <text x="50%" y="52%" textAnchor="middle" dominantBaseline="middle" className="fill-foreground font-display text-lg font-semibold">
          {score === null ? "--" : score}
        </text>
      </svg>
      <div>
        <div className="flex items-center gap-1.5 text-xs uppercase tracking-wider text-muted-foreground">
          <Activity className="h-3 w-3" /> Health Score
        </div>
        <div className="mt-1 font-display text-sm font-semibold">
          {score === null ? "Awaiting reports" : score >= 80 ? "Healthy" : score >= 50 ? "Watch closely" : "Critical"}
        </div>
      </div>
    </div>
  );
}

function StatusCard({ icon, title, status }: { icon: React.ReactNode; title: string; status: string }) {
  const meta: Record<string, { label: string; className: string }> = {
    "On Track": { label: "On Track", className: "bg-success/15 text-success" },
    "At Risk": { label: "At Risk", className: "bg-warning/15 text-warning" },
    Delayed: { label: "Delayed", className: "bg-destructive/15 text-destructive" },
    Under: { label: "Under", className: "bg-success/15 text-success" },
    "On Budget": { label: "On Budget", className: "bg-success/15 text-success" },
    Over: { label: "Over", className: "bg-destructive/15 text-destructive" },
    Normal: { label: "Normal", className: "bg-success/15 text-success" },
    Warning: { label: "Warning", className: "bg-warning/15 text-warning" },
  };
  const m = meta[status] ?? { label: status, className: "bg-muted text-muted-foreground" };

  return (
    <div className="glass-card p-5">
      <div className="flex items-center gap-1.5 text-xs uppercase tracking-wider text-muted-foreground">
        {icon} {title}
      </div>
      <Badge className={`${m.className} mt-3 border-0 font-medium`}>{m.label}</Badge>
    </div>
  );
}

function CurrentPhaseCard({ name, phaseXofY }: { name: string; phaseXofY: string }) {
  return (
    <div className="glass-card p-5">
      <div className="flex items-center gap-1.5 text-xs uppercase tracking-wider text-muted-foreground">
        <Calendar className="h-3 w-3" /> Current Phase
      </div>
      <div className="mt-2 truncate font-display font-semibold">{name}</div>
      <div className="mt-1 font-mono text-xs text-muted-foreground">{phaseXofY}</div>
    </div>
  );
}

function DashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {[1, 2, 3, 4].map((i) => <div key={i} className="glass-card h-24 bg-muted/20" />)}
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {[1, 2, 3, 4].map((i) => <div key={i} className="glass-card h-28 bg-muted/20" />)}
      </div>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="glass-card h-72 bg-muted/20 lg:col-span-2" />
        <div className="glass-card h-72 bg-muted/20" />
      </div>
      <div className="glass-card h-48 bg-muted/20" />
    </div>
  );
}
