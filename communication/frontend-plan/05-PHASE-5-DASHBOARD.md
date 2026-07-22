# Phase 5 — Project Dashboard

> The hero view — computed project intelligence with health score, timeline, budget, phase breakdown, and risk summary.

## Overview

This phase rewrites 1 file. The backend does ALL computation server-side and returns a pre-built `DashboardResponse`. This eliminates 100+ lines of client-side dashboard logic (`computeDashboard()` in the old store). The frontend simply renders what the backend provides.

## Steps

### Step 5.1 — Rewrite `src/features/project/OverviewTab.tsx`

Replace `computeDashboard(s, projectId)` with `useDashboard(projectId)` React Query hook.

**Changes:**

#### Imports
```tsx
import { Link } from "@tanstack/react-router";
import { Activity, Calendar, DollarSign, Layers, Sparkles, TrendingUp, AlertTriangle } from "lucide-react";
import { useDashboard } from "@/lib/queries";
import { GanttStrip } from "@/components/GanttStrip";
import { Badge } from "@/components/ui/badge";
import type { DashboardResponse, DashboardPhase } from "@/lib/types";
```

#### Component Body
```tsx
export function OverviewTab({ projectId }: { projectId: string }) {
  const { data: dashboard, isLoading } = useDashboard(projectId);

  if (isLoading) return <DashboardSkeleton />;
  if (!dashboard) return null;

  // No baseline yet → show setup CTA
  if (!dashboard.has_baseline) {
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
          Go to Documents →
        </Link>
      </div>
    );
  }

  const { summary, phase_breakdown, budget_breakdown, risk_summary, has_reports } = dashboard;

  return (
    <div className="space-y-6">
      {!has_reports && (
        <div className="rounded-lg border border-info/30 bg-info/10 p-3 text-sm text-info-foreground/90">
          <strong>Plan-only view.</strong> No progress reports yet — dashboard shows planned baseline.
        </div>
      )}

      {/* 4 Stat Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        <HealthCard score={summary.health_score} />
        <StatusCard
          icon={<TrendingUp className="h-4 w-4" />}
          title="Timeline"
          status={summary.timeline_status}
          color={summary.timeline_color}
        />
        <StatusCard
          icon={<DollarSign className="h-4 w-4" />}
          title="Budget"
          status={summary.budget_status}
          color={summary.budget_color}
        />
        <CurrentPhaseCard
          phase={summary.current_phase}
          total={summary.total_phases}
        />
      </div>

      {/* Phase Timeline Gantt */}
      <section className="glass-card p-5">
        <SectionHeader
          icon={<Layers className="h-4 w-4" />}
          title="Phase Timeline"
          subtitle="Baseline schedule with current phase highlighted"
        />
        <div className="mt-4">
          <GanttStrip
            phases={phase_breakdown.map(mapBackendPhase)}
            currentPhaseId={phase_breakdown.find(p => p.is_current)?.id}
            latestRiskByPhase={buildRiskMap(risk_summary)}
          />
        </div>
      </section>

      {/* Budget Breakdown */}
      <section className="glass-card p-5">
        <SectionHeader
          icon={<DollarSign className="h-4 w-4" />}
          title="Budget by Phase"
          subtitle={`Total: $${dashboard.total_planned_budget.toLocaleString()}`}
        />
        <div className="mt-4 space-y-3">
          {budget_breakdown.map((item) => (
            <BudgetBar key={item.phase_name} item={item} />
          ))}
        </div>
      </section>

      {/* Risk Summary */}
      {risk_summary.some(r => r.risk_level !== null) && (
        <section className="glass-card p-5">
          <SectionHeader
            icon={<AlertTriangle className="h-4 w-4" />}
            title="Risk Summary"
            subtitle="Latest AI risk assessment per phase"
          />
          <div className="mt-4 space-y-2">
            {risk_summary.filter(r => r.risk_level !== null).map((r) => (
              <RiskSummaryRow key={r.phase_id} item={r} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
```

#### Helper Functions
```tsx
// Map backend DashboardPhase → GanttStrip phase format
function mapBackendPhase(p: DashboardPhase) {
  return {
    id: p.id,
    name: p.name,
    orderIndex: p.order_index,
    plannedDurationWeeks: p.planned_duration_weeks,
    plannedBudget: p.planned_budget,
    plannedStartOffsetWeeks: p.planned_start_offset_weeks,
    status: "baseline" as const,
  };
}

// Build risk map for GanttStrip coloring
function buildRiskMap(risks: DashboardResponse["risk_summary"]) {
  // Returns a Map<string, { riskLevel: string }> for GanttStrip
  const map = new Map<string, { riskLevel: string }>();
  for (const r of risks) {
    if (r.risk_level) {
      map.set(r.phase_id, { riskLevel: r.risk_level });
    }
  }
  return map;
}
```

#### BudgetBar Component
```tsx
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
```

#### RiskSummaryRow Component
```tsx
function RiskSummaryRow({ item }: { item: DashboardRiskItem }) {
  const color = item.risk_level === "high"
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
            Δ {item.variance > 0 ? "+" : ""}{item.variance}%
          </span>
        )}
        <Badge className={`${color} border font-medium`} variant="outline">
          {(item.risk_level ?? "none").toUpperCase()}
        </Badge>
      </div>
    </div>
  );
}
```

#### DashboardSkeleton Component
```tsx
function DashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="glass-card h-28 bg-muted/20" />
        ))}
      </div>
      <div className="glass-card h-48 bg-muted/20" />
      <div className="glass-card h-32 bg-muted/20" />
    </div>
  );
}
```

---

## Key Improvement Over Mock

The old mock store had `computeDashboard()` — 60+ lines of client-side logic computing health score, timeline status, budget status, current phase, risk penalties. **All of that is now server-side.** The frontend just renders what the backend provides. This means:

1. Consistent data across all clients
2. No drift between frontend and backend logic
3. Simpler frontend code
4. Easier to update dashboard logic without redeploying frontend

---

## Verification Checklist

- [ ] `npx tsc --noEmit` — zero errors
- [ ] Open project with baseline → Overview tab shows 4 stat cards
- [ ] Health score ring shows correct value (e.g., 62)
- [ ] Timeline status shows "Delayed" (for seeded project)
- [ ] Budget status shows "Over" (for seeded project)
- [ ] Current phase shows correct name and "Phase X of Y"
- [ ] Gantt strip shows all phases with correct colors
- [ ] Budget breakdown shows horizontal bars with amounts
- [ ] Risk summary shows phases with risk levels
- [ ] "Plan-only view" banner when no reports exist
- [ ] "No baseline" CTA when baseline not locked
- [ ] Skeleton loading state during fetch
- [ ] All data comes from backend (no console.log of mock data)
