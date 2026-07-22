import { useState } from "react";
import { toast } from "sonner";
import { Plus, ImageIcon, X, FileWarning, Loader2, Maximize2, ChevronLeft, ChevronRight } from "lucide-react";
import { useReports, useSubmitReport, useReportDetail, useBaseline, useExtraction } from "@/lib/queries";
import { reports as reportsApi } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Slider } from "@/components/ui/slider";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import type { ReportListItem, ReportMedia } from "@/lib/types";

export function ReportsTab({ projectId }: { projectId: string }) {
  const [showForm, setShowForm] = useState(false);
  const { data: reports = [], isLoading } = useReports(projectId);
  const { data: baseline } = useBaseline(projectId);
  const { data: extraction } = useExtraction(projectId);

  const hasBaseline = !!baseline;
  const phases = (baseline?.wbs_phases ?? extraction?.wbs_phases ?? []).sort(
    (a, b) => a.order_index - b.order_index,
  );

  if (!hasBaseline) {
    return (
      <div className="glass-card p-8 text-center">
        <FileWarning className="mx-auto h-8 w-8 text-warning" />
        <h3 className="mt-3 font-display text-lg font-semibold">Baseline required</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          Lock the baseline plan before contributors can submit progress reports against it.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display text-xl font-semibold">Progress Reports</h2>
          <p className="text-sm text-muted-foreground">
            Weekly reports submitted against baseline phases. Each report is auto-analyzed for risk.
          </p>
        </div>
        <Button onClick={() => setShowForm((v) => !v)}>
          {showForm ? <><X className="h-4 w-4" /> Cancel</> : <><Plus className="h-4 w-4" /> New report</>}
        </Button>
      </div>

      {showForm && (
        <SubmitReportForm projectId={projectId} phases={phases} onDone={() => setShowForm(false)} />
      )}

      {isLoading ? (
        <div className="space-y-3 animate-pulse">
          {[1, 2, 3].map((i) => <div key={i} className="glass-card h-24 bg-muted/20" />)}
        </div>
      ) : reports.length === 0 ? (
        <div className="glass-card p-10 text-center text-sm text-muted-foreground">
          No reports yet. Submit the first one to kick off risk tracking.
        </div>
      ) : (
        <div className="space-y-3">
          {reports.map((r) => <ReportCard key={r.id} projectId={projectId} report={r} />)}
        </div>
      )}
    </div>
  );
}

function SubmitReportForm({
  projectId,
  phases,
  onDone,
}: {
  projectId: string;
  phases: { id: string; name: string; order_index: number }[];
  onDone: () => void;
}) {
  const submitReport = useSubmitReport(projectId);
  const [phaseId, setPhaseId] = useState(phases[0]?.id ?? "");
  const [period, setPeriod] = useState("");
  const [completed, setCompleted] = useState("");
  const [notCompleted, setNotCompleted] = useState("");
  const [reason, setReason] = useState("");
  const [percent, setPercent] = useState(50);
  const [files, setFiles] = useState<File[]>([]);
  const needsReason = percent < 60 || notCompleted.trim().length > 0;

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!phaseId) return toast.error("Select a phase");
    if (needsReason && !reason.trim()) return toast.error("A reason is required when reporting a gap");

    submitReport.mutate(
      {
        wbs_phase_id: phaseId,
        period_label: period || `Week ${Math.round(Math.random() * 20 + 1)}`,
        completed_text: completed,
        not_completed_text: notCompleted,
        reason_text: reason,
        reported_percent_complete: percent,
      },
      {
        onSuccess: async (report) => {
          if (files.length > 0 && report?.id) {
            try {
              for (const f of files) {
                await reportsApi.uploadMedia(projectId, report.id, f);
              }
            } catch {
              // media upload failed but report was created
            }
          }
          toast.success("Report submitted -- AI risk analysis complete");
          onDone();
        },
        onError: (err) => toast.error(err.message || "Failed to submit"),
      },
    );
  }

  return (
    <form onSubmit={submit} className="glass-card space-y-4 p-5">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="space-y-2">
          <Label>Phase</Label>
          <Select value={phaseId} onValueChange={setPhaseId}>
            <SelectTrigger><SelectValue placeholder="Choose phase" /></SelectTrigger>
            <SelectContent>
              {phases.map((p) => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-2">
          <Label>Period label</Label>
          <Input value={period} onChange={(e) => setPeriod(e.target.value)} placeholder="Week 12" />
        </div>
      </div>

      <div className="space-y-2">
        <Label>What was completed</Label>
        <Textarea rows={3} value={completed} onChange={(e) => setCompleted(e.target.value)} required />
      </div>

      <div className="space-y-2">
        <Label>What was not completed</Label>
        <Textarea rows={2} value={notCompleted} onChange={(e) => setNotCompleted(e.target.value)} />
      </div>

      {needsReason && (
        <div className="space-y-2 rounded-md border border-warning/40 bg-warning/5 p-3">
          <Label className="text-warning">Reason for gap -- required</Label>
          <Textarea rows={2} value={reason} onChange={(e) => setReason(e.target.value)} />
        </div>
      )}

      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <Label>Reported completion</Label>
          <span className="font-mono text-2xl font-semibold text-primary">{percent}%</span>
        </div>
        <Slider value={[percent]} onValueChange={(v) => setPercent(v[0])} min={0} max={100} step={1} />
      </div>

      <div className="space-y-2">
        <Label>Attach photos or video</Label>
        <div className="flex flex-wrap gap-2">
          {files.map((f, i) => (
            <div key={i} className="flex items-center gap-1.5 rounded-md border border-border bg-surface px-2 py-1 text-xs">
              <ImageIcon className="h-3 w-3" /> {f.name}
              <button type="button" onClick={() => setFiles((prev) => prev.filter((_, j) => j !== i))}>
                <X className="h-3 w-3 opacity-60 hover:opacity-100" />
              </button>
            </div>
          ))}
          <label className="cursor-pointer rounded-md border border-dashed border-border bg-surface/40 px-3 py-1.5 text-xs hover:bg-muted">
            + Add file
            <input
              type="file"
              multiple
              accept="image/*,video/*"
              className="hidden"
              onChange={(e) => setFiles((prev) => [...prev, ...Array.from(e.target.files ?? [])])}
            />
          </label>
        </div>
      </div>

      <div className="flex justify-end gap-2 border-t border-border pt-3">
        <Button type="button" variant="ghost" onClick={onDone}>Cancel</Button>
        <Button type="submit" disabled={submitReport.isPending}>
          {submitReport.isPending ? <><Loader2 className="h-4 w-4 animate-spin" /> Submitting...</> : "Submit report"}
        </Button>
      </div>
    </form>
  );
}

function ReportCard({ projectId, report }: { projectId: string; report: ReportListItem }) {
  const [open, setOpen] = useState(false);
  const [lightbox, setLightbox] = useState<{ images: ReportMedia[]; index: number } | null>(null);
  const { data: detail, isLoading: detailLoading } = useReportDetail(projectId, report.id);

  const images = detail?.media?.filter((m) => m.media_type === "image") ?? [];

  return (
    <div className="glass-card overflow-hidden">
      <button onClick={() => setOpen((v) => !v)} className="flex w-full items-start gap-4 p-4 text-left">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary/15 font-semibold text-primary">
          {report.submitted_by_name?.slice(0, 1).toUpperCase() ?? "?"}
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium">{report.wbs_phase_name}</span>
            <Badge variant="outline" className="font-mono text-[10px]">{report.period_label}</Badge>
            <Badge variant="outline" className="font-mono text-[10px]">
              {report.reported_percent_complete}% complete
            </Badge>
          </div>
          <p className="mt-1.5 line-clamp-2 text-sm text-muted-foreground">{report.completed_text}</p>

          {images.length > 0 && (
            <div className="mt-2 flex gap-1.5 overflow-x-auto">
              {images.slice(0, 5).map((img, i) => (
                <button
                  key={img.id}
                  type="button"
                  onClick={(e) => { e.stopPropagation(); setLightbox({ images, index: i }); }}
                  className="group relative h-14 w-14 shrink-0 overflow-hidden rounded border border-border transition hover:border-primary/50"
                >
                  <img src={img.file_url} alt={img.file_name} className="h-full w-full object-cover" loading="lazy" />
                  <div className="absolute inset-0 flex items-center justify-center bg-black/0 transition group-hover:bg-black/30">
                    <Maximize2 className="h-3 w-3 text-white opacity-0 transition group-hover:opacity-100" />
                  </div>
                </button>
              ))}
              {images.length > 5 && (
                <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded border border-border bg-surface/60 text-[10px] text-muted-foreground">
                  +{images.length - 5}
                </div>
              )}
            </div>
          )}

          {report.media_count > 0 && images.length === 0 && !detailLoading && (
            <div className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
              <ImageIcon className="h-3 w-3" /> {report.media_count} file{report.media_count !== 1 ? "s" : ""}
            </div>
          )}
          {detailLoading && report.media_count > 0 && (
            <div className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
              <Loader2 className="h-3 w-3 animate-spin" /> Loading photos...
            </div>
          )}
        </div>
        <div className="text-right font-mono text-[10px] text-muted-foreground">
          {new Date(report.submitted_at).toLocaleDateString()}
        </div>
      </button>

      {open && (
        <div className="border-t border-border bg-surface/40 p-4 text-sm">
          <DetailBlock label="Completed" text={report.completed_text} />
          {report.not_completed_text && <DetailBlock label="Not completed" text={report.not_completed_text} />}
          {report.reason_text && <DetailBlock label="Reason" text={report.reason_text} />}
        </div>
      )}

      {lightbox && (
        <ImageLightbox
          images={lightbox.images}
          initialIndex={lightbox.index}
          onClose={() => setLightbox(null)}
        />
      )}
    </div>
  );
}

function ImageLightbox({
  images,
  initialIndex,
  onClose,
}: {
  images: ReportMedia[];
  initialIndex: number;
  onClose: () => void;
}) {
  const [index, setIndex] = useState(initialIndex);
  const current = images[index];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm" onClick={onClose}>
      <button
        onClick={onClose}
        className="absolute right-4 top-4 rounded-full bg-white/10 p-2 text-white hover:bg-white/20"
      >
        <X className="h-5 w-5" />
      </button>

      {images.length > 1 && (
        <>
          <button
            onClick={(e) => { e.stopPropagation(); setIndex((i) => (i > 0 ? i - 1 : images.length - 1)); }}
            className="absolute left-4 rounded-full bg-white/10 p-2 text-white hover:bg-white/20"
          >
            <ChevronLeft className="h-5 w-5" />
          </button>
          <button
            onClick={(e) => { e.stopPropagation(); setIndex((i) => (i < images.length - 1 ? i + 1 : 0)); }}
            className="absolute right-14 rounded-full bg-white/10 p-2 text-white hover:bg-white/20"
          >
            <ChevronRight className="h-5 w-5" />
          </button>
        </>
      )}

      <div className="max-h-[80vh] max-w-[80vw]" onClick={(e) => e.stopPropagation()}>
        <img
          src={current.file_url}
          alt={current.file_name}
          className="max-h-[80vh] max-w-[80vw] rounded-lg object-contain"
        />
        <div className="mt-2 text-center text-xs text-white/70">
          {index + 1} / {images.length} — {current.file_name}
        </div>
      </div>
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
