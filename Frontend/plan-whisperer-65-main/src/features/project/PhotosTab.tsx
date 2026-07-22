import { useState, useEffect, useCallback } from "react";
import { ChevronLeft, ChevronRight, X, Camera, Loader2, Images, Calendar } from "lucide-react";
import { useReports, useBaseline } from "@/lib/queries";
import { reports as reportsApi } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import type { ReportListItem, ReportMedia } from "@/lib/types";

interface PhotoItem {
  media: ReportMedia;
  report: ReportListItem;
}

export function PhotosTab({ projectId }: { projectId: string }) {
  const { data: reports = [], isLoading } = useReports(projectId);
  const { data: baseline } = useBaseline(projectId);
  const [lightbox, setLightbox] = useState<{ photos: PhotoItem[]; index: number } | null>(null);
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  const hasBaseline = !!baseline;
  const reportsWithMedia = reports.filter((r) => r.media_count > 0);
  const totalPhotos = reportsWithMedia.reduce((sum, r) => sum + r.media_count, 0);

  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if (!lightbox) return;
    if (e.key === "Escape") setLightbox(null);
    if (e.key === "ArrowLeft") setLightbox((prev) => prev ? { ...prev, index: (prev.index > 0 ? prev.index - 1 : prev.photos.length - 1) } : prev);
    if (e.key === "ArrowRight") setLightbox((prev) => prev ? { ...prev, index: (prev.index < prev.photos.length - 1 ? prev.index + 1 : 0) } : prev);
  }, [lightbox]);

  useEffect(() => {
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  if (!hasBaseline) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted/30">
          <Camera className="h-8 w-8 text-muted-foreground/50" />
        </div>
        <h3 className="mt-4 font-display text-lg font-semibold">No photos yet</h3>
        <p className="mt-1 max-w-sm text-center text-sm text-muted-foreground">
          Submit progress reports with attached site photos to track visual progress over time.
        </p>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="glass-card animate-pulse p-4">
              <div className="h-4 w-24 bg-muted/20 rounded mb-3" />
              <div className="h-3 w-32 bg-muted/10 rounded" />
            </div>
          ))}
        </div>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="aspect-[4/3] rounded-xl bg-muted/20 animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-xl font-semibold">Site Photo Gallery</h2>
        <p className="text-sm text-muted-foreground">
          All site photos in one place. Click any image to view full size.
        </p>
      </div>

      {totalPhotos > 0 && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <div className="glass-card p-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10">
                <Images className="h-5 w-5 text-primary" />
              </div>
              <div>
                <p className="font-mono text-2xl font-bold">{totalPhotos}</p>
                <p className="text-[11px] text-muted-foreground">Total photos</p>
              </div>
            </div>
          </div>
          <div className="glass-card p-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-success/10">
                <Camera className="h-5 w-5 text-success" />
              </div>
              <div>
                <p className="font-mono text-2xl font-bold">{reportsWithMedia.length}</p>
                <p className="text-[11px] text-muted-foreground">Reports with photos</p>
              </div>
            </div>
          </div>
          <div className="glass-card p-4 col-span-2 sm:col-span-1">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-warning/10">
                <Calendar className="h-5 w-5 text-warning" />
              </div>
              <div>
                <p className="font-mono text-lg font-bold">
                  {reportsWithMedia.length > 0
                    ? new Date(reportsWithMedia[0].submitted_at).toLocaleDateString("en-US", { month: "short", day: "numeric" })
                    : "--"}
                </p>
                <p className="text-[11px] text-muted-foreground">Latest update</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {reportsWithMedia.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted/20">
            <Camera className="h-8 w-8 text-muted-foreground/40" />
          </div>
          <h3 className="mt-4 text-base font-semibold">No photos uploaded</h3>
          <p className="mt-1 max-w-sm text-center text-sm text-muted-foreground">
            Attach photos when submitting progress reports to see them here.
          </p>
        </div>
      ) : (
        <MasonryGallery
          reports={reportsWithMedia}
          projectId={projectId}
          onPhotoClick={(photos, index) => setLightbox({ photos, index })}
          hoveredId={hoveredId}
          setHoveredId={setHoveredId}
        />
      )}

      {lightbox && (
        <Lightbox
          photos={lightbox.photos}
          initialIndex={lightbox.index}
          onClose={() => setLightbox(null)}
          onPrev={() => setLightbox((prev) => prev ? { ...prev, index: (prev.index > 0 ? prev.index - 1 : prev.photos.length - 1) } : prev)}
          onNext={() => setLightbox((prev) => prev ? { ...prev, index: (prev.index < prev.photos.length - 1 ? prev.index + 1 : 0) } : prev)}
        />
      )}
    </div>
  );
}

