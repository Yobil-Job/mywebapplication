from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User
from app.schemas.project import ProjectCreate


async def create_project(db: AsyncSession, owner: User, data: ProjectCreate) -> Project:
    project = Project(
        id=str(uuid4()),
        owner_id=owner.id,
        name=data.name,
        location=data.location,
        budget=data.budget,
        duration_months=data.duration_months,
        status="setup_pending",
        created_at=datetime.now(timezone.utc),
    )
    db.add(project)
    await db.flush()

    member = ProjectMember(
        id=str(uuid4()),
        project_id=project.id,
        user_id=owner.id,
        role="owner",
        created_at=datetime.now(timezone.utc),
    )
    db.add(member)
    await db.flush()
    return project


async def list_projects_for_user(db: AsyncSession, user_id: str) -> list[dict]:
    result = await db.execute(
        select(Project, ProjectMember.role)
        .join(ProjectMember, Project.id == ProjectMember.project_id)
        .where(ProjectMember.user_id == user_id)
        .order_by(Project.created_at.desc())
    )
    rows = result.all()
    return [
        {
            "id": project.id,
            "name": project.name,
            "location": project.location,
            "budget": float(project.budget) if project.budget else None,
            "duration_months": project.duration_months,
            "status": project.status,
            "role": role,
            "created_at": project.created_at,
        }
        for project, role in rows
    ]


async def get_project_detail(db: AsyncSession, project_id: str, user_id: str) -> dict | None:
    # Check membership
    member_result = await db.execute(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
    )
    membership = member_result.scalar_one_or_none()
    if membership is None:
        return None  # not a member

    # Get project
    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        return None

    # Count members
    count_result = await db.execute(
        select(func.count()).select_from(ProjectMember).where(ProjectMember.project_id == project_id)
    )
    member_count = count_result.scalar()

    return {
        "id": project.id,
        "owner_id": project.owner_id,
        "name": project.name,
        "location": project.location,
        "budget": float(project.budget) if project.budget else None,
        "duration_months": project.duration_months,
        "status": project.status,
        "created_at": project.created_at,
        "current_user_role": membership.role,
        "member_count": member_count,
    }


async def add_member_to_project(
    db: AsyncSession, project_id: str, owner_id: str, target_email: str, role: str
) -> dict | None:
    # Verify requester is owner of this project
    owner_result = await db.execute(
        select(ProjectMember)
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == owner_id,
            ProjectMember.role == "owner",
        )
    )
    if owner_result.scalar_one_or_none() is None:
        return {"error": "Only project owners can add members"}

    # Find target user by email
    user_result = await db.execute(select(User).where(User.email == target_email))
    target_user = user_result.scalar_one_or_none()
    if target_user is None:
        return {"error": "User not found"}

    # Check duplicate membership
    dup_result = await db.execute(
        select(ProjectMember)
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == target_user.id,
        )
    )
    if dup_result.scalar_one_or_none() is not None:
        return {"error": "User is already a member"}

    member = ProjectMember(
        id=str(uuid4()),
        project_id=project_id,
        user_id=target_user.id,
        role=role,
        created_at=datetime.now(timezone.utc),
    )
    db.add(member)
    await db.flush()

    return {
        "id": member.id,
        "project_id": member.project_id,
        "user_id": member.user_id,
        "role": member.role,
        "user": {"id": target_user.id, "name": target_user.name, "email": target_user.email},
        "created_at": member.created_at,
    }


async def list_project_members(db: AsyncSession, project_id: str, user_id: str) -> list[dict] | str:
    # Verify requester is a member
    member_result = await db.execute(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
    )
    if member_result.scalar_one_or_none() is None:
        return "not_a_member"

    result = await db.execute(
        select(ProjectMember, User)
        .join(User, ProjectMember.user_id == User.id)
        .where(ProjectMember.project_id == project_id)
    )
    rows = result.all()
    return [
        {
            "id": member.id,
            "user_id": user.id,
            "name": user.name,
            "email": user.email,
            "role": member.role,
            "joined_at": member.created_at,
        }
        for member, user in rows
    ]


async def remove_member_from_project(
    db: AsyncSession, project_id: str, owner_id: str, member_id: str
) -> dict | None:
    owner_result = await db.execute(
        select(ProjectMember)
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == owner_id,
            ProjectMember.role == "owner",
        )
    )
    if owner_result.scalar_one_or_none() is None:
        return {"error": "Only project owners can remove members"}

    member_result = await db.execute(
        select(ProjectMember)
        .where(
            ProjectMember.id == member_id,
            ProjectMember.project_id == project_id,
        )
    )
    target = member_result.scalar_one_or_none()
    if target is None:
        return {"error": "Member not found"}

    if target.role == "owner":
        return {"error": "Cannot remove the project owner"}

    await db.delete(target)
    await db.flush()
    return {"success": True}
