from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.risk import RiskAssessmentResponse
from app.services.risk import run_risk_analysis, list_risks, get_latest_risks

router = APIRouter(tags=["risk"])


@router.post(
    "/projects/{project_id}/reports/{report_id}/analyze",
    response_model=RiskAssessmentResponse,
    status_code=200,
    summary="Trigger AI risk analysis",
    description=(
        "Runs GPT-4o risk analysis on a progress report. The AI compares reported vs. expected "
        "progress, checks consistency, classifies risk level (low/medium/high), and identifies "
        "cascading impacts on downstream phases."
    ),
    responses={
        200: {"description": "Risk analysis completed"},
        404: {"description": "Report or baseline not found"},
    },
)
async def analyze_report(
    project_id: str,
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assessment = await run_risk_analysis(db, project_id=project_id, report_id=report_id)

    from sqlalchemy import select as sa_select
    from app.models.wbs_phase import WbsPhase
    phase_result = await db.execute(sa_select(WbsPhase.name).where(WbsPhase.id == assessment.wbs_phase_id))
    phase_name = phase_result.scalar_one_or_none() or ""

    return {
        "id": assessment.id,
        "report_id": assessment.report_id,
        "project_id": assessment.project_id,
        "wbs_phase_id": assessment.wbs_phase_id,
        "wbs_phase_name": phase_name,
        "expected_percent": float(assessment.expected_percent),
        "reported_percent": float(assessment.reported_percent),
        "variance": float(assessment.variance),
        "consistency_flag": assessment.consistency_flag,
        "consistency_note": assessment.consistency_note,
        "risk_level": assessment.risk_level,
        "risk_reason": assessment.risk_reason,
        "recommended_action": assessment.recommended_action,
        "cascading_impact": assessment.cascading_impact,
        "created_at": assessment.created_at,
    }


@router.get(
    "/projects/{project_id}/risks",
    response_model=list[RiskAssessmentResponse],
    summary="List all risk assessments",
    description="Returns all risk assessments for the project, ordered by most recent first.",
)
async def get_all_risks(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await list_risks(db, project_id=project_id)


@router.get(
    "/projects/{project_id}/risks/latest",
    response_model=list[RiskAssessmentResponse],
    summary="Get latest risk per phase",
    description=(
        "Returns one risk assessment per WBS phase -- the most recent analysis for each phase. "
        "Phases with no reports show null risk_level. Use this for the risk dashboard panel."
    ),
)
async def get_latest_risk_per_phase(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_latest_risks(db, project_id=project_id)