function MasonryGallery({
  reports,
  projectId,
  onPhotoClick,
  hoveredId,
  setHoveredId,
}: {
  reports: ReportListItem[];
  projectId: string;
  onPhotoClick: (photos: PhotoItem[], index: number) => void;
  hoveredId: string | null;
  setHoveredId: (id: string | null) => void;
}) {
  const [allPhotos, setAllPhotos] = useState<PhotoItem[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      const photos: PhotoItem[] = [];
      for (const report of reports) {
        try {
          const detail = await reportsApi.get(projectId, report.id);
          const images = (detail.media ?? []).filter((m: ReportMedia) => m.media_type === "image");
          for (const img of images) {
            photos.push({ media: img, report });
          }
        } catch {
          // skip failed reports
        }
      }
      if (!cancelled) {
        setAllPhotos(photos);
        setLoaded(true);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [reports, projectId]);

  if (!loaded) {
    return (
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4">
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <div key={i} className="aspect-[4/3] rounded-xl bg-muted/20 animate-pulse" />
        ))}
      </div>
    );
  }

  if (allPhotos.length === 0) return null;

  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4">
      {allPhotos.map((item, i) => (
        <button
          key={item.media.id}
          type="button"
          onClick={() => onPhotoClick(allPhotos, i)}
          onMouseEnter={() => setHoveredId(item.media.id)}
          onMouseLeave={() => setHoveredId(null)}
          className="group relative aspect-[4/3] overflow-hidden rounded-xl border border-border/50 bg-surface transition-all duration-300 hover:border-primary/40 hover:shadow-xl hover:shadow-primary/5"
        >
          <img
            src={item.media.file_url}
            alt={item.media.file_name}
            className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-110"
            loading="lazy"
          />

          <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-transparent opacity-0 transition-opacity duration-300 group-hover:opacity-100" />

          <div className="absolute inset-x-0 bottom-0 p-3 opacity-0 transition-all duration-300 group-hover:opacity-100 translate-y-2 group-hover:translate-y-0">
            <p className="text-xs font-medium text-white truncate">{item.report.wbs_phase_name}</p>
            <div className="mt-1 flex items-center gap-1.5">
              <Badge variant="secondary" className="bg-white/20 text-white border-0 text-[9px] px-1.5 py-0">
                {item.report.period_label}
              </Badge>
              <span className="text-[10px] text-white/60">
                {new Date(item.report.submitted_at).toLocaleDateString("en-US", { month: "short", day: "numeric" })}
              </span>
            </div>
          </div>

          <div className="absolute top-2 right-2 opacity-0 transition-opacity duration-300 group-hover:opacity-100">
            <div className="flex h-7 w-7 items-center justify-center rounded-full bg-black/40 backdrop-blur-sm">
              <Camera className="h-3.5 w-3.5 text-white" />
            </div>
          </div>
        </button>
      ))}
    </div>
  );
}

function Lightbox({
  photos,
  initialIndex,
  onClose,
  onPrev,
  onNext,
}: {
  photos: PhotoItem[];
  initialIndex: number;
  onClose: () => void;
  onPrev: () => void;
  onNext: () => void;
}) {
  const [index, setIndex] = useState(initialIndex);
  const current = photos[index];

  useEffect(() => { setIndex(initialIndex); }, [initialIndex]);

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-black/95" onClick={onClose}>
      <div className="flex items-center justify-between px-6 py-4">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/20">
            <Camera className="h-4 w-4 text-primary" />
          </div>
          <div>
            <p className="text-sm font-medium text-white">{current.report.wbs_phase_name}</p>
            <p className="text-xs text-white/50">
              {current.report.period_label} — {new Date(current.report.submitted_at).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" })}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-white/40 font-mono">{index + 1} / {photos.length}</span>
          <button
            onClick={(e) => { e.stopPropagation(); onClose(); }}
            className="rounded-full bg-white/10 p-2 text-white hover:bg-white/20 transition"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
      </div>

      <div className="flex flex-1 items-center justify-center px-4" onClick={(e) => e.stopPropagation()}>
        {photos.length > 1 && (
          <button
            onClick={(e) => { e.stopPropagation(); setIndex((i) => (i > 0 ? i - 1 : photos.length - 1)); }}
            className="absolute left-4 z-10 rounded-full bg-white/10 p-3 text-white hover:bg-white/20 transition backdrop-blur-sm"
          >
            <ChevronLeft className="h-6 w-6" />
          </button>
        )}

        <img
          key={current.media.id}
          src={current.media.file_url}
          alt={current.media.file_name}
          className="max-h-[75vh] max-w-full rounded-xl object-contain shadow-2xl animate-in fade-in duration-200"
        />

        {photos.length > 1 && (
          <button
            onClick={(e) => { e.stopPropagation(); setIndex((i) => (i < photos.length - 1 ? i + 1 : 0)); }}
            className="absolute right-4 z-10 rounded-full bg-white/10 p-3 text-white hover:bg-white/20 transition backdrop-blur-sm"
          >
            <ChevronRight className="h-6 w-6" />
          </button>
        )}
      </div>

      {photos.length > 1 && (
        <div className="flex justify-center gap-2 px-4 pb-5 overflow-x-auto">
          {photos.map((item, i) => (
            <button
              key={item.media.id}
              onClick={(e) => { e.stopPropagation(); setIndex(i); }}
              className={`h-14 w-14 shrink-0 overflow-hidden rounded-lg border-2 transition-all duration-200 ${
                i === index
                  ? "border-primary ring-2 ring-primary/30 scale-110"
                  : "border-transparent opacity-40 hover:opacity-70 hover:border-white/30"
              }`}
            >
              <img src={item.media.file_url} alt="" className="h-full w-full object-cover" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
