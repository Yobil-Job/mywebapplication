from uuid import uuid4
from datetime import date, datetime, timezone, timedelta
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.risk_assessment import RiskAssessment
from app.models.progress_report import ProgressReport
from app.models.report_media import ReportMedia
from app.models.wbs_phase import WbsPhase
from app.models.project import Project
from app.models.project_extraction import ProjectExtraction
from app.models.message import Message
from app.ai.client import call_extraction_ai, call_vision_ai
from app.ai.risk_prompts import RISK_ANALYSIS_SYSTEM_PROMPT, RISK_ANALYSIS_USER_PROMPT


def _bound_risk_level(variance: float, ai_risk_level: str | None) -> str:
    if variance <= 0:
        deterministic = "low"
    elif variance < 10:
        deterministic = "low"
    elif variance < 25:
        deterministic = "medium"
    else:
        deterministic = "high"

    if ai_risk_level and ai_risk_level.lower() in ("low", "medium", "high"):
        level_order = {"low": 0, "medium": 1, "high": 2}
        ai_val = level_order.get(ai_risk_level.lower(), 1)
        det_val = level_order.get(deterministic, 1)
        if det_val - ai_val <= 1:
            return ai_risk_level.lower()
    return deterministic


def _compute_expected_percent(
    start_date: date | None,
    phase_start_offset_weeks: int,
    phase_duration_weeks: int,
    today: date,
) -> float:
    if start_date is None:
        return 0.0
    phase_start = start_date + timedelta(weeks=phase_start_offset_weeks)
    phase_end = phase_start + timedelta(weeks=phase_duration_weeks)
    if today < phase_start:
        return 0.0
    if today >= phase_end:
        return 100.0
    total_days = (phase_end - phase_start).days
    elapsed = (today - phase_start).days
    return round(min(100.0, (elapsed / max(total_days, 1)) * 100), 1)


def _compute_cascading_impact(
    phases: list,
    behind_phase_order_index: int,
    variance: float,
    start_date: date | None,
) -> list[dict]:
    if variance < 10:
        return []

    cascading = []
    delay_days = round(variance / 100 * 7 * 4)

    for phase in phases:
        if phase.order_index > behind_phase_order_index:
            cascading.append({
                "phase_id": phase.id,
                "phase_name": phase.name,
                "note": f"Phase '{phase.name}' start may be pushed back by ~{delay_days} days due to upstream delay",
            })
    return cascading


