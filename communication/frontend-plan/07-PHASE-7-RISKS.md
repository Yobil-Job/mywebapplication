# Phase 7 — Risk Management

> View AI-generated risk assessments, filter and sort, drill into phase risk details.

## Overview

This phase rewrites 1 file. The risks tab shows all AI-generated risk assessments across all reports. Each report submission triggers a risk analysis, and these results accumulate in this view. The backend does all the AI analysis server-side — the frontend just renders the list.

## Steps

### Step 7.1 — Rewrite `src/features/project/RisksTab.tsx`

Replace mock data with React Query hooks.

**Changes:**

#### Imports
```tsx
import { useState } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, Filter, SortAsc, SortDesc } from "lucide-react";
import { useRiskAssessments } from "@/lib/queries";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import type { RiskAssessmentItem } from "@/lib/types";
```

#### RisksTab Component
```tsx
type SortKey = "submitted_at" | "risk_level";

export function RisksTab({ projectId }: { projectId: string }) {
  const { data: risks = [], isLoading } = useRiskAssessments(projectId);
  const [filterLevel, setFilterLevel] = useState<string>("all");
  const [sortKey, setSortKey] = useState<SortKey>("submitted_at");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  const sorted = risks
    .filter((r) => filterLevel === "all" || r.risk_level === filterLevel)
    .sort((a, b) => {
      if (sortKey === "risk_level") {
        const order = { high: 0, medium: 1, low: 2 };
        const diff = (order[a.risk_level] ?? 3) - (order[b.risk_level] ?? 3);
        return sortDir === "asc" ? diff : -diff;
      }
      const dateDiff = new Date(a.submitted_at).getTime() - new Date(b.submitted_at).getTime();
      return sortDir === "asc" ? dateDiff : -dateDiff;
    });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-display text-xl font-semibold">Risk Assessments</h2>
          <p className="text-sm text-muted-foreground">
            AI-generated risk analysis for each progress report.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Select value={filterLevel} onValueChange={setFilterLevel}>
            <SelectTrigger className="w-[130px]"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All levels</SelectItem>
              <SelectItem value="high">High</SelectItem>
              <SelectItem value="medium">Medium</SelectItem>
              <SelectItem value="low">Low</SelectItem>
            </SelectContent>
          </Select>
          <button
            onClick={() => setSortDir((d) => d === "asc" ? "desc" : "asc")}
            className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-border hover:bg-muted"
          >
            {sortDir === "asc" ? <SortAsc className="h-4 w-4" /> : <SortDesc className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {isLoading ? (
        <RisksSkeleton />
      ) : sorted.length === 0 ? (
        <div className="glass-card p-10 text-center text-sm text-muted-foreground">
          {filterLevel !== "all" ? "No risks at this level." : "No risk assessments yet. Submit a progress report to trigger AI analysis."}
        </div>
      ) : (
        <div className="space-y-3">
          {sorted.map((risk) => (
            <RiskCard key={risk.id} risk={risk} />
          ))}
        </div>
      )}
    </div>
  );
}
```

#### RiskCard Component
```tsx
function RiskCard({ risk }: { risk: RiskAssessmentItem }) {
  const [open, setOpen] = useState(false);

  const levelColor =
    risk.risk_level === "high"
      ? "bg-destructive/15 text-destructive border-destructive/40"
      : risk.risk_level === "medium"
        ? "bg-warning/15 text-warning border-warning/40"
        : "bg-success/15 text-success border-success/40";

  return (
    <div className="glass-card overflow-hidden">
      <button onClick={() => setOpen((v) => !v)} className="flex w-full items-start gap-4 p-4 text-left">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-warning/15">
          <AlertTriangle className="h-5 w-5 text-warning" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium">{risk.phase_name}</span>
            <Badge className={`${levelColor} border font-medium`} variant="outline">
              {(risk.risk_level ?? "none").toUpperCase()}
            </Badge>
          </div>
          <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">
            {risk.summary}
          </p>
          <div className="mt-2 flex items-center gap-3 text-xs text-muted-foreground">
            <span>{risk.report_period_label}</span>
            <span>·</span>
            <span>{new Date(risk.submitted_at).toLocaleDateString()}</span>
          </div>
        </div>
        <div className="shrink-0 pt-1">
          {open ? <ChevronUp className="h-4 w-4 text-muted-foreground" /> : <ChevronDown className="h-4 w-4 text-muted-foreground" />}
        </div>
      </button>

      {open && (
        <div className="border-t border-border bg-surface/40 p-4 text-sm">
          <DetailBlock label="Risk summary" text={risk.summary} />
          {risk.basis && <DetailBlock label="Analysis basis" text={risk.basis} />}
          {risk.basis_rationale && <DetailBlock label="Rationale" text={risk.basis_rationale} />}
          {risk.basis_sources && <DetailBlock label="Data sources" text={risk.basis_sources} />}
          {risk.corrective_actions && <DetailBlock label="Corrective actions" text={risk.corrective_actions} />}
          <div className="mt-3 flex gap-4 text-xs text-muted-foreground">
            {risk.overall_confidence !== null && (
              <span>Confidence: {(risk.overall_confidence * 100).toFixed(0)}%</span>
            )}
            {risk.variance !== null && (
              <span>Variance: {risk.variance > 0 ? "+" : ""}{risk.variance}%</span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function DetailBlock({ label, text }: { label: string; text: string }) {
  return (
    <div className="mt-2 first:mt-0">
      <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
      <p className="mt-0.5 whitespace-pre-wrap">{text}</p>
    </div>
  );
}

function RisksSkeleton() {
  return (
    <div className="space-y-3 animate-pulse">
      {[1, 2, 3].map((i) => (
        <div key={i} className="glass-card h-24 bg-muted/20" />
      ))}
    </div>
  );
}
```

---

## How Risks Are Generated

1. Contributor submits a progress report (Phase 6)
2. Backend runs `run_risk_analysis(report)` immediately after report creation
3. AI (GPT-4o) analyzes: schedule variance, budget variance, completion %, report text
4. Returns: risk_level, summary, basis, corrective_actions, confidence, risk_class
5. Backend stores result in `risk_assessments` table
6. Frontend `useRiskAssessments()` fetches all risks for the project
7. User sees all risks sorted by date or filtered by level

---

## Verification Checklist

- [ ] `npx tsc --noEmit` — zero errors
- [ ] Risks tab shows "No risk assessments yet" when no reports submitted
- [ ] After submitting a report (Phase 6): risk appears in the list
- [ ] Risk card shows: phase name, risk level badge (color-coded), summary, date
- [ ] Expand risk → see full analysis: summary, basis, rationale, sources, corrective actions, confidence
- [ ] Filter by risk level: High, Medium, Low, All
- [ ] Sort toggle: newest first / oldest first
- [ ] Skeleton loading state during fetch
- [ ] Risks auto-refresh after new report submission
