from uuid import uuid4
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models.document import Document
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.project_member import ProjectMember
from app.models.project import Project
from app.lib.file_parser import parse_file
from app.ai.client import call_extraction_ai
from app.ai.prompts import build_extraction_prompt


async def check_owner(db: AsyncSession, project_id: str, user_id: str) -> None:
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
            ProjectMember.role == "owner",
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=403, detail="Only project owners can perform this action")


async def run_extraction(db: AsyncSession, project_id: str) -> dict:
    result = await db.execute(
        select(Document).where(
            Document.project_id == project_id,
            Document.extraction_status == "pending",
        )
    )
    pending_docs = result.scalars().all()

    if not pending_docs:
        raise HTTPException(status_code=400, detail="No documents with pending status")

    for doc in pending_docs:
        if doc.extraction_status == "processing":
            raise HTTPException(status_code=409, detail="Extraction already in progress")

    for doc in pending_docs:
        doc.extraction_status = "processing"

    texts = {}
    for doc in pending_docs:
        try:
            text = parse_file(doc.file_url)
            texts[doc.type] = text
        except Exception as e:
            doc.extraction_status = "failed"
            doc.extraction_error = str(e)[:500]

    if not texts:
        await db.flush()
        raise HTTPException(status_code=400, detail="All documents failed to parse")

    try:
        prompt = build_extraction_prompt(texts)
        raw_output = await call_extraction_ai(prompt)
    except Exception as e:
        for doc in pending_docs:
            if doc.extraction_status == "processing":
                doc.extraction_status = "failed"
                doc.extraction_error = f"AI extraction failed: {str(e)[:200]}"
        await db.flush()
        raise HTTPException(status_code=503, detail=f"AI extraction failed: {str(e)[:200]}")

    project_info = raw_output.get("project_info", {})
    wbs_phases_raw = raw_output.get("wbs_phases", [])
    milestones_raw = raw_output.get("schedule_milestones", [])

    if not wbs_phases_raw:
        for doc in pending_docs:
            if doc.extraction_status == "processing":
                doc.extraction_status = "failed"
                doc.extraction_error = "AI returned no WBS phases"
        await db.flush()
        raise HTTPException(status_code=400, detail="AI extraction returned no WBS phases — please try again or enter manually")

    existing_ext = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    existing = existing_ext.scalar_one_or_none()
    if existing:
        await db.execute(delete(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id))
        await db.execute(delete(WbsPhase).where(WbsPhase.extraction_id == existing.id))
        await db.delete(existing)
        await db.flush()

    extraction = ProjectExtraction(
        id=str(uuid4()),
        project_id=project_id,
        raw_ai_output=raw_output,
        extracted_project_info=project_info,
        extraction_model="gpt-4o",
        status="draft",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(extraction)
    await db.flush()

    phase_name_to_id = {}
    for i, phase_data in enumerate(wbs_phases_raw):
        phase = WbsPhase(
            id=str(uuid4()),
            project_id=project_id,
            extraction_id=extraction.id,
            name=phase_data.get("name", f"Phase {i+1}"),
            order_index=i,
            planned_duration_weeks=phase_data.get("duration_weeks", 4),
            planned_budget=float(phase_data.get("budget", 0)),
            planned_start_offset_weeks=phase_data.get("start_offset_weeks", 0),
            status="draft",
            created_at=datetime.now(timezone.utc),
        )
        db.add(phase)
        await db.flush()
        phase_name_to_id[phase.name.lower().strip()] = phase.id

    for mile_data in milestones_raw:
        phase_name = mile_data.get("phase_name", "").lower().strip()
        wbs_phase_id = phase_name_to_id.get(phase_name)
        if not wbs_phase_id:
            for pname, pid in phase_name_to_id.items():
                if phase_name in pname or pname in phase_name:
                    wbs_phase_id = pid
                    break
        if not wbs_phase_id:
            continue

        milestone = ScheduleMilestone(
            id=str(uuid4()),
            project_id=project_id,
            wbs_phase_id=wbs_phase_id,
            title=mile_data.get("title", "Milestone"),
            period_type=mile_data.get("period_type", "month"),
            period_label=mile_data.get("period_label", ""),
            expected_percent_complete=float(mile_data.get("expected_percent_complete", 0)),
            status="draft",
            created_at=datetime.now(timezone.utc),
        )
        db.add(milestone)

    for doc in pending_docs:
        if doc.extraction_status == "processing":
            doc.extraction_status = "done"

    extracted_budget = project_info.get("total_budget")
    if extracted_budget:
        proj_result = await db.execute(select(Project).where(Project.id == project_id))
        project = proj_result.scalar_one_or_none()
        if project and (not project.budget or project.budget == 0):
            project.budget = float(extracted_budget)

    await db.flush()
    return {"success": True, "extraction_id": extraction.id}


async def get_extraction(db: AsyncSession, project_id: str) -> dict | None:
    result = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    extraction = result.scalar_one_or_none()
    if extraction is None:
        return None

    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()

    miles_result = await db.execute(
        select(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id)
    )
    milestones = miles_result.scalars().all()

    return {
        "id": extraction.id,
        "project_id": extraction.project_id,
        "status": extraction.status,
        "extracted_project_info": extraction.extracted_project_info,
        "wbs_phases": [
            {
                "id": p.id,
                "name": p.name,
                "order_index": p.order_index,
                "planned_duration_weeks": p.planned_duration_weeks,
                "planned_budget": float(p.planned_budget),
                "planned_start_offset_weeks": p.planned_start_offset_weeks,
                "status": p.status,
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
                "status": m.status,
            }
            for m in milestones
        ],
        "raw_ai_output": extraction.raw_ai_output,
        "extraction_model": extraction.extraction_model,
        "created_at": extraction.created_at,
        "updated_at": extraction.updated_at,
    }


async def update_extraction(
    db: AsyncSession, project_id: str, data: dict
) -> dict:
    from app.models.baseline import Baseline
    baseline_result = await db.execute(
        select(Baseline).where(Baseline.project_id == project_id)
    )
    if baseline_result.scalar_one_or_none() is not None:
        raise HTTPException(status_code=400, detail="Cannot edit extraction after baseline is locked")

    ext_result = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    extraction = ext_result.scalar_one_or_none()
    if extraction is None:
        raise HTTPException(status_code=404, detail="No extraction found for this project")

    if "extracted_project_info" in data:
        extraction.extracted_project_info = data["extracted_project_info"]
        extraction.updated_at = datetime.now(timezone.utc)

    if "wbs_phases" in data or "schedule_milestones" in data:
        await db.execute(delete(ScheduleMilestone).where(ScheduleMilestone.project_id == project_id))
        await db.execute(delete(WbsPhase).where(WbsPhase.project_id == project_id))
        await db.flush()

    phase_name_to_id = {}
    if "wbs_phases" in data:
        for i, phase_data in enumerate(data["wbs_phases"]):
            phase = WbsPhase(
                id=phase_data.get("id") or str(uuid4()),
                project_id=project_id,
                extraction_id=extraction.id,
                name=phase_data.get("name", f"Phase {i+1}"),
                order_index=i,
                planned_duration_weeks=phase_data.get("planned_duration_weeks", 4),
                planned_budget=float(phase_data.get("planned_budget", 0)),
                planned_start_offset_weeks=phase_data.get("planned_start_offset_weeks", 0),
                status="draft",
                created_at=datetime.now(timezone.utc),
            )
            db.add(phase)
            await db.flush()
            phase_name_to_id[phase.name.lower().strip()] = phase.id

    if "schedule_milestones" in data:
        for mile_data in data["schedule_milestones"]:
            phase_name = mile_data.get("wbs_phase_id", "")
            wbs_phase_id = phase_name_to_id.get(phase_name.lower().strip(), phase_name)

            milestone = ScheduleMilestone(
                id=mile_data.get("id") or str(uuid4()),
                project_id=project_id,
                wbs_phase_id=wbs_phase_id,
                title=mile_data.get("title", "Milestone"),
                period_type=mile_data.get("period_type", "month"),
                period_label=mile_data.get("period_label", ""),
                expected_percent_complete=float(mile_data.get("expected_percent_complete", 0)),
                status="draft",
                created_at=datetime.now(timezone.utc),
            )
            db.add(milestone)

    await db.flush()
    return {"message": "Extraction updated", "extraction_id": extraction.id}
