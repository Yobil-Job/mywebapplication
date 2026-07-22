# Phase 4 — Document Management & AI Extraction

> Upload project documents, trigger AI extraction, review extracted baseline, lock baseline.

## Overview

This is the most complex phase. It rewrites 1 file and updates 1 file. The Documents tab handles real file uploads via `FormData`, triggers GPT-4o extraction (5-15 second API call), displays extracted WBS phases/milestones, and locks the baseline. This is where the "wow factor" begins — judges see real AI processing.

## Steps

### Step 4.1 — Rewrite `src/features/project/DocumentsTab.tsx`

Complete rewrite. Replace all mock store calls with React Query hooks.

**Changes:**

#### Imports
```tsx
import { useState, useRef } from "react";
import { toast } from "sonner";
import { useNavigate } from "@tanstack/react-router";
import {
  Upload, FileText, CalendarDays, ListChecks, Wallet,
  Loader2, CheckCircle2, Lock, Sparkles, AlertCircle,
} from "lucide-react";
import { useDocuments, useUploadDocument, useRunExtraction, useExtraction, useLockBaseline, useBaseline } from "@/lib/queries";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { GanttStrip } from "@/components/GanttStrip";
import type { DocumentResponse } from "@/lib/types";
```

#### Component Body
```tsx
export function DocumentsTab({ projectId }: { projectId: string }) {
  const { data: documents = [] } = useDocuments(projectId);
  const { data: extraction } = useExtraction(projectId);
  const { data: baseline } = useBaseline(projectId);
  const hasBaseline = !!baseline;
  const uploadDoc = useUploadDocument(projectId);
  const runExtraction = useRunExtraction(projectId);
  const lockBaseline = useLockBaseline(projectId);

  const hasAllTypes = SLOTS.every((slot) =>
    documents.some((d) => d.type === slot.type && d.id !== null)
  );

  // ... rest of JSX
}
```

#### Upload Slots
Replace mock `actions.uploadDocument()` with real file upload:
```tsx
function UploadSlot({ slot, doc, projectId, onUpload }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const isDone = doc?.extraction_status === "done";
  const isUploading = /* track per-slot loading */;

  return (
    <div className={`group relative overflow-hidden rounded-lg border-2 border-dashed p-4 transition ${
      doc?.id ? "border-primary/40 bg-primary/5" : "border-border bg-surface/40 hover:border-primary/40"
    }`}>
      <input
        ref={inputRef}
        type="file"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (!f) return;
          onUpload(slot.type, f);
        }}
      />
      {/* ... icon, label, desc unchanged ... */}
      {doc?.id ? (
        <div className="mt-3 border-t border-border/60 pt-3">
          <div className="truncate font-mono text-[11px]">{doc.file_name}</div>
          <div className="mt-1 flex items-center justify-between">
            <span className="font-mono text-[10px] text-muted-foreground">
              {doc.file_size ? `${(doc.file_size / 1024).toFixed(0)} KB` : "—"}
            </span>
            <Badge variant="outline" className={statusColor(doc.extraction_status)}>
              {doc.extraction_status ?? "pending"}
            </Badge>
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
```

#### AI Extraction Button
Replace mock `setTimeout` with real API call:
```tsx
<Button
  onClick={() => {
    runExtraction.mutate(undefined, {
      onSuccess: () => toast.success("AI extraction complete — review the draft below"),
      onError: (err) => toast.error(`Extraction failed: ${err.message}`),
    });
  }}
  disabled={runExtraction.isPending || hasBaseline}
>
  {runExtraction.isPending ? (
    <><Loader2 className="h-4 w-4 animate-spin" /> Extracting with AI…</>
  ) : (
    <><Sparkles className="h-4 w-4" /> Run AI extraction</>
  )}
</Button>
```

