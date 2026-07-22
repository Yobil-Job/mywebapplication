from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.report import ReportCreate, ReportListItem, ReportDetail, ReportMediaResponse
from app.services.report import create_report, list_reports, get_report_detail, attach_media
from app.services.risk import run_vision_analysis

router = APIRouter(tags=["reports"])


@router.post(
    "/projects/{project_id}/reports",
    response_model=ReportDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a progress report",
    description=(
        "Submit a weekly progress report for a WBS phase. Include what was completed, "
        "what was not, reasons for delay, and your estimated percent complete (0-100). "
        "Risk analysis is automatically triggered after submission."
    ),
    responses={
        201: {"description": "Report submitted, risk analysis triggered"},
        400: {"description": "Invalid WBS phase or percent out of range"},
    },
)
async def submit_report(
    project_id: str,
    report_in: ReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = await create_report(db, project_id=project_id, user_id=current_user.id, data=report_in.model_dump())
    detail = await get_report_detail(db, project_id=project_id, report_id=report.id)
    return detail


@router.get(
    "/projects/{project_id}/reports",
    response_model=list[ReportListItem],
    summary="List all progress reports",
    description="Returns all progress reports for the project, ordered by most recent first. Includes media count and thumbnails.",
)
async def get_reports(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await list_reports(db, project_id=project_id)


@router.get(
    "/projects/{project_id}/reports/{report_id}",
    response_model=ReportDetail,
    summary="Get report detail",
    description="Returns full report details including all attached media (photos/videos).",
    responses={
        200: {"description": "Report detail with media"},
        404: {"description": "Report not found"},
    },
)
async def get_report(
    project_id: str,
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_report_detail(db, project_id=project_id, report_id=report_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return result


@router.post(
    "/projects/{project_id}/reports/{report_id}/media",
    response_model=ReportMediaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Attach media to a report",
    description=(
        "Upload a photo or video to a progress report. "
        "Allowed types: JPG, PNG, GIF, WebP (images) or MP4, MOV, AVI (videos). "
        "Max file size: 50 MB."
    ),
    responses={
        201: {"description": "Media attached"},
        400: {"description": "Invalid file type or too large"},
        404: {"description": "Report not found"},
    },
)
async def upload_media(
    project_id: str,
    report_id: str,
    file: UploadFile = File(..., description="Image or video file"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    media = await attach_media(db, project_id=project_id, report_id=report_id, file=file)
    if media.media_type == "image":
        try:
            await run_vision_analysis(db, project_id=project_id, report_id=report_id)
        except Exception:
            pass
    return media
