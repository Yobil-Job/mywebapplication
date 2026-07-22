from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.dashboard import DashboardResponse
from app.services.dashboard import get_dashboard

router = APIRouter(tags=["dashboard"])


@router.get(
    "/projects/{project_id}/dashboard",
    response_model=DashboardResponse,
    summary="Get project dashboard",
    description=(
        "Returns the computed project dashboard with:\n"
        "- Current phase and expected progress\n"
        "- Timeline status (On Track / At Risk / Delayed)\n"
        "- Budget status (Under / On Budget / Over)\n"
        "- Health score (0-100)\n"
        "- Per-phase breakdown with milestones\n"
        "- Budget allocation per phase\n"
        "- Risk summary per phase"
    ),
)
async def dashboard(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_dashboard(db, project_id=project_id)