#### Extraction Review Section
Display real extraction data:
```tsx
function ExtractionReview({ projectId, locked }: { projectId: string; locked: boolean }) {
  const { data: extraction } = useExtraction(projectId);

  if (!extraction) return null;

  const info = extraction.extracted_project_info as Record<string, unknown>;

  return (
    <section className="glass-card p-5">
      {/* Project info grid */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
        <InfoField label="Contractor" value={String(info.contractor_name ?? "—")} locked={locked} />
        <InfoField label="Start date" value={String(info.start_date ?? "—")} locked={locked} />
        <InfoField label="Completion" value={String(info.end_date ?? "—")} locked={locked} />
        <InfoField label="Total budget" value={`$${Number(info.total_budget ?? 0).toLocaleString()}`} locked={locked} />
      </div>

      {/* WBS Gantt */}
      <div className="mt-6">
        <div className="mb-2 font-mono text-[11px] uppercase tracking-widest text-muted-foreground">
          Work Breakdown Structure
        </div>
        <GanttStrip phases={extraction.wbs_phases.map((p, i) => ({
          id: p.id ?? `phase_${i}`,
          name: p.name,
          orderIndex: i,
          plannedDurationWeeks: p.planned_duration_weeks,
          plannedBudget: p.planned_budget,
          plannedStartOffsetWeeks: p.planned_start_offset_weeks,
          status: "baseline" as const,
        }))} />
      </div>

      {/* WBS table — same layout as current */}
      {/* Milestones — same layout as current */}
    </section>
  );
}
```

#### Baseline Lock
Replace mock `actions.lockBaseline()` with real API:
```tsx
function LockBaselineCTA({ projectId }: { projectId: string }) {
  const navigate = useNavigate();
  const lockBaseline = useLockBaseline(projectId);

  return (
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-md bg-primary/15 text-primary">
          <Lock className="h-5 w-5" />
        </div>
        <div>
          <div className="font-semibold">Confirm & Lock Baseline</div>
          <div className="text-xs text-muted-foreground">
            Once locked, phases and milestones become immutable.
          </div>
        </div>
      </div>
      <Button
        size="lg"
        onClick={() => {
          lockBaseline.mutate(undefined, {
            onSuccess: () => {
              toast.success("Baseline locked");
              navigate({ to: "/projects/$id", params: { id: projectId }, search: { tab: "overview" } });
            },
            onError: (err) => toast.error(err.message),
          });
        }}
        disabled={lockBaseline.isPending}
      >
        {lockBaseline.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : "Lock baseline"}
      </Button>
    </div>
  );
}
```

---

### Step 4.2 — Update `src/components/GanttStrip.tsx`

Accept both mock types (for backward compatibility during transition) and backend types.

**Changes:**
1. Add a `GanttPhase` type that both mock and backend can map to:
   ```ts
   interface GanttPhase {
     id: string;
     name: string;
     orderIndex: number;
     plannedDurationWeeks: number;
     plannedBudget: number;
     plannedStartOffsetWeeks: number;
     status?: string;
   }
   ```
2. Update the `Props` interface to use `GanttPhase[]` instead of `WbsPhase[]`
3. Update any mock `WbsPhase` references to use the new type
4. The visual rendering stays identical

**Verify:** Gantt strip renders correctly with both extraction data and baseline data.

---

## File Upload Flow

```
User selects file in upload slot
  ↓
UploadSlot.onChange fires
  ↓
useUploadDocument.mutate({ type: "contract", file })
  ↓
api.ts creates FormData, sends POST /projects/{id}/documents
  ↓
Backend saves file, returns DocumentResponse
  ↓
React Query invalidates ["documents", projectId]
  ↓
useDocuments refetches → slot shows file name + status
```

## Extraction Flow

```
User clicks "Run AI extraction"
  ↓
useRunExtraction.mutate()
  ↓
api.ts sends POST /projects/{id}/documents/extract
  ↓
Backend sends documents to GPT-4o (5-15 seconds)
  ↓
Returns ExtractionData with wbs_phases + milestones
  ↓
React Query invalidates ["extraction", projectId]
  ↓
ExtractionReview renders WBS table + Gantt + milestones
```

## Verification Checklist

- [ ] `npx tsc --noEmit` — zero errors
- [ ] Upload slot shows empty state → click Upload → select file → slot shows file name + size
- [ ] All 4 documents uploaded → "Run AI extraction" button appears
- [ ] Click extraction → spinner for 5-15s → toast "extraction complete" → review section shows
- [ ] Review section shows contractor, dates, budget from extraction
- [ ] WBS Gantt strip shows extracted phases
- [ ] WBS table shows phase names, durations, budgets, start weeks
- [ ] Milestones list shows extracted milestones
- [ ] "Lock baseline" CTA appears when extraction exists
- [ ] Click "Lock baseline" → toast → redirect to Overview tab
- [ ] After lock: Documents tab shows "Baseline locked" badge, extraction is read-only
- [ ] Extraction button disabled after baseline locked
