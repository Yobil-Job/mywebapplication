from datetime import date, datetime, timezone, timedelta
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.baseline import Baseline
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.project import Project
from app.models.progress_report import ProgressReport
from app.models.risk_assessment import RiskAssessment


async def get_dashboard(db: AsyncSession, project_id: str) -> dict:
    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    bl_result = await db.execute(select(Baseline).where(Baseline.project_id == project_id))
    baseline = bl_result.scalar_one_or_none()
    has_baseline = baseline is not None

    ext_result = await db.execute(select(ProjectExtraction).where(ProjectExtraction.project_id == project_id))
    extraction = ext_result.scalar_one_or_none()
    project_info = extraction.extracted_project_info if extraction else {}

    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    miles_result = await db.execute(
        select(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id)
    )
    milestones = miles_result.scalars().all()

    start_date = _parse_date(project_info.get("start_date"))
    end_date = _parse_date(project_info.get("end_date"))
    total_budget = project_info.get("total_budget") or float(project.budget or 0)

    today = date.today()

    current_phase = _compute_current_phase(phases, start_date, today)
    total_phases = len(phases)

    phase_breakdown = []
    for phase in phases:
        phase_start = _offset_date(start_date, phase.planned_start_offset_weeks)
        phase_end = _offset_date(start_date, phase.planned_start_offset_weeks + phase.planned_duration_weeks)

        if phase_start and phase_end:
            if today < phase_start:
                expected_percent = 0.0
            elif today > phase_end:
                expected_percent = 100.0
            else:
                total_days = (phase_end - phase_start).days
                elapsed_days = (today - phase_start).days
                expected_percent = round(min(100.0, (elapsed_days / max(total_days, 1)) * 100), 1)
        else:
            expected_percent = 0.0

        phase_milestones = [
            {
                "id": m.id,
                "title": m.title,
                "period_type": m.period_type,
                "period_label": m.period_label,
                "expected_percent_complete": float(m.expected_percent_complete),
            }
            for m in milestones if m.wbs_phase_id == phase.id
        ]

        phase_breakdown.append({
            "id": phase.id,
            "name": phase.name,
            "order_index": phase.order_index,
            "planned_duration_weeks": phase.planned_duration_weeks,
            "planned_budget": float(phase.planned_budget),
            "planned_start_offset_weeks": phase.planned_start_offset_weeks,
            "planned_start_date": phase_start.isoformat() if phase_start else None,
            "planned_end_date": phase_end.isoformat() if phase_end else None,
            "expected_percent": expected_percent,
            "is_current": current_phase["id"] == phase.id if current_phase else False,
            "milestones": phase_milestones,
        })

    # 9. Check if any reports exist
    reports_result = await db.execute(
        select(func.count()).select_from(ProgressReport).where(ProgressReport.project_id == project_id)
    )
    report_count = reports_result.scalar()
    has_reports = report_count > 0

    # 10. Get latest risk assessments per phase (Phase 5 data)
    risks_result = await db.execute(
        select(RiskAssessment).where(RiskAssessment.project_id == project_id)
    )
    all_risks = risks_result.scalars().all()

    latest_risk_by_phase = {}
    for risk in all_risks:
        pid = risk.wbs_phase_id
        if pid not in latest_risk_by_phase or risk.created_at > latest_risk_by_phase[pid].created_at:
            latest_risk_by_phase[pid] = risk

    # 11. Timeline status — worst risk level across all phases
    risk_order = {"low": 0, "medium": 1, "high": 2}
    worst_risk = "low"
    for risk in latest_risk_by_phase.values():
        if risk_order.get(risk.risk_level, 0) > risk_order.get(worst_risk, 0):
            worst_risk = risk.risk_level

    if not has_reports:
        timeline_status = "On Track"
        timeline_color = "green"
    elif worst_risk == "high":
        timeline_status = "Delayed"
        timeline_color = "red"
    elif worst_risk == "medium":
        timeline_status = "At Risk"
        timeline_color = "yellow"
    else:
        timeline_status = "On Track"
        timeline_color = "green"

    # 12. Budget status — proxy from risk data
    if not has_reports:
        budget_status = "Normal"
        budget_color = "green"
    else:
        has_budget_risk = any(r.risk_level == "high" for r in latest_risk_by_phase.values())
        has_budget_warning = any(r.risk_level == "medium" for r in latest_risk_by_phase.values())
        if has_budget_risk:
            budget_status = "Over"
            budget_color = "red"
        elif has_budget_warning:
            budget_status = "Warning"
            budget_color = "yellow"
        else:
            budget_status = "Normal"
            budget_color = "green"

    # 13. Health score — 100 if no reports, else compute from risk variance
    health_score = None
    if has_reports and latest_risk_by_phase:
        risk_penalties = {"low": 0, "medium": 15, "high": 35}
        total_penalty = sum(
            risk_penalties.get(r.risk_level, 0) for r in latest_risk_by_phase.values()
        )
        phase_count = max(len(latest_risk_by_phase), 1)
        avg_penalty = total_penalty / phase_count
        health_score = max(0, round(100 - avg_penalty, 1))
    elif has_reports:
        health_score = 100.0

    return {
        "project_id": project_id,
        "project_name": project.name,
        "has_baseline": has_baseline,
        "has_reports": has_reports,
        "project_info": {
            "contractor_name": project_info.get("contractor_name"),
            "start_date": project_info.get("start_date"),
            "end_date": project_info.get("end_date"),
            "total_budget": total_budget,
            "duration_months": project.duration_months,
        },
        "summary": {
            "health_score": health_score,
            "timeline_status": timeline_status,
            "timeline_color": timeline_color,
            "budget_status": budget_status,
            "budget_color": budget_color,
            "current_phase": {
                "name": current_phase["name"] if current_phase else None,
                "order_index": current_phase["order_index"] if current_phase else None,
                "phase_x_of_y": f"Phase {(current_phase['order_index'] + 1) if current_phase else 0} of {total_phases}",
            } if current_phase else None,
            "total_phases": total_phases,
        },
        "phase_breakdown": phase_breakdown,
        "budget_breakdown": [
            {
                "phase_name": p["name"],
                "planned_budget": p["planned_budget"],
                "budget_percent": round((p["planned_budget"] / total_budget * 100), 1) if total_budget > 0 else 0,
            }
            for p in phase_breakdown
        ],
        "risk_summary": [
            {
                "phase_id": phase.id,
                "phase_name": phase.name,
                "risk_level": latest_risk_by_phase[phase.id].risk_level if phase.id in latest_risk_by_phase else None,
                "variance": float(latest_risk_by_phase[phase.id].variance) if phase.id in latest_risk_by_phase else None,
            }
            for phase in phases
        ],
        "total_planned_budget": total_budget,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }


