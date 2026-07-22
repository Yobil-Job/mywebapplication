from datetime import date, datetime, timezone, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.models.project import Project
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.progress_report import ProgressReport
from app.models.risk_assessment import RiskAssessment
from app.models.project_member import ProjectMember
from app.models.baseline import Baseline

router = APIRouter(tags=["analytics"])


@router.get(
    "/projects/{project_id}/analytics",
    summary="Get project analytics",
    description="Returns aggregated project statistics: report count, risk distribution, budget utilization, timeline progress, team size.",
)
async def get_analytics(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Project not found")

    ext_result = await db.execute(select(ProjectExtraction).where(ProjectExtraction.project_id == project_id))
    extraction = ext_result.scalar_one_or_none()
    info = extraction.extracted_project_info if extraction else {}
    start_date_str = info.get("start_date")
    end_date_str = info.get("end_date")
    total_budget = info.get("total_budget") or float(project.budget or 0)

    start_date = None
    end_date = None
    if start_date_str:
        try: start_date = date.fromisoformat(start_date_str)
        except: pass
    if end_date_str:
        try: end_date = date.fromisoformat(end_date_str)
        except: pass

    today = date.today()
    days_elapsed = (today - start_date).days if start_date else 0
    days_remaining = (end_date - today).days if end_date else 0
    total_days = (end_date - start_date).days if start_date and end_date else 0
    timeline_percent = round(min(100, (days_elapsed / max(total_days, 1)) * 100), 1) if total_days > 0 else 0

    report_count_result = await db.execute(
        select(func.count()).select_from(ProgressReport).where(ProgressReport.project_id == project_id)
    )
    report_count = report_count_result.scalar()

    member_count_result = await db.execute(
        select(func.count()).select_from(ProjectMember).where(ProjectMember.project_id == project_id)
    )
    team_size = member_count_result.scalar()

    risk_result = await db.execute(
        select(RiskAssessment.risk_level, func.count()).where(RiskAssessment.project_id == project_id).group_by(RiskAssessment.risk_level)
    )
    risk_distribution = {"high": 0, "medium": 0, "low": 0}
    for level, count in risk_result.all():
        if level in risk_distribution:
            risk_distribution[level] = count

    latest_risks_result = await db.execute(
        select(RiskAssessment).where(RiskAssessment.project_id == project_id)
    )
    latest_risks = {}
    for risk in latest_risks_result.scalars().all():
        pid = risk.wbs_phase_id
        if pid not in latest_risks or risk.created_at > latest_risks[pid].created_at:
            latest_risks[pid] = risk

    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    phase_progress = []
    for phase in phases:
        expected = 0.0
        if start_date:
            ps = start_date + timedelta(weeks=phase.planned_start_offset_weeks)
            pe = ps + timedelta(weeks=phase.planned_duration_weeks)
            if today < ps: expected = 0.0
            elif today > pe: expected = 100.0
            else:
                total_d = (pe - ps).days
                elapsed_d = (today - ps).days
                expected = round(min(100.0, (elapsed_d / max(total_d, 1)) * 100), 1)

        risk = latest_risks.get(phase.id)
        reported = float(risk.reported_percent) if risk else None
        variance = float(risk.variance) if risk else None

        phase_progress.append({
            "phase_id": phase.id,
            "phase_name": phase.name,
            "order_index": phase.order_index,
            "expected_percent": expected,
            "reported_percent": reported,
            "variance": variance,
            "risk_level": risk.risk_level if risk else None,
            "planned_budget": float(phase.planned_budget),
        })

    reports_result = await db.execute(
        select(ProgressReport)
        .where(ProgressReport.project_id == project_id)
        .order_by(ProgressReport.submitted_at.desc())
        .limit(5)
    )
    recent_reports = []
    for r in reports_result.scalars().all():
        recent_reports.append({
            "id": r.id,
            "wbs_phase_id": r.wbs_phase_id,
            "period_label": r.period_label,
            "reported_percent_complete": float(r.reported_percent_complete),
            "submitted_at": r.submitted_at.isoformat(),
        })

    baseline_result = await db.execute(select(Baseline).where(Baseline.project_id == project_id))
    has_baseline = baseline_result.scalar_one_or_none() is not None

    return {
        "project_id": project_id,
        "has_baseline": has_baseline,
        "days_elapsed": max(0, days_elapsed),
        "days_remaining": max(0, days_remaining),
        "total_days": total_days,
        "timeline_percent": timeline_percent,
        "total_budget": total_budget,
        "report_count": report_count,
        "team_size": team_size,
        "risk_distribution": risk_distribution,
        "total_risks": sum(risk_distribution.values()),
        "phase_progress": phase_progress,
        "recent_reports": recent_reports,
    }