async def run_risk_analysis(db: AsyncSession, project_id: str, report_id: str) -> RiskAssessment:
    report_result = await db.execute(
        select(ProgressReport).where(ProgressReport.id == report_id)
    )
    report = report_result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()

    ext_result = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    extraction = ext_result.scalar_one_or_none()
    start_date_str = extraction.extracted_project_info.get("start_date") if extraction else None
    start_date = None
    if start_date_str:
        try:
            start_date = date.fromisoformat(start_date_str)
        except (ValueError, TypeError):
            pass

    phase_result = await db.execute(
        select(WbsPhase).where(WbsPhase.id == report.wbs_phase_id)
    )
    phase = phase_result.scalar_one_or_none()
    if phase is None:
        raise HTTPException(status_code=400, detail="WBS phase not found")

    today = date.today()
    expected_percent = _compute_expected_percent(
        start_date, phase.planned_start_offset_weeks, phase.planned_duration_weeks, today
    )
    reported_percent = float(report.reported_percent_complete)
    variance = round(expected_percent - reported_percent, 1)

    ai_risk_level = None
    consistency_flag = "consistent"
    consistency_note = ""
    risk_reason = ""
    recommended_action = ""

    try:
        user_prompt = RISK_ANALYSIS_USER_PROMPT.format(
            project_name=project.name if project else "Unknown",
            phase_name=phase.name,
            planned_duration_weeks=phase.planned_duration_weeks,
            planned_budget=float(phase.planned_budget),
            expected_percent=expected_percent,
            start_date=start_date_str or "Unknown",
            current_date=today.isoformat(),
            reported_percent=reported_percent,
            variance=variance,
            completed_text=report.completed_text or "[None]",
            not_completed_text=report.not_completed_text or "[None]",
            reason_text=report.reason_text or "[None]",
        )
        ai_output = await call_extraction_ai(user_prompt)
        consistency_flag = ai_output.get("consistency_flag", "consistent")
        consistency_note = ai_output.get("consistency_note", "")
        ai_risk_level = ai_output.get("risk_level")
        risk_reason = ai_output.get("risk_reason", "")
        recommended_action = ai_output.get("recommended_action", "")
    except Exception:
        consistency_flag = "consistent" if variance < 10 else "inconsistent"
        consistency_note = f"AI unavailable. Variance of {variance}% suggests {'ahead of schedule' if variance <= 0 else 'risk' if variance >= 10 else 'normal progress'}."
        risk_reason = f"Based on variance of {variance}% between expected ({expected_percent}%) and reported ({reported_percent}%)."
        recommended_action = "Review progress report and verify on-site conditions."

    risk_level = _bound_risk_level(variance, ai_risk_level)

    all_phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    all_phases = list(all_phases_result.scalars().all())

    cascading_impact = []
    if risk_level in ("medium", "high"):
        cascading_impact = _compute_cascading_impact(all_phases, phase.order_index, variance, start_date)

    if cascading_impact:
        cascade_names = [c["phase_name"] for c in cascading_impact]
        recommended_action += f" Potential cascading impact on: {', '.join(cascade_names)}."

    assessment = RiskAssessment(
        id=str(uuid4()),
        report_id=report_id,
        project_id=project_id,
        wbs_phase_id=phase.id,
        expected_percent=expected_percent,
        reported_percent=reported_percent,
        variance=variance,
        consistency_flag=consistency_flag,
        consistency_note=consistency_note,
        risk_level=risk_level,
        risk_reason=risk_reason,
        recommended_action=recommended_action,
        cascading_impact=cascading_impact if cascading_impact else None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(assessment)
    await db.flush()

    try:
        from app.models.message import Message
        from app.models.user import User
        risk_emoji = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(risk_level, "⚪")
        system_content = (
            f"{risk_emoji} Risk Update — {phase.name}\n"
            f"Level: {risk_level.upper()} | Variance: {variance}%\n"
            f"Expected: {expected_percent}% | Reported: {reported_percent}%"
        )
        if risk_reason:
            system_content += f"\nReason: {risk_reason}"
        if recommended_action:
            system_content += f"\nAction: {recommended_action}"

        system_msg = Message(
            id=str(uuid4()),
            project_id=project_id,
            sender_id="system",
            sender_type="system",
            content=system_content,
            created_at=datetime.now(timezone.utc),
        )
        db.add(system_msg)
        await db.flush()
    except Exception:
        pass

    return assessment


async def run_vision_analysis(db: AsyncSession, project_id: str, report_id: str) -> str:
    report_result = await db.execute(
        select(ProgressReport).where(ProgressReport.id == report_id)
    )
    report = report_result.scalar_one_or_none()
    if report is None:
        return ""

    media_result = await db.execute(
        select(ReportMedia)
        .where(ReportMedia.report_id == report_id, ReportMedia.media_type == "image")
        .order_by(ReportMedia.order_index)
    )
    current_images = media_result.scalars().all()

    if not current_images:
        return ""

    prev_report_result = await db.execute(
        select(ProgressReport)
        .where(
            ProgressReport.project_id == project_id,
            ProgressReport.wbs_phase_id == report.wbs_phase_id,
            ProgressReport.id != report_id,
        )
        .order_by(ProgressReport.submitted_at.desc())
        .limit(1)
    )
    prev_report = prev_report_result.scalar_one_or_none()

    prev_image_urls = []
    if prev_report:
        prev_media_result = await db.execute(
            select(ReportMedia)
            .where(
                ReportMedia.report_id == prev_report.id,
                ReportMedia.media_type == "image",
            )
            .order_by(ReportMedia.order_index)
            .limit(4)
        )
        prev_images = prev_media_result.scalars().all()
        prev_image_urls = [m.file_url for m in prev_images]

    current_image_urls = [m.file_url for m in current_images[:4]]

    phase_result = await db.execute(
        select(WbsPhase).where(WbsPhase.id == report.wbs_phase_id)
    )
    phase = phase_result.scalar_one_or_none()

    vision_system = (
        "You are a construction site photo analyst. "
        "Analyze the provided images for construction progress, safety concerns, and quality issues. "
        "Be specific and factual. Respond in 2-4 concise bullet points."
    )

    image_section = "CURRENT REPORT PHOTOS:"
    for i, url in enumerate(current_image_urls, 1):
        image_section += f"\n- Image {i}: {url}"

    if prev_image_urls:
        image_section += "\n\nPREVIOUS REPORT PHOTOS (for comparison):"
        for i, url in enumerate(prev_image_urls, 1):
            image_section += f"\n- Image {i}: {url}"

    vision_prompt = f"""Analyze these construction site photos.

Phase: {phase.name if phase else 'Unknown'}
Reported progress: {float(report.reported_percent_complete)}%
Completed work: {report.completed_text or 'Not specified'}

{image_section}

Provide:
1. Visual progress assessment (does the site look consistent with {float(report.reported_percent_complete)}% completion?)
2. Any visible safety concerns (missing PPE, unprotected edges, housekeeping issues)
3. Quality observations (material storage, workmanship)
4. Comparison with previous photos if available (progress since last report)"""

    try:
        vision_response = await call_vision_ai(
            system_prompt=vision_system,
            user_prompt=vision_prompt,
            image_urls=current_image_urls + prev_image_urls,
        )
        vision_findings = vision_response.strip()

        if vision_findings:
            assessment_result = await db.execute(
                select(RiskAssessment)
                .where(RiskAssessment.report_id == report_id)
                .order_by(RiskAssessment.created_at.desc())
                .limit(1)
            )
            assessment = assessment_result.scalar_one_or_none()
            if assessment:
                assessment.risk_reason += f"\n\nVisual analysis: {vision_findings}"
                await db.flush()

            system_content = (
                f"📸 Visual Analysis — {phase.name if phase else 'Unknown Phase'}\n"
                f"{vision_findings}"
            )
            system_msg = Message(
                id=str(uuid4()),
                project_id=project_id,
                sender_id="system",
                sender_type="system",
                content=system_content,
                created_at=datetime.now(timezone.utc),
            )
            db.add(system_msg)
            await db.flush()

        return vision_findings
    except Exception:
        return ""


async def list_risks(db: AsyncSession, project_id: str) -> list[dict]:
    result = await db.execute(
        select(RiskAssessment, WbsPhase.name)
        .join(WbsPhase, RiskAssessment.wbs_phase_id == WbsPhase.id)
        .where(RiskAssessment.project_id == project_id)
        .order_by(RiskAssessment.created_at.desc())
    )
    rows = result.all()

    return [
        {
            "id": r.id,
            "report_id": r.report_id,
            "project_id": r.project_id,
            "wbs_phase_id": r.wbs_phase_id,
            "wbs_phase_name": phase_name,
            "expected_percent": float(r.expected_percent),
            "reported_percent": float(r.reported_percent),
            "variance": float(r.variance),
            "consistency_flag": r.consistency_flag,
            "consistency_note": r.consistency_note,
            "risk_level": r.risk_level,
            "risk_reason": r.risk_reason,
            "recommended_action": r.recommended_action,
            "cascading_impact": r.cascading_impact,
            "created_at": r.created_at,
        }
        for r, phase_name in rows
    ]


async def get_latest_risks(db: AsyncSession, project_id: str) -> list[dict]:
    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    latest_risks = []
    for phase in phases:
        result = await db.execute(
            select(RiskAssessment, WbsPhase.name)
            .join(WbsPhase, RiskAssessment.wbs_phase_id == WbsPhase.id)
            .where(
                RiskAssessment.project_id == project_id,
                RiskAssessment.wbs_phase_id == phase.id,
            )
            .order_by(RiskAssessment.created_at.desc())
            .limit(1)
        )
        row = result.one_or_none()
        if row:
            r, phase_name = row
            latest_risks.append({
                "id": r.id,
                "report_id": r.report_id,
                "project_id": r.project_id,
                "wbs_phase_id": r.wbs_phase_id,
                "wbs_phase_name": phase_name,
                "expected_percent": float(r.expected_percent),
                "reported_percent": float(r.reported_percent),
                "variance": float(r.variance),
                "consistency_flag": r.consistency_flag,
                "consistency_note": r.consistency_note,
                "risk_level": r.risk_level,
                "risk_reason": r.risk_reason,
                "recommended_action": r.recommended_action,
                "cascading_impact": r.cascading_impact,
                "created_at": r.created_at,
            })
        else:
            latest_risks.append({
                "id": None,
                "report_id": None,
                "project_id": project_id,
                "wbs_phase_id": phase.id,
                "wbs_phase_name": phase.name,
                "expected_percent": None,
                "reported_percent": None,
                "variance": None,
                "consistency_flag": None,
                "consistency_note": None,
                "risk_level": None,
                "risk_reason": None,
                "recommended_action": None,
                "cascading_impact": None,
                "created_at": None,
            })
    return latest_risks
