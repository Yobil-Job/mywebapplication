import { useState, useRef, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { useNavigate } from "@tanstack/react-router";
import {
  Upload,
  FileText,
  CalendarDays,
  ListChecks,
  Wallet,
  Loader2,
  CheckCircle2,
  Lock,
  Sparkles,
  Trash2,
  Plus,
  Scan,
  Brain,
  Cpu,
  FileSearch,
  Layers,
  Clock,
} from "lucide-react";
import { useDocuments, useUploadDocument, useDeleteDocument, useExtraction, useRunExtraction, useUpdateExtraction, useBaseline, useLockBaseline } from "@/lib/queries";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { GanttStrip } from "@/components/GanttStrip";
import { Skeleton } from "@/components/ui/skeleton";
import type { DocumentType, DocumentResponse, ExtractionResult, GanttPhase } from "@/lib/types";

const SLOTS: { type: DocumentType; label: string; icon: React.ReactNode; desc: string }[] = [
  { type: "contract", label: "Contract", icon: <FileText className="h-5 w-5" />, desc: "Signed contract or agreement" },
  { type: "schedule", label: "Schedule", icon: <CalendarDays className="h-5 w-5" />, desc: "Baseline Gantt or programme" },
  { type: "boq", label: "BOQ", icon: <ListChecks className="h-5 w-5" />, desc: "Bill of quantities" },
  { type: "budget", label: "Budget", icon: <Wallet className="h-5 w-5" />, desc: "Cost plan / budget breakdown" },
];

export function DocumentsTab({ projectId }: { projectId: string }) {
  const { data: docs = [], isLoading } = useDocuments(projectId);
  const { data: extraction } = useExtraction(projectId);
  const { data: baselineData } = useBaseline(projectId);
  const hasBaseline = !!baselineData;
  const [showProgress, setShowProgress] = useState(false);

  const hasAllTypes = SLOTS.every((slot) => docs.some((d) => d.type === slot.type));

  return (
    <div className="space-y-6">
      {showProgress && (
        <ExtractionProgress
          projectId={projectId}
          onComplete={() => setShowProgress(false)}
        />
      )}

      <section className="glass-card p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="font-display font-semibold">Project Documents</h3>
            <p className="text-xs text-muted-foreground">
              Upload the 4 core documents. Sitesense will read them and generate a draft baseline.
            </p>
          </div>
          {hasAllTypes && !hasBaseline && !showProgress && (
            <RunExtractionButton projectId={projectId} onStart={() => setShowProgress(true)} />
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
          {isLoading
            ? SLOTS.map((s) => (
                <div key={s.type} className="rounded-lg border-2 border-dashed border-border bg-surface/40 p-4">
                  <Skeleton className="h-9 w-9 rounded-md" />
                  <Skeleton className="mt-3 h-4 w-20" />
                  <Skeleton className="mt-1 h-3 w-32" />
                </div>
              ))
            : SLOTS.map((slot) => {
                const doc = docs.find((d) => d.type === slot.type && d.id);
                return (
                  <UploadSlot
                    key={slot.type}
                    slot={slot}
                    doc={doc}
                    projectId={projectId}
                    scanning={showProgress}
                  />
                );
              })}
        </div>
      </section>

      {extraction && !showProgress && (
        <ExtractionReview projectId={projectId} extraction={extraction} locked={hasBaseline} />
      )}

      {extraction && extraction.wbs_phases.length > 0 && !showProgress && (
        <section className="glass-card border-primary/40 p-5">
          {hasBaseline ? (
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-md bg-success/15 text-success">
                <Lock className="h-5 w-5" />
              </div>
              <div>
                <div className="font-semibold">Baseline locked</div>
                <div className="text-xs text-muted-foreground">
                  This plan is now immutable. All progress reports and risk analysis reference these values.
                </div>
              </div>
            </div>
          ) : (
            <LockBaselineCTA projectId={projectId} />
          )}
        </section>
      )}
    </div>
  );
}

/* ── Extraction Progress Overlay ── */

const EXTRACTION_STEPS = [
  { icon: <Scan className="h-4 w-4" />, label: "Scanning uploaded documents", detail: "Reading file contents and metadata..." },
  { icon: <FileSearch className="h-4 w-4" />, label: "Analyzing contract terms", detail: "Extracting parties, dates, and obligations..." },
  { icon: <CalendarDays className="h-4 w-4" />, label: "Parsing project schedule", detail: "Identifying phases, durations, and milestones..." },
  { icon: <ListChecks className="h-4 w-4" />, label: "Extracting WBS structure", detail: "Building work breakdown with budgets..." },
  { icon: <Brain className="h-4 w-4" />, label: "AI structuring baseline", detail: "GPT-4o organizing extracted data..." },
  { icon: <Layers className="h-4 w-4" />, label: "Generating milestone map", detail: "Linking schedule milestones to phases..." },
  { icon: <Cpu className="h-4 w-4" />, label: "Finalizing extraction", detail: "Validating and saving structured output..." },
];

function ExtractionProgress({ projectId, onComplete }: { projectId: string; onComplete: () => void }) {
  const runExtraction = useRunExtraction(projectId);
  const [currentStep, setCurrentStep] = useState(-1);
  const [completedSteps, setCompletedSteps] = useState<Set<number>>(new Set());
  const [elapsed, setElapsed] = useState(0);
  const timerRef = useRef<ReturnType<typeof setInterval>>();
  const stepTimerRef = useRef<ReturnType<typeof setTimeout>[]>();

  const advanceStep = useCallback(() => {
    setCurrentStep((prev) => {
      const next = prev + 1;
      if (next < EXTRACTION_STEPS.length) {
        setCompletedSteps((s) => {
          const copy = new Set(s);
          if (prev >= 0) copy.add(prev);
          return copy;
        });
      }
      return next;
    });
  }, []);

  useEffect(() => {
    timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(timerRef.current);
  }, []);

  useEffect(() => {
    const delays = [800, 2200, 4000, 5500, 7500, 9500, 11500];
    stepTimerRef.current = delays.map((ms) => setTimeout(advanceStep, ms));
    return () => stepTimerRef.current?.forEach(clearTimeout);
  }, [advanceStep]);

  useEffect(() => {
    runExtraction.mutate(undefined, {
      onSuccess: () => {
        setCompletedSteps((s) => {
          const copy = new Set(s);
          for (let i = 0; i < EXTRACTION_STEPS.length; i++) copy.add(i);
          return copy;
        });
        setCurrentStep(EXTRACTION_STEPS.length);
        setTimeout(onComplete, 1800);
      },
      onError: (err) => {
        toast.error(err.message || "Extraction failed");
        onComplete();
      },
    });
  }, []);

  const allDone = currentStep >= EXTRACTION_STEPS.length;
  const progressPct = allDone ? 100 : Math.min(((currentStep + 1) / EXTRACTION_STEPS.length) * 100, 95);

  return (
    <div className="glass-card relative overflow-hidden border-primary/30 p-0">
      {/* Scanning beam animation */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div
          className="absolute inset-x-0 h-px bg-gradient-to-r from-transparent via-primary to-transparent"
          style={{
            top: `${progressPct}%`,
            boxShadow: "0 0 20px 4px oklch(0.78 0.16 65 / 0.4)",
            transition: "top 0.8s ease-out",
          }}
        />
        <div
          className="absolute inset-x-0 h-32 bg-gradient-to-b from-primary/5 to-transparent"
          style={{
            top: `${Math.max(0, progressPct - 15)}%`,
            transition: "top 0.8s ease-out",
          }}
        />
      </div>

      {/* Header */}
      <div className="flex items-center justify-between border-b border-border px-5 py-4">
        <div className="flex items-center gap-3">
          <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${allDone ? "bg-success/15 text-success" : "bg-primary/15 text-primary"}`}>
            {allDone ? <CheckCircle2 className="h-5 w-5" /> : <Sparkles className="h-5 w-5 animate-pulse" />}
          </div>
          <div>
            <h3 className="font-display font-semibold">
              {allDone ? "Extraction complete" : "AI is analyzing your documents"}
            </h3>
            <p className="text-xs text-muted-foreground">
              {allDone ? "All data extracted and structured. Review below." : `Step ${Math.min(currentStep + 1, EXTRACTION_STEPS.length)} of ${EXTRACTION_STEPS.length}`}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <Clock className="h-3 w-3" />
            {elapsed}s
          </div>
          <div className="font-mono text-sm font-bold text-primary">{Math.round(progressPct)}%</div>
        </div>
      </div>

      {/* Progress bar */}
      <div className="h-1 bg-surface">
        <div
          className="h-full bg-gradient-to-r from-primary/60 via-primary to-success transition-all duration-700 ease-out"
          style={{ width: `${progressPct}%` }}
        />
      </div>

      {/* Steps */}
      <div className="grid grid-cols-1 gap-0 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {EXTRACTION_STEPS.map((step, i) => {
          const isDone = completedSteps.has(i);
          const isCurrent = i === currentStep && !allDone;

          return (
            <div
              key={i}
              className={`flex items-start gap-3 border-b border-r border-border/50 px-4 py-3 transition-all duration-500 ${
                isCurrent ? "bg-primary/5" : isDone ? "bg-success/5" : "opacity-40"
              }`}
            >
              <div className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full transition-all duration-500 ${
                isDone
                  ? "bg-success/20 text-success"
                  : isCurrent
                    ? "bg-primary/20 text-primary"
                    : "bg-surface text-muted-foreground"
              }`}>
                {isDone ? (
                  <CheckCircle2 className="h-4 w-4" />
                ) : isCurrent ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  step.icon
                )}
              </div>
              <div className="min-w-0">
                <div className={`text-xs font-medium ${isDone ? "text-success" : isCurrent ? "text-foreground" : "text-muted-foreground"}`}>
                  {step.label}
                </div>
                {(isCurrent || isDone) && (
                  <div className="mt-0.5 text-[11px] text-muted-foreground/70">
                    {isDone ? "Done" : step.detail}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function RunExtractionButton({ projectId, onStart }: { projectId: string; onStart: () => void }) {
  return (
    <Button onClick={onStart}>
      <Sparkles className="h-4 w-4" /> Run AI extraction
    </Button>
  );
}

function UploadSlot({ slot, doc, projectId, scanning }: { slot: typeof SLOTS[number]; doc?: DocumentResponse; projectId: string; scanning?: boolean }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const uploadDoc = useUploadDocument(projectId);
  const deleteDoc = useDeleteDocument(projectId);
  const isDone = doc?.extraction_status === "done";

  function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    uploadDoc.mutate(
      { file: f, type: slot.type },
      {
        onSuccess: () => toast.success(`${slot.label} uploaded`),
        onError: (err) => toast.error(err.message || "Upload failed"),
      },
    );
  }

  return (
    <div
      className={`group relative overflow-hidden rounded-lg border-2 border-dashed p-4 transition ${
        scanning && doc
          ? "border-primary/60 bg-primary/5 shadow-[0_0_20px_-4px_oklch(0.78_0.16_65_/_0.3)]"
          : doc ? "border-primary/40 bg-primary/5" : "border-border bg-surface/40 hover:border-primary/40"
      }`}
    >
      {scanning && doc && (
        <div className="pointer-events-none absolute inset-0 overflow-hidden rounded-lg">
          <div className="absolute inset-x-0 top-0 h-8 bg-gradient-to-b from-primary/10 to-transparent animate-pulse" />
        </div>
      )}
      <input ref={inputRef} type="file" className="hidden" onChange={handleUpload} />

      <div className="mb-2 flex items-start justify-between">
        <div className={`flex h-9 w-9 items-center justify-center rounded-md ${
          doc ? "bg-primary/20 text-primary" : "bg-surface text-muted-foreground"
        }`}>
          {slot.icon}
        </div>
        {isDone && <CheckCircle2 className="h-5 w-5 text-success" />}
      </div>

      <div className="text-sm font-semibold">{slot.label}</div>
      <div className="text-[11px] text-muted-foreground">{slot.desc}</div>

      {doc ? (
        <div className="mt-3 border-t border-border/60 pt-3">
          <div className="truncate font-mono text-[11px]">{doc.file_name}</div>
          <div className="mt-1 flex items-center justify-between">
            <span className="font-mono text-[10px] text-muted-foreground">
              {doc.file_size ? `${(doc.file_size / 1024).toFixed(0)} KB` : ""}
            </span>
            <div className="flex items-center gap-1.5">
              <Badge
                variant="outline"
                className={
                  doc.extraction_status === "done"
                    ? "border-success/40 text-success"
                    : doc.extraction_status === "pending"
                      ? "border-info/40 text-info"
                      : doc.extraction_status === "error"
                        ? "border-destructive/40 text-destructive"
                        : "border-muted text-muted-foreground"
                }
              >
                {doc.extraction_status ?? "uploaded"}
              </Badge>
              <button
                onClick={() => {
                  if (confirm(`Delete ${doc.file_name}?`)) {
                    deleteDoc.mutate(doc.id!, {
                      onSuccess: () => toast.success(`${slot.label} deleted`),
                      onError: (err) => toast.error(err.message || "Delete failed"),
                    });
                  }
                }}
                className="rounded p-1 text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
              >
                <Trash2 className="h-3 w-3" />
              </button>
            </div>
          </div>
        </div>
      ) : (
        <button
          onClick={() => inputRef.current?.click()}
          className="mt-3 flex w-full items-center justify-center gap-1 rounded-md border border-border bg-surface py-2 text-xs font-medium transition hover:bg-muted"
        >
          <Upload className="h-3.5 w-3.5" /> Upload
        </button>
      )}
    </div>
  );
}

function ExtractionReview({ projectId, extraction, locked }: { projectId: string; extraction: ExtractionResult; locked: boolean }) {
  const updateExtraction = useUpdateExtraction(projectId);
  const info = extraction.extracted_project_info as Record<string, string>;

  const [phases, setPhases] = useState(extraction.wbs_phases.map((p) => ({ ...p })));
  const [milestones, setMilestones] = useState(extraction.schedule_milestones.map((m) => ({ ...m })));
  const [dirty, setDirty] = useState(false);

  function updatePhase(idx: number, field: string, value: string | number) {
    setPhases((prev) => prev.map((p, i) => (i === idx ? { ...p, [field]: value } : p)));
    setDirty(true);
  }

  function removePhase(idx: number) {
    setPhases((prev) => prev.filter((_, i) => i !== idx));
    setDirty(true);
  }

  function addPhase() {
    setPhases((prev) => [
      ...prev,
      { id: null, name: "New phase", order_index: prev.length, planned_duration_weeks: 4, planned_budget: 0, planned_start_offset_weeks: 0 },
    ]);
    setDirty(true);
  }

  function updateMilestone(idx: number, field: string, value: string | number) {
    setMilestones((prev) => prev.map((m, i) => (i === idx ? { ...m, [field]: value } : m)));
    setDirty(true);
  }

  function removeMilestone(idx: number) {
    setMilestones((prev) => prev.filter((_, i) => i !== idx));
    setDirty(true);
  }

  function addMilestone() {
    setMilestones((prev) => [
      ...prev,
      { id: null, wbs_phase_id: phases[0]?.id ?? "", title: "New milestone", period_type: "month", period_label: "", expected_percent_complete: 0 },
    ]);
    setDirty(true);
  }

  function saveAll() {
    updateExtraction.mutate(
      {
        wbs_phases: phases.map((p, i) => ({
          id: p.id,
          name: p.name,
          order_index: i,
          planned_duration_weeks: p.planned_duration_weeks,
          planned_budget: p.planned_budget,
          planned_start_offset_weeks: p.planned_start_offset_weeks,
        })),
        schedule_milestones: milestones.map((m) => ({
          id: m.id,
          wbs_phase_id: m.wbs_phase_id,
          title: m.title,
          period_type: m.period_type,
          period_label: m.period_label,
          expected_percent_complete: m.expected_percent_complete,
        })),
      },
      {
        onSuccess: () => { toast.success("Extraction updated"); setDirty(false); },
        onError: (err) => toast.error(err.message || "Update failed"),
      },
    );
  }

  const ganttPhases: GanttPhase[] = phases.map((p, i) => ({
    id: p.id ?? `new-${i}`,
    name: p.name,
    order_index: i,
    planned_duration_weeks: p.planned_duration_weeks,
    planned_budget: p.planned_budget,
    planned_start_offset_weeks: p.planned_start_offset_weeks,
  }));

  return (
    <section className="glass-card p-5">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="font-display font-semibold">AI Extracted Baseline</h3>
          <p className="text-xs text-muted-foreground">
            {locked ? "Locked baseline -- read-only." : "Review and edit AI-extracted data before locking."}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {!locked && dirty && (
            <Button onClick={saveAll} disabled={updateExtraction.isPending}>
              {updateExtraction.isPending ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : null}
              Save changes
            </Button>
          )}
          {!locked && <Badge className="border-warning/40 bg-warning/10 text-warning" variant="outline">Draft</Badge>}
        </div>
      </div>

      {/* ── Project info ── */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
        <InfoField label="Contractor" value={info.contractor ?? ""} locked={locked}
          onChange={(v) => updateExtraction.mutate({ extracted_project_info: { ...info, contractor: v } })} />
        <InfoField label="Start date" value={info.start_date?.slice(0, 10) ?? ""} locked={locked}
          onChange={(v) => updateExtraction.mutate({ extracted_project_info: { ...info, start_date: v } })} />
        <InfoField label="Completion" value={info.completion_date?.slice(0, 10) ?? ""} locked={locked}
          onChange={(v) => updateExtraction.mutate({ extracted_project_info: { ...info, completion_date: v } })} />
        <InfoField label="Total budget (USD)" value={String(info.total_budget ?? "")} locked={locked}
          onChange={(v) => updateExtraction.mutate({ extracted_project_info: { ...info, total_budget: Number(v) } })} />
      </div>

      {/* ── Gantt ── */}
      <div className="mt-6">
        <div className="mb-2 font-mono text-[11px] uppercase tracking-widest text-muted-foreground">Work Breakdown Structure</div>
        <GanttStrip phases={ganttPhases} />
      </div>

      {/* ── Editable phases table ── */}
      <div className="mt-4 overflow-x-auto rounded-md border border-border">
        <table className="w-full text-sm">
          <thead className="bg-surface font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
            <tr>
              <th className="p-2 text-left">#</th>
              <th className="p-2 text-left">Phase</th>
              <th className="p-2 text-right">Duration (wk)</th>
              <th className="p-2 text-right">Budget ($)</th>
              <th className="p-2 text-right">Start offset (wk)</th>
              {!locked && <th className="p-2 w-8"></th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {phases.map((p, i) => (
              <tr key={i} className="hover:bg-surface/40">
                <td className="p-2 font-mono text-xs text-muted-foreground">{i + 1}</td>
                <td className="p-1">
                  {locked ? (
                    <span className="px-2 font-medium">{p.name}</span>
                  ) : (
                    <Input
                      value={p.name}
                      onChange={(e) => updatePhase(i, "name", e.target.value)}
                      className="h-8 border-0 bg-transparent text-sm font-medium focus-visible:ring-1"
                    />
                  )}
                </td>
                <td className="p-1 text-right">
                  {locked ? (
                    <span className="px-2 font-mono">{p.planned_duration_weeks}</span>
                  ) : (
                    <Input
                      type="number"
                      value={p.planned_duration_weeks}
                      onChange={(e) => updatePhase(i, "planned_duration_weeks", Number(e.target.value))}
                      className="h-8 w-20 ml-auto border-0 bg-transparent text-right font-mono text-sm focus-visible:ring-1"
                    />
                  )}
                </td>
                <td className="p-1 text-right">
                  {locked ? (
                    <span className="px-2 font-mono">${p.planned_budget.toLocaleString()}</span>
                  ) : (
                    <Input
                      type="number"
                      value={p.planned_budget}
                      onChange={(e) => updatePhase(i, "planned_budget", Number(e.target.value))}
                      className="h-8 w-28 ml-auto border-0 bg-transparent text-right font-mono text-sm focus-visible:ring-1"
                    />
                  )}
                </td>
                <td className="p-1 text-right">
                  {locked ? (
                    <span className="px-2 font-mono">W{p.planned_start_offset_weeks}</span>
                  ) : (
                    <Input
                      type="number"
                      value={p.planned_start_offset_weeks}
                      onChange={(e) => updatePhase(i, "planned_start_offset_weeks", Number(e.target.value))}
                      className="h-8 w-20 ml-auto border-0 bg-transparent text-right font-mono text-sm focus-visible:ring-1"
                    />
                  )}
                </td>
                {!locked && (
                  <td className="p-2">
                    <button onClick={() => removePhase(i)} className="rounded p-1 text-muted-foreground hover:bg-destructive/10 hover:text-destructive">
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!locked && (
        <button onClick={addPhase} className="mt-2 flex items-center gap-1 rounded-md border border-dashed border-border px-3 py-1.5 text-xs text-muted-foreground transition hover:border-primary/40 hover:text-primary">
          <Plus className="h-3 w-3" /> Add phase
        </button>
      )}

      {/* ── Editable milestones ── */}
      {milestones.length > 0 && (
        <div className="mt-6">
          <div className="mb-2 font-mono text-[11px] uppercase tracking-widest text-muted-foreground">Schedule Milestones</div>
          <div className="space-y-1.5">
            {milestones.map((m, i) => (
              <div key={i} className="flex items-center gap-2 rounded-md border border-border bg-surface/60 px-3 py-2">
                <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                </div>
                {locked ? (
                  <div className="min-w-0 flex-1">
                    <div className="text-sm font-medium">{m.title}</div>
                    <div className="text-[11px] text-muted-foreground">{m.period_label}</div>
                  </div>
                ) : (
                  <div className="flex min-w-0 flex-1 flex-wrap items-center gap-2">
                    <Input
                      value={m.title}
                      onChange={(e) => updateMilestone(i, "title", e.target.value)}
                      className="h-7 flex-1 min-w-[120px] border-0 bg-transparent text-sm font-medium focus-visible:ring-1"
                      placeholder="Title"
                    />
                    <Input
                      value={m.period_label}
                      onChange={(e) => updateMilestone(i, "period_label", e.target.value)}
                      className="h-7 w-32 border-0 bg-transparent text-[11px] text-muted-foreground focus-visible:ring-1"
                      placeholder="Period"
                    />
                    <Input
                      type="number"
                      value={m.expected_percent_complete}
                      onChange={(e) => updateMilestone(i, "expected_percent_complete", Number(e.target.value))}
                      className="h-7 w-16 border-0 bg-transparent text-right font-mono text-[11px] focus-visible:ring-1"
                    />
                    <span className="text-[11px] text-muted-foreground">%</span>
                  </div>
                )}
                {!locked && (
                  <button onClick={() => removeMilestone(i)} className="shrink-0 rounded p-1 text-muted-foreground hover:bg-destructive/10 hover:text-destructive">
                    <Trash2 className="h-3 w-3" />
                  </button>
                )}
              </div>
            ))}
          </div>
          {!locked && (
            <button onClick={addMilestone} className="mt-2 flex items-center gap-1 rounded-md border border-dashed border-border px-3 py-1.5 text-xs text-muted-foreground transition hover:border-primary/40 hover:text-primary">
              <Plus className="h-3 w-3" /> Add milestone
            </button>
          )}
        </div>
      )}
    </section>
  );
}

function InfoField({ label, value, locked, onChange }: { label: string; value: string; locked: boolean; onChange: (v: string) => void }) {
  return (
    <div>
      <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
      {locked ? (
        <div className="mt-1 truncate font-mono text-sm font-semibold">{value}</div>
      ) : (
        <Input className="mt-1" value={value} onChange={(e) => onChange(e.target.value)} />
      )}
    </div>
  );
}

function LockBaselineCTA({ projectId }: { projectId: string }) {
  const navigate = useNavigate();
  const lockBaseline = useLockBaseline(projectId);

  function lock() {
    lockBaseline.mutate(undefined, {
      onSuccess: () => {
        toast.success("Baseline locked");
        navigate({ to: "/projects/$id", params: { id: projectId }, search: { tab: "overview" } });
      },
      onError: (err) => toast.error(err.message || "Failed to lock"),
    });
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-md bg-primary/15 text-primary">
          <Lock className="h-5 w-5" />
        </div>
        <div>
          <div className="font-semibold">Confirm & Lock Baseline</div>
          <div className="text-xs text-muted-foreground">
            Once locked, phases and milestones become immutable. All progress reports will compare against these values.
          </div>
        </div>
      </div>
      <Button size="lg" onClick={lock} disabled={lockBaseline.isPending}>
        {lockBaseline.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : "Lock baseline"}
      </Button>
    </div>
  );
}