def _compute_current_phase(phases: list, start_date: date | None, today: date) -> dict | None:
    if not phases or not start_date:
        return phases[0] if phases else None

    for phase in phases:
        phase_start = _offset_date(start_date, phase.planned_start_offset_weeks)
        phase_end = _offset_date(start_date, phase.planned_start_offset_weeks + phase.planned_duration_weeks)
        if phase_start and phase_end and phase_start <= today <= phase_end:
            return {"id": phase.id, "name": phase.name, "order_index": phase.order_index}

    first_phase = phases[0]
    first_start = _offset_date(start_date, first_phase.planned_start_offset_weeks)
    if first_start and today < first_start:
        return {"id": first_phase.id, "name": first_phase.name, "order_index": first_phase.order_index}

    last_phase = phases[-1]
    last_end = _offset_date(start_date, last_phase.planned_start_offset_weeks + last_phase.planned_duration_weeks)
    if last_end and today > last_end:
        return {"id": last_phase.id, "name": last_phase.name, "order_index": last_phase.order_index}

    return {"id": first_phase.id, "name": first_phase.name, "order_index": first_phase.order_index}


def _parse_date(date_str: str | None) -> date | None:
    if not date_str:
        return None
    try:
        return date.fromisoformat(date_str)
    except (ValueError, TypeError):
        return None


def _offset_date(base: date | None, offset_weeks: int) -> date | None:
    if base is None:
        return None
    return base + timedelta(weeks=offset_weeks)
