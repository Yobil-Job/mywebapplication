import type { GanttPhase, RiskMap } from "@/lib/types";

interface Props {
  phases: GanttPhase[];
  currentPhaseId?: string;
  latestRiskByPhase?: Map<string, RiskMap>;
  compact?: boolean;
}

export function GanttStrip({ phases, currentPhaseId, latestRiskByPhase, compact }: Props) {
  if (phases.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-border bg-surface/50 p-6 text-center text-sm text-muted-foreground">
        No phases defined yet.
      </div>
    );
  }
  const totalWeeks = Math.max(
    ...phases.map((p) => p.planned_start_offset_weeks + p.planned_duration_weeks),
  );

  const levelColor = (r?: RiskMap) => {
    if (!r) return "bg-muted";
    if (r.risk_level === "high") return "bg-destructive/80";
    if (r.risk_level === "medium") return "bg-warning/80";
    return "bg-success/80";
  };

  return (
    <div className="space-y-1.5">
      <div className="flex justify-between font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
        <span>Week 0</span>
        <span>Week {totalWeeks}</span>
      </div>
      <div className="relative space-y-1.5">
        {phases.map((p) => {
          const leftPct = (p.planned_start_offset_weeks / totalWeeks) * 100;
          const widthPct = (p.planned_duration_weeks / totalWeeks) * 100;
          const isCurrent = p.id === currentPhaseId;
          const risk = latestRiskByPhase?.get(p.id);
          return (
            <div
              key={p.id}
              className={`relative ${compact ? "h-7" : "h-9"} rounded-md bg-surface/60`}
            >
              <div
                className={`absolute inset-y-0 flex items-center rounded-md border ${
                  isCurrent
                    ? "border-primary/70 shadow-[0_0_0_1px_var(--color-primary)]"
                    : "border-border"
                } ${levelColor(risk)} px-2.5`}
                style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
              >
                <span className="truncate text-xs font-medium text-foreground/95">
                  {p.name}
                </span>
              </div>
              {isCurrent && (
                <div
                  className="pointer-events-none absolute -top-1 h-[calc(100%+8px)] w-0.5 bg-primary"
                  style={{
                    left: `${leftPct + widthPct * Math.min(1, 0.5)}%`,
                  }}
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
