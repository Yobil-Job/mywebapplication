from uuid import uuid4
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.baseline import Baseline
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.project import Project


async def lock_baseline(db: AsyncSession, project_id: str, user_id: str) -> dict:
    existing = await db.execute(select(Baseline).where(Baseline.project_id == project_id))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=400, detail="Baseline already locked for this project")

    ext_result = await db.execute(select(ProjectExtraction).where(ProjectExtraction.project_id == project_id))
    extraction = ext_result.scalar_one_or_none()
    if extraction is None:
        raise HTTPException(status_code=400, detail="No extraction data to lock")

    now = datetime.now(timezone.utc)

    baseline = Baseline(
        id=str(uuid4()),
        project_id=project_id,
        locked_at=now,
        locked_by=user_id,
        created_at=now,
    )
    db.add(baseline)

    await db.execute(
        update(WbsPhase).where(WbsPhase.project_id == project_id).values(status="baseline")
    )
    await db.execute(
        update(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id).values(status="baseline")
    )
    await db.execute(
        update(Project).where(Project.id == project_id).values(status="active")
    )

    await db.flush()

    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id, WbsPhase.status == "baseline")
    )
    phases_count = len(phases_result.scalars().all())

    miles_result = await db.execute(
        select(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id, ScheduleMilestone.status == "baseline")
    )
    miles_count = len(miles_result.scalars().all())

    return {
        "message": "Baseline locked successfully",
        "baseline": {
            "id": baseline.id,
            "project_id": baseline.project_id,
            "locked_at": baseline.locked_at.isoformat(),
            "locked_by": baseline.locked_by,
        },
        "phases_locked": phases_count,
        "milestones_locked": miles_count,
    }


async def get_baseline(db: AsyncSession, project_id: str) -> dict | None:
    result = await db.execute(select(Baseline).where(Baseline.project_id == project_id))
    baseline = result.scalar_one_or_none()
    if baseline is None:
        return None

    ext_result = await db.execute(select(ProjectExtraction).where(ProjectExtraction.project_id == project_id))
    extraction = ext_result.scalar_one_or_none()

    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    miles_result = await db.execute(
        select(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id)
    )
    milestones = miles_result.scalars().all()

    project_info = extraction.extracted_project_info if extraction else {}
    start_date_str = project_info.get("start_date")
    start_date = None
    if start_date_str:
        from datetime import date as date_type
        try:
            start_date = date_type.fromisoformat(start_date_str)
        except (ValueError, TypeError):
            pass

    def compute_dates(offset_weeks: int, duration_weeks: int):
        if start_date is None:
            return None, None
        from datetime import timedelta
        ps = start_date + timedelta(weeks=offset_weeks)
        pe = ps + timedelta(weeks=duration_weeks) - timedelta(days=1)
        return ps.isoformat(), pe.isoformat()

    from app.models.user import User
    user_result = await db.execute(select(User).where(User.id == baseline.locked_by))
    locked_user = user_result.scalar_one_or_none()
    locked_by_name = locked_user.name if locked_user else "Unknown"

    return {
        "id": baseline.id,
        "project_id": baseline.project_id,
        "locked_at": baseline.locked_at.isoformat(),
        "locked_by": baseline.locked_by,
        "locked_by_name": locked_by_name,
        "project_info": project_info,
        "wbs_phases": [
            {
                "id": p.id,
                "name": p.name,
                "order_index": p.order_index,
                "planned_duration_weeks": p.planned_duration_weeks,
                "planned_budget": float(p.planned_budget),
                "planned_start_offset_weeks": p.planned_start_offset_weeks,
                "planned_start_date": compute_dates(p.planned_start_offset_weeks, p.planned_duration_weeks)[0],
                "planned_end_date": compute_dates(p.planned_start_offset_weeks, p.planned_duration_weeks)[1],
            }
            for p in phases
        ],
        "schedule_milestones": [
            {
                "id": m.id,
                "wbs_phase_id": m.wbs_phase_id,
                "title": m.title,
                "period_type": m.period_type,
                "period_label": m.period_label,
                "expected_percent_complete": float(m.expected_percent_complete),
            }
            for m in milestones
        ],
    }
