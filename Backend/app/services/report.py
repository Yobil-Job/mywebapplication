import os
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.progress_report import ProgressReport
from app.models.report_media import ReportMedia
from app.models.wbs_phase import WbsPhase
from app.models.project_member import ProjectMember
from app.models.user import User
from app.config import get_settings
from app.lib.storage import save_upload

settings = get_settings()

ALLOWED_MEDIA_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp", "mp4", "mov", "avi", "webm"}
IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
VIDEO_EXTENSIONS = {"mp4", "mov", "avi", "webm"}
MAX_MEDIA_SIZE_MB = 50


async def create_report(
    db: AsyncSession, project_id: str, user_id: str, data: dict
) -> ProgressReport:
    phase_result = await db.execute(
        select(WbsPhase).where(
            WbsPhase.id == data["wbs_phase_id"],
            WbsPhase.project_id == project_id,
        )
    )
    phase = phase_result.scalar_one_or_none()
    if phase is None:
        raise HTTPException(status_code=400, detail="WBS phase not found in this project")

    report = ProgressReport(
        id=str(uuid4()),
        project_id=project_id,
        wbs_phase_id=data["wbs_phase_id"],
        submitted_by=user_id,
        period_label=data["period_label"],
        completed_text=data.get("completed_text", ""),
        not_completed_text=data.get("not_completed_text", ""),
        reason_text=data.get("reason_text", ""),
        reported_percent_complete=data["reported_percent_complete"],
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(report)
    await db.flush()

    # Auto-trigger risk analysis
    try:
        from app.services.risk import run_risk_analysis
        await run_risk_analysis(db, project_id=project_id, report_id=report.id)
    except Exception:
        pass

    return report


async def list_reports(db: AsyncSession, project_id: str) -> list[dict]:
    result = await db.execute(
        select(ProgressReport, WbsPhase.name, User.name)
        .join(WbsPhase, ProgressReport.wbs_phase_id == WbsPhase.id)
        .join(User, ProgressReport.submitted_by == User.id)
        .where(ProgressReport.project_id == project_id)
        .order_by(ProgressReport.submitted_at.desc())
    )
    rows = result.all()

    reports = []
    for report, phase_name, user_name in rows:
        media_result = await db.execute(
            select(ReportMedia).where(ReportMedia.report_id == report.id)
        )
        media_items = media_result.scalars().all()
        thumbnails = [m.file_url for m in media_items[:3]]

        reports.append({
            "id": report.id,
            "project_id": report.project_id,
            "wbs_phase_id": report.wbs_phase_id,
            "wbs_phase_name": phase_name,
            "submitted_by": report.submitted_by,
            "submitted_by_name": user_name,
            "period_label": report.period_label,
            "completed_text": report.completed_text,
            "not_completed_text": report.not_completed_text,
            "reason_text": report.reason_text,
            "reported_percent_complete": float(report.reported_percent_complete),
            "submitted_at": report.submitted_at,
            "media_count": len(media_items),
            "media_thumbnails": thumbnails,
        })
    return reports


async def get_report_detail(db: AsyncSession, project_id: str, report_id: str) -> dict | None:
    result = await db.execute(
        select(ProgressReport, WbsPhase.name, User.name)
        .join(WbsPhase, ProgressReport.wbs_phase_id == WbsPhase.id)
        .join(User, ProgressReport.submitted_by == User.id)
        .where(
            ProgressReport.id == report_id,
            ProgressReport.project_id == project_id,
        )
    )
    row = result.one_or_none()
    if row is None:
        return None

    report, phase_name, user_name = row

    media_result = await db.execute(
        select(ReportMedia)
        .where(ReportMedia.report_id == report.id)
        .order_by(ReportMedia.order_index, ReportMedia.uploaded_at)
    )
    media_items = media_result.scalars().all()

    return {
        "id": report.id,
        "project_id": report.project_id,
        "wbs_phase_id": report.wbs_phase_id,
        "wbs_phase_name": phase_name,
        "submitted_by": report.submitted_by,
        "submitted_by_name": user_name,
        "period_label": report.period_label,
        "completed_text": report.completed_text,
        "not_completed_text": report.not_completed_text,
        "reason_text": report.reason_text,
        "reported_percent_complete": float(report.reported_percent_complete),
        "submitted_at": report.submitted_at,
        "media": [
            {
                "id": m.id,
                "file_url": m.file_url,
                "file_name": m.file_name,
                "file_size": m.file_size,
                "media_type": m.media_type,
                "order_index": m.order_index,
                "uploaded_at": m.uploaded_at,
            }
            for m in media_items
        ],
    }


async def attach_media(
    db: AsyncSession, project_id: str, report_id: str, file: UploadFile
) -> ReportMedia:
    report_result = await db.execute(
        select(ProgressReport).where(
            ProgressReport.id == report_id,
            ProgressReport.project_id == project_id,
        )
    )
    report = report_result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    filename = file.filename or "file"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_MEDIA_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed: .{ext}. Allowed: {', '.join(sorted(ALLOWED_MEDIA_EXTENSIONS))}",
        )

    if ext in IMAGE_EXTENSIONS:
        media_type = "image"
    elif ext in VIDEO_EXTENSIONS:
        media_type = "video"
    else:
        media_type = "image"

    content = await file.read()
    file_size = len(content)
    await file.seek(0)
    max_bytes = MAX_MEDIA_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(status_code=400, detail=f"File too large: {file_size} bytes. Max: {max_bytes} bytes")

    existing_result = await db.execute(
        select(ReportMedia).where(ReportMedia.report_id == report_id)
    )
    existing_count = len(existing_result.scalars().all())

    try:
        from app.lib.cloudinary import upload_to_cloudinary
        folder = f"sitesense/{project_id}/reports/{report_id}"
        result = await upload_to_cloudinary(
            file_bytes=content,
            filename=filename,
            folder=folder,
            resource_type=media_type,
        )
        file_url = result["url"]
        cloudinary_public_id = result["public_id"]
    except Exception:
        report_dir = os.path.join(settings.UPLOAD_DIR, project_id, "reports", report_id)
        os.makedirs(report_dir, exist_ok=True)
        file_path = os.path.join(report_dir, filename)
        with open(file_path, "wb") as f:
            f.write(content)
        file_url = f"{settings.UPLOAD_DIR}/{project_id}/reports/{report_id}/{filename}"
        cloudinary_public_id = None

    media = ReportMedia(
        id=str(uuid4()),
        report_id=report_id,
        file_url=file_url,
        file_name=filename,
        file_size=file_size,
        media_type=media_type,
        cloudinary_public_id=cloudinary_public_id,
        order_index=existing_count,
        uploaded_at=datetime.now(timezone.utc),
    )
    db.add(media)
    await db.flush()
    return media
