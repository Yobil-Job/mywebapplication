import { useState } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, Shield, ArrowRight, SortAsc, SortDesc, TrendingUp, BarChart3 } from "lucide-react";
import { useRiskAssessments } from "@/lib/queries";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import {
  Bar, BarChart, Pie, PieChart, Cell, XAxis, YAxis, CartesianGrid, ResponsiveContainer, Legend, Tooltip,
} from "recharts";
import type { RiskAssessment } from "@/lib/types";

type SortKey = "created_at" | "risk_level";

const RISK_COLORS: Record<string, string> = { high: "oklch(0.62 0.22 25)", medium: "oklch(0.8 0.15 80)", low: "oklch(0.72 0.16 155)" };

export function RisksTab({ projectId }: { projectId: string }) {
  const { data: risks = [], isLoading } = useRiskAssessments(projectId);
  const [filterLevel, setFilterLevel] = useState("all");
  const [sortKey, setSortKey] = useState<SortKey>("created_at");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  const sorted = risks
    .filter((r) => filterLevel === "all" || r.risk_level === filterLevel)
    .sort((a, b) => {
      if (sortKey === "risk_level") {
        const order: Record<string, number> = { high: 0, medium: 1, low: 2 };
        const diff = (order[a.risk_level ?? "low"] ?? 3) - (order[b.risk_level ?? "low"] ?? 3);
        return sortDir === "asc" ? diff : -diff;
      }
      const dateDiff = new Date(a.created_at ?? 0).getTime() - new Date(b.created_at ?? 0).getTime();
      return sortDir === "asc" ? dateDiff : -dateDiff;
    });

  const highCount = risks.filter((r) => r.risk_level === "high").length;
  const medCount = risks.filter((r) => r.risk_level === "medium").length;
  const lowCount = risks.filter((r) => r.risk_level === "low").length;
  const avgVariance = risks.length > 0
    ? (risks.reduce((sum, r) => sum + Math.abs(r.variance ?? 0), 0) / risks.length).toFixed(1)
    : "0";

  const riskPieData = [
    { name: "High", value: highCount, fill: RISK_COLORS.high },
    { name: "Medium", value: medCount, fill: RISK_COLORS.medium },
    { name: "Low", value: lowCount, fill: RISK_COLORS.low },
  ].filter((d) => d.value > 0);

  const varianceData = risks
    .filter((r) => r.variance !== null)
    .reduce<{ name: string; expected: number; reported: number }[]>((acc, r) => {
      const existing = acc.find((a) => a.name === r.wbs_phase_name);
      if (!existing) {
        acc.push({
          name: r.wbs_phase_name.length > 14 ? r.wbs_phase_name.slice(0, 12) + "..." : r.wbs_phase_name,
          expected: r.expected_percent ?? 0,
          reported: r.reported_percent ?? 0,
        });
      }
      return acc;
    }, []);

  if (risks.length === 0 && !isLoading) {
    return (
      <div className="glass-card p-10 text-center">
        <Shield className="mx-auto h-8 w-8 text-muted-foreground" />
        <h3 className="mt-3 font-display text-lg font-semibold">No risk data yet</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          Risk assessments are generated automatically when contributors submit reports.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display text-xl font-semibold">Risk Assessments</h2>
          <p className="text-sm text-muted-foreground">AI-generated risk analysis for each progress report.</p>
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
            onClick={() => setSortDir((d) => (d === "asc" ? "desc" : "asc"))}
            className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-border hover:bg-muted"
            title={sortDir === "asc" ? "Sort descending" : "Sort ascending"}
          >
            {sortDir === "asc" ? <SortAsc className="h-4 w-4" /> : <SortDesc className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {/* ── Summary Dashboard ── */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="grid grid-cols-3 gap-3 lg:col-span-2">
          <SummaryStat icon={<AlertTriangle className="h-4 w-4" />} label="Total Risks" value={String(risks.length)} color="text-foreground" />
          <SummaryStat icon={<TrendingUp className="h-4 w-4" />} label="High Risk" value={String(highCount)} color="text-destructive" />
          <SummaryStat icon={<BarChart3 className="h-4 w-4" />} label="Avg Variance" value={`${avgVariance}%`} color="text-warning" />
        </div>

        <div className="glass-card p-4">
          <div className="mb-2 text-xs font-mono uppercase tracking-wider text-muted-foreground">Distribution</div>
          <div className="h-[120px]">
            {riskPieData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={riskPieData} cx="50%" cy="50%" innerRadius={30} outerRadius={50} paddingAngle={4} dataKey="value">
                    {riskPieData.map((entry, i) => (
                      <Cell key={i} fill={entry.fill} stroke="transparent" />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ background: "oklch(0.2 0.03 250)", border: "1px solid oklch(0.35 0.03 250)", borderRadius: "8px", fontSize: 12 }} />
                  <Legend iconType="circle" iconSize={6} formatter={(value: string) => <span className="text-[10px] text-muted-foreground">{value}</span>} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-muted-foreground">No data</div>
            )}
          </div>
        </div>
      </div>

      {/* ── Variance Bar Chart ── */}
      {varianceData.length > 0 && (
        <div className="glass-card p-5">
          <div className="mb-3 flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/15 text-primary">
              <BarChart3 className="h-3.5 w-3.5" />
            </div>
            <div>
              <h3 className="text-sm font-semibold">Expected vs Reported</h3>
              <p className="text-[11px] text-muted-foreground">Progress comparison per phase</p>
            </div>
          </div>
          <div className="h-[220px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={varianceData} margin={{ left: 0, right: 20, top: 5, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="oklch(0.32 0.03 250)" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: "oklch(0.65 0.03 250)", fontSize: 10 }} interval={0} angle={-25} textAnchor="end" height={50} />
                <YAxis tick={{ fill: "oklch(0.65 0.03 250)", fontSize: 11 }} domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} />
                <Tooltip contentStyle={{ background: "oklch(0.2 0.03 250)", border: "1px solid oklch(0.35 0.03 250)", borderRadius: "8px", fontSize: 12 }} />
                <Legend iconType="circle" iconSize={8} formatter={(value: string) => <span className="text-xs text-muted-foreground">{value}</span>} />
                <Bar name="Expected" dataKey="expected" fill="oklch(0.55 0.03 250)" radius={[3, 3, 0, 0]} barSize={16} />
                <Bar name="Reported" dataKey="reported" fill="oklch(0.78 0.16 65)" radius={[3, 3, 0, 0]} barSize={16} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="space-y-3 animate-pulse">
          {[1, 2, 3].map((i) => <div key={i} className="glass-card h-24 bg-muted/20" />)}
        </div>
      ) : sorted.length === 0 ? (
        <div className="glass-card p-10 text-center text-sm text-muted-foreground">
          {filterLevel !== "all" ? "No risks at this level." : "No risk assessments yet."}
        </div>
      ) : (
        <div className="space-y-3">
          {sorted.map((risk) => <RiskCard key={risk.id ?? risk.wbs_phase_id} risk={risk} />)}
        </div>
      )}
    </div>
  );
}

function SummaryStat({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: string; color: string }) {
  return (
    <div className="glass-card p-4">
      <div className="flex items-center gap-1.5 text-xs uppercase tracking-wider text-muted-foreground">
        <span className={color}>{icon}</span> {label}
      </div>
      <div className={`mt-2 font-display text-2xl font-bold ${color}`}>{value}</div>
    </div>
  );
}

function RiskCard({ risk }: { risk: RiskAssessment }) {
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
            <span className="font-medium">{risk.wbs_phase_name}</span>
            <Badge className={`${levelColor} border font-medium`} variant="outline">
              {(risk.risk_level ?? "none").toUpperCase()}
            </Badge>
          </div>
          <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">
            {risk.risk_reason ?? risk.consistency_note ?? "Analysis pending"}
          </p>
          <div className="mt-2 flex items-center gap-3 text-xs text-muted-foreground">
            {risk.variance !== null && (
              <span className="font-mono">{risk.variance > 0 ? "+" : ""}{risk.variance}%</span>
            )}
            {risk.created_at && <span>{new Date(risk.created_at).toLocaleDateString()}</span>}
          </div>
        </div>
        <div className="shrink-0 pt-1">
          {open ? <ChevronUp className="h-4 w-4 text-muted-foreground" /> : <ChevronDown className="h-4 w-4 text-muted-foreground" />}
        </div>
      </button>

      {open && (
        <div className="border-t border-border bg-surface/40 p-4 text-sm space-y-3">
          {risk.risk_reason && <DetailBlock label="Risk reason" text={risk.risk_reason} />}
          {risk.recommended_action && <DetailBlock label="Recommended action" text={risk.recommended_action} />}
          {risk.consistency_flag && (
            <div>
              <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">Consistency</div>
              <Badge variant="outline" className="mt-1">{risk.consistency_flag}</Badge>
              {risk.consistency_note && <p className="mt-1 text-xs text-muted-foreground">{risk.consistency_note}</p>}
            </div>
          )}
          {risk.cascading_impact && risk.cascading_impact.length > 0 && (
            <div>
              <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">Cascading impact</div>
              <div className="mt-1 space-y-1">
                {risk.cascading_impact.map((c, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs">
                    <ArrowRight className="h-3 w-3 text-warning" />
                    <span className="font-medium">{c.phase_name}</span>
                    <span className="text-muted-foreground">-- {c.note}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
          <div className="flex gap-4 text-xs text-muted-foreground pt-1">
            {risk.overall_confidence !== undefined && risk.overall_confidence !== null && (
              <span>Confidence: {Math.round(risk.overall_confidence * 100)}%</span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function DetailBlock({ label, text }: { label: string; text: string }) {
  return (
    <div>
      <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
      <p className="mt-0.5 whitespace-pre-wrap">{text}</p>
    </div>
  );
}
