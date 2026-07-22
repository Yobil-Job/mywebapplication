from uuid import uuid4
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.message import Message
from app.models.ai_conversation import AiConversation
from app.models.ai_message import AiMessage
from app.models.user import User
from app.models.baseline import Baseline
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.progress_report import ProgressReport
from app.models.risk_assessment import RiskAssessment
from app.models.project import Project
from app.ai.client import call_extraction_ai, call_chat_ai


# ── Human Chat ──

async def send_message(db: AsyncSession, project_id: str, user_id: str, content: str) -> dict:
    msg = Message(
        id=str(uuid4()),
        project_id=project_id,
        sender_id=user_id,
        sender_type="human",
        content=content,
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)
    await db.flush()

    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()

    return {
        "id": msg.id,
        "project_id": msg.project_id,
        "sender_id": msg.sender_id,
        "sender_name": user.name if user else "Unknown",
        "sender_type": msg.sender_type,
        "content": msg.content,
        "created_at": msg.created_at,
    }


async def list_messages(db: AsyncSession, project_id: str, limit: int = 50, offset: int = 0) -> list[dict]:
    result = await db.execute(
        select(Message)
        .where(Message.project_id == project_id)
        .order_by(Message.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    msgs = result.scalars().all()

    output = []
    for msg in msgs:
        sender_name = "System"
        if msg.sender_type != "system":
            user_result = await db.execute(select(User).where(User.id == msg.sender_id))
            user = user_result.scalar_one_or_none()
            sender_name = user.name if user else "Unknown"

        output.append({
            "id": msg.id,
            "project_id": msg.project_id,
            "sender_id": msg.sender_id,
            "sender_name": sender_name,
            "sender_type": msg.sender_type,
            "content": msg.content,
            "created_at": msg.created_at,
        })
    return output


# ── AI Assistant ──

async def _build_project_context(db: AsyncSession, project_id: str) -> str:
    parts = []

    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project:
        parts.append(f"PROJECT: {project.name}")
        parts.append(f"Location: {project.location or 'Not specified'}")
        parts.append(f"Budget: ${float(project.budget):,.0f}" if project.budget else "Budget: Not specified")
        parts.append(f"Duration: {project.duration_months} months" if project.duration_months else "")

    ext_result = await db.execute(
        select(ProjectExtraction).where(ProjectExtraction.project_id == project_id)
    )
    extraction = ext_result.scalar_one_or_none()
    if extraction:
        info = extraction.extracted_project_info
        parts.append(f"Contractor: {info.get('contractor_name', 'Unknown')}")
        parts.append(f"Start date: {info.get('start_date', 'Unknown')}")
        parts.append(f"End date: {info.get('end_date', 'Unknown')}")
        parts.append(f"Total budget: ${info.get('total_budget', 0):,.0f}")

    phases_result = await db.execute(
        select(WbsPhase).where(WbsPhase.project_id == project_id).order_by(WbsPhase.order_index)
    )
    phases = phases_result.scalars().all()
    if phases:
        parts.append("\nWORK BREAKDOWN STRUCTURE:")
        for p in phases:
            parts.append(
                f"  Phase {p.order_index + 1}: {p.name} — "
                f"{p.planned_duration_weeks} weeks, "
                f"${float(p.planned_budget):,.0f} budget"
            )

    risks_result = await db.execute(
        select(RiskAssessment, WbsPhase.name)
        .join(WbsPhase, RiskAssessment.wbs_phase_id == WbsPhase.id)
        .where(RiskAssessment.project_id == project_id)
        .order_by(RiskAssessment.created_at.desc())
    )
    all_risks = risks_result.all()
    latest_risks = {}
    for risk, phase_name in all_risks:
        if risk.wbs_phase_id not in latest_risks:
            latest_risks[risk.wbs_phase_id] = (risk, phase_name)

    if latest_risks:
        parts.append("\nRISK STATUS (latest per phase):")
        for pid, (risk, phase_name) in latest_risks.items():
            parts.append(
                f"  {phase_name}: risk={risk.risk_level.upper()}, "
                f"expected={risk.expected_percent}%, reported={risk.reported_percent}%, "
                f"variance={risk.variance}%"
            )
            if risk.risk_reason:
                parts.append(f"    Reason: {risk.risk_reason}")
            if risk.recommended_action:
                parts.append(f"    Action: {risk.recommended_action}")

    reports_result = await db.execute(
        select(ProgressReport, WbsPhase.name)
        .join(WbsPhase, ProgressReport.wbs_phase_id == WbsPhase.id)
        .where(ProgressReport.project_id == project_id)
        .order_by(ProgressReport.submitted_at.desc())
        .limit(5)
    )
    reports = reports_result.all()
    if reports:
        parts.append("\nRECENT PROGRESS REPORTS:")
        for report, phase_name in reports:
            parts.append(
                f"  [{report.period_label}] {phase_name}: "
                f"{report.reported_percent_complete}% complete"
            )
            if report.completed_text:
                parts.append(f"    Completed: {report.completed_text[:150]}")
            if report.not_completed_text:
                parts.append(f"    Not completed: {report.not_completed_text[:150]}")

    return "\n".join(parts)


AI_ASSISTANT_SYSTEM_PROMPT = """You are an AI Construction Project Assistant for the Sitesense platform.
You answer questions about a construction project using ONLY the data provided in the context below.
Rules:
- Answer ONLY from the provided context. If the information isn't in the context, say "I don't have that information in the current project data."
- Be specific and reference actual numbers, phase names, and risk levels from the context.
- If asked about risks, always reference the specific phase and risk level.
- If asked about schedule, reference the baseline dates and current phase status.
- Never make up data or predictions not supported by the context.
- You can suggest actions based on the risk data provided.
- Format your response using markdown: use **bold** for key values, bullet lists (- ) for multi-point answers, ### headings for sections, and > blockquotes for recommendations.
- Keep answers concise unless the user asks for detail."""

AI_ASSISTANT_USER_PROMPT_TEMPLATE = """PROJECT DATA CONTEXT:
{context}

CONVERSATION HISTORY:
{history}

USER QUESTION: {question}

Answer the question using ONLY the project data above. Be specific with numbers and phase names."""


async def ai_chat(db: AsyncSession, project_id: str, user_id: str, message: str) -> dict:
    conv_result = await db.execute(
        select(AiConversation).where(AiConversation.project_id == project_id)
    )
    conversation = conv_result.scalar_one_or_none()
    if conversation is None:
        conversation = AiConversation(
            id=str(uuid4()),
            project_id=project_id,
            user_id=user_id,
            created_at=datetime.now(timezone.utc),
        )
        db.add(conversation)
        await db.flush()

    user_msg = AiMessage(
        id=str(uuid4()),
        conversation_id=conversation.id,
        role="user",
        content=message,
        created_at=datetime.now(timezone.utc),
    )
    db.add(user_msg)
    await db.flush()

    context = await _build_project_context(db, project_id)

    history_result = await db.execute(
        select(AiMessage)
        .where(AiMessage.conversation_id == conversation.id)
        .order_by(AiMessage.created_at.asc())
        .limit(20)
    )
    history_msgs = history_result.scalars().all()
    history_text = "\n".join(
        f"{'User' if m.role == 'user' else 'Assistant'}: {m.content}"
        for m in history_msgs[:-1]
    ) or "No previous messages."

    try:
        user_prompt = AI_ASSISTANT_USER_PROMPT_TEMPLATE.format(
            context=context,
            history=history_text,
            question=message,
        )
        assistant_content = await call_chat_ai(AI_ASSISTANT_SYSTEM_PROMPT, user_prompt)
    except Exception as e:
        assistant_content = (
            f"I'm sorry, I encountered an error analyzing your question. "
            f"Please try again. (Error: {str(e)[:100]})"
        )

    assistant_msg = AiMessage(
        id=str(uuid4()),
        conversation_id=conversation.id,
        role="assistant",
        content=assistant_content,
        created_at=datetime.now(timezone.utc),
    )
    db.add(assistant_msg)
    await db.flush()

    return {
        "conversation_id": conversation.id,
        "user_message": {
            "id": user_msg.id,
            "role": "user",
            "content": user_msg.content,
            "created_at": user_msg.created_at.isoformat(),
        },
        "assistant_message": {
            "id": assistant_msg.id,
            "role": "assistant",
            "content": assistant_msg.content,
            "created_at": assistant_msg.created_at.isoformat(),
        },
    }


async def get_ai_history(db: AsyncSession, project_id: str) -> dict | None:
    conv_result = await db.execute(
        select(AiConversation).where(AiConversation.project_id == project_id)
    )
    conversation = conv_result.scalar_one_or_none()
    if conversation is None:
        return None

    msgs_result = await db.execute(
        select(AiMessage)
        .where(AiMessage.conversation_id == conversation.id)
        .order_by(AiMessage.created_at.asc())
    )
    messages = msgs_result.scalars().all()

    return {
        "conversation_id": conversation.id,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at,
            }
            for m in messages
        ],
    }
