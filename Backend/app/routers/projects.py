from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectListItem, ProjectDetail
from app.schemas.member import MemberAdd, MemberResponse, MemberListItem
from app.services.project import (
    create_project,
    list_projects_for_user,
    get_project_detail,
    add_member_to_project,
    list_project_members,
    remove_member_from_project,
)
from app.services.extraction import run_extraction, get_extraction, update_extraction, check_owner
from app.services.baseline import lock_baseline as lock_baseline_service, get_baseline
from app.schemas.extraction import ExtractionUpdateInput

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
    description="Creates a project and automatically adds you as the owner. Set budget, location, and duration.",
)
async def create(
    project_in: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await create_project(db, owner=current_user, data=project_in)
    return project


@router.get(
    "",
    response_model=list[ProjectListItem],
    summary="List my projects",
    description="Returns all projects the authenticated user is a member of, including their role on each project.",
)
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await list_projects_for_user(db, user_id=current_user.id)


@router.get(
    "/{project_id}",
    response_model=ProjectDetail,
    summary="Get project detail",
    description="Returns full project details including the current user's role and member count. Requires project membership.",
)
async def detail(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_project_detail(db, project_id=project_id, user_id=current_user.id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or you are not a member",
        )
    return result


@router.post(
    "/{project_id}/members",
    response_model=MemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a member to the project",
    description="Owner-only. Add an existing user to the project by email. The user must already have an account.",
    responses={
        201: {"description": "Member added"},
        400: {"description": "User not found or already a member"},
        403: {"description": "Only the project owner can add members"},
    },
)
async def add_member(
    project_id: str,
    member_in: MemberAdd,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await add_member_to_project(
        db,
        project_id=project_id,
        owner_id=current_user.id,
        target_email=member_in.email,
        role=member_in.role,
    )
    if isinstance(result, dict) and "error" in result:
        status_code = status.HTTP_403_FORBIDDEN if "owner" in result["error"].lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=result["error"])
    return result


@router.get(
    "/{project_id}/members",
    response_model=list[MemberListItem],
    summary="List project members",
    description="Returns all members of the project with their roles. Requires project membership.",
)
async def get_members(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await list_project_members(db, project_id=project_id, user_id=current_user.id)
    if result == "not_a_member":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not a member of this project",
        )
    return result


@router.delete(
    "/{project_id}/members/{member_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a member from the project",
    description="Owner-only. Remove a contributor from the project. Cannot remove the owner.",
    responses={
        204: {"description": "Member removed"},
        400: {"description": "Cannot remove owner or member not found"},
        403: {"description": "Only the owner can remove members"},
    },
)
async def remove_member(
    project_id: str,
    member_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await remove_member_from_project(
        db, project_id=project_id, owner_id=current_user.id, member_id=member_id
    )
    if isinstance(result, dict) and "error" in result:
        err_status = status.HTTP_403_FORBIDDEN if "owner" in result["error"].lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=err_status, detail=result["error"])


@router.post(
    "/{project_id}/documents/extract",
    summary="Trigger AI extraction",
    description=(
        "Owner-only. Sends all uploaded documents to GPT-4o for extraction. "
        "Returns extracted project info (contractor, dates, budget, WBS phases, milestones). "
        "Cannot be run after baseline is locked."
    ),
    responses={
        200: {"description": "Extraction completed"},
        400: {"description": "Baseline already locked or no documents"},
        403: {"description": "Only the owner can trigger extraction"},
    },
)
async def extract(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_owner(db, project_id=project_id, user_id=current_user.id)
    result = await run_extraction(db, project_id=project_id)
    return result


@router.get(
    "/{project_id}/extraction",
    summary="Get extraction results",
    description="Returns the AI-extracted project data including WBS phases, milestones, and raw AI output.",
    responses={
        200: {"description": "Extraction found"},
        404: {"description": "No extraction exists yet"},
    },
)
async def get_extraction_route(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_extraction(db, project_id=project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="No extraction found for this project")
    return result


@router.put(
    "/{project_id}/extraction",
    summary="Update extraction data",
    description="Owner-only. Manually edit the extracted project info before locking the baseline. Cannot edit after baseline is locked.",
    responses={
        200: {"description": "Extraction updated"},
        400: {"description": "Baseline already locked"},
        403: {"description": "Only the owner can edit extraction"},
    },
)
async def update_extraction_route(
    project_id: str,
    data: ExtractionUpdateInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_owner(db, project_id=project_id, user_id=current_user.id)
    result = await update_extraction(db, project_id=project_id, data=data.model_dump())
    return result


@router.post(
    "/{project_id}/baseline",
    summary="Lock project baseline",
    description=(
        "Owner-only. Freezes the current WBS phases and milestones as the project baseline. "
        "This is a one-way operation -- once locked, the baseline cannot be changed. "
        "All future progress reports will be compared against this baseline."
    ),
    responses={
        200: {"description": "Baseline locked"},
        400: {"description": "Baseline already locked or no extraction data"},
        403: {"description": "Only the owner can lock the baseline"},
    },
)
async def lock_baseline_route(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_owner(db, project_id=project_id, user_id=current_user.id)
    result = await lock_baseline_service(db, project_id=project_id, user_id=current_user.id)
    return result


@router.get(
    "/{project_id}/baseline",
    summary="Get locked baseline",
    description="Returns the locked baseline with all WBS phases and milestones.",
    responses={
        200: {"description": "Baseline found"},
        404: {"description": "No baseline locked yet"},
    },
)
async def get_baseline_route(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_baseline(db, project_id=project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="No baseline locked for this project")
    return result
