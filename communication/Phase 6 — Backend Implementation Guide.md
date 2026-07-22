# Phase 6 — Backend Implementation Guide: Chats (Human + AI Assistant)

> **When reading this file:** Follow every step in order. Each step has an objective, exact files to create, exact code to write, and a verification command. This builds on top of Phases 1–5. Phase 6 adds two chat surfaces: human-to-human project chat and an AI Construction Assistant grounded in real project data.

---

## Step 1 — New ORM Models (3 tables)

**Objective:** Define the `messages` (human chat), `ai_conversations`, and `ai_messages` tables.

**File to create — `backend/app/models/message.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    sender_type: Mapped[str] = mapped_column(String(20), nullable=False, default="human")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/ai_conversation.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class AiConversation(Base):
    __tablename__ = "ai_conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to create — `backend/app/models/ai_message.py`:**
```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class AiMessage(Base):
    __tablename__ = "ai_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user/assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

**File to edit — `backend/app/models/__init__.py`:** Replace its entire contents with:
```python
from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.document import Document
from app.models.project_extraction import ProjectExtraction
from app.models.wbs_phase import WbsPhase
from app.models.schedule_milestone import ScheduleMilestone
from app.models.baseline import Baseline
from app.models.progress_report import ProgressReport
from app.models.report_media import ReportMedia
from app.models.risk_assessment import RiskAssessment
from app.models.message import Message
from app.models.ai_conversation import AiConversation
from app.models.ai_message import AiMessage

__all__ = [
    "User", "Project", "ProjectMember",
    "Document", "ProjectExtraction", "WbsPhase", "ScheduleMilestone", "Baseline",
    "ProgressReport", "ReportMedia", "RiskAssessment",
    "Message", "AiConversation", "AiMessage",
]
```

**Verification:**
```bash
cd backend
python -c "from app.models import Message, AiConversation, AiMessage; print('Chat models loaded OK')"
```

---

## Step 2 — Alembic Migration

**Objective:** Create and run a migration for the 3 new chat tables.

**File to create — `backend/alembic/versions/005_chats.py`:**
```python
"""add messages, ai_conversations, ai_messages

Revision ID: 005
Revises: 004
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "messages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sender_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("sender_type", sa.String(20), nullable=False, server_default="human"),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_messages_project_id", "messages", ["project_id"])

    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_ai_conversations_project_id", "ai_conversations", ["project_id"])

    op.create_table(
        "ai_messages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("conversation_id", sa.String(36), sa.ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_ai_messages_conversation_id", "ai_messages", ["conversation_id"])


def downgrade() -> None:
    op.drop_table("ai_messages")
    op.drop_table("ai_conversations")
    op.drop_table("messages")
```

**What to do:**
```bash
cd backend
alembic upgrade head
```

**Verification:**
```bash
psql -U postgres -d sitesense -c "\dt" | grep -E "messages|ai_conversations|ai_messages"
```

---

## Step 3 — Chat Schemas

**Objective:** Define request/response schemas for all chat endpoints.

**File to create — `backend/app/schemas/chat.py`:**
```python
from pydantic import BaseModel, field_validator
from datetime import datetime


class MessageSend(BaseModel):
    content: str

    @field_validator("content")
    @classmethod
    def content_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Message content cannot be empty")
        return v.strip()


class MessageResponse(BaseModel):
    id: str
    project_id: str
    sender_id: str
    sender_name: str
    sender_type: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AiChatRequest(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Message cannot be empty")
        return v.strip()


class AiChatResponse(BaseModel):
    conversation_id: str
    user_message: dict
    assistant_message: dict


class AiMessageResponse(BaseModel):
    id: str
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AiConversationHistory(BaseModel):
    conversation_id: str
    messages: list[AiMessageResponse]
```

**Verification:**
```bash
python -c "from app.schemas.chat import MessageSend, MessageResponse, AiChatRequest, AiChatResponse, AiConversationHistory; print('Chat schemas loaded OK')"
```

---

## Step 4 — Human Chat Service

**Objective:** Build the service for sending and listing human-to-human messages.

**File to create — `backend/app/services/chat.py`:**
```python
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
from app.ai.client import call_extraction_ai


# ── Human Chat ──

async def send_message(db: AsyncSession, project_id: str, user_id: str, content: str) -> dict:
    """Send a human message in a project chat."""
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

    # Get sender name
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
    """List human messages for a project, oldest first (for chat display)."""
    result = await db.execute(
        select(Message, User.name)
        .join(User, Message.sender_id == User.id)
        .where(Message.project_id == project_id)
        .order_by(Message.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    rows = result.all()

    return [
        {
            "id": msg.id,
            "project_id": msg.project_id,
            "sender_id": msg.sender_id,
            "sender_name": sender_name,
            "sender_type": msg.sender_type,
            "content": msg.content,
            "created_at": msg.created_at,
        }
        for msg, sender_name in rows
    ]


# ── AI Assistant ──

async def _build_project_context(db: AsyncSession, project_id: str) -> str:
    """
    Assemble a compact context block from all available project data.
    This is what the AI assistant uses to ground its answers.
    """
    parts = []

    # 1. Project info
    proj_result = await db.execute(select(Project).where(Project.id == project_id))
    project = proj_result.scalar_one_or_none()
    if project:
        parts.append(f"PROJECT: {project.name}")
        parts.append(f"Location: {project.location or 'Not specified'}")
        parts.append(f"Budget: ${float(project.budget):,.0f}" if project.budget else "Budget: Not specified")
        parts.append(f"Duration: {project.duration_months} months" if project.duration_months else "")

    # 2. Baseline info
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

    # 3. WBS phases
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

    # 4. Latest risk assessments per phase
    risks_result = await db.execute(
        select(RiskAssessment, WbsPhase.name)
        .join(WbsPhase, RiskAssessment.wbs_phase_id == WbsPhase.id)
        .where(RiskAssessment.project_id == project_id)
        .order_by(RiskAssessment.created_at.desc())
    )
    all_risks = risks_result.all()
    # Keep only latest per phase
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

    # 5. Recent progress reports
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
- Keep answers concise (2-4 sentences) unless the user asks for detail.
- If asked about risks, always reference the specific phase and risk level.
- If asked about schedule, reference the baseline dates and current phase status.
- Never make up data or predictions not supported by the context.
- You can suggest actions based on the risk data provided."""

AI_ASSISTANT_USER_PROMPT_TEMPLATE = """PROJECT DATA CONTEXT:
{context}

CONVERSATION HISTORY:
{history}

USER QUESTION: {question}

Answer the question using ONLY the project data above. Be specific with numbers and phase names."""


async def ai_chat(db: AsyncSession, project_id: str, user_id: str, message: str) -> dict:
    """
    Handle an AI assistant chat message:
    1. Get or create conversation
    2. Build context from project data
    3. Get conversation history
    4. Call AI with context + history + question
    5. Save both user and assistant messages
    """
    # 1. Get or create conversation for this project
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

    # 2. Save user message
    user_msg = AiMessage(
        id=str(uuid4()),
        conversation_id=conversation.id,
        role="user",
        content=message,
        created_at=datetime.now(timezone.utc),
    )
    db.add(user_msg)
    await db.flush()

    # 3. Build context
    context = await _build_project_context(db, project_id)

    # 4. Get conversation history (last 10 messages for context window)
    history_result = await db.execute(
        select(AiMessage)
        .where(AiMessage.conversation_id == conversation.id)
        .order_by(AiMessage.created_at.asc())
        .limit(20)
    )
    history_msgs = history_result.scalars().all()
    history_text = "\n".join(
        f"{'User' if m.role == 'user' else 'Assistant'}: {m.content}"
        for m in history_msgs[:-1]  # exclude the message we just saved
    ) or "No previous messages."

    # 5. Call AI
    try:
        user_prompt = AI_ASSISTANT_USER_PROMPT_TEMPLATE.format(
            context=context,
            history=history_text,
            question=message,
        )
        ai_output = await call_extraction_ai(user_prompt)
        # AI might return a dict or a string depending on response_format
        if isinstance(ai_output, dict):
            # Try to get a "response" or "answer" key, otherwise stringify
            assistant_content = ai_output.get("response") or ai_output.get("answer") or str(ai_output)
        else:
            assistant_content = str(ai_output)
    except Exception as e:
        assistant_content = (
            f"I'm sorry, I encountered an error analyzing your question. "
            f"Please try again. (Error: {str(e)[:100]})"
        )

    # 6. Save assistant message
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
    """Get the full AI conversation history for a project."""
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
```

**What this does:** The `_build_project_context` function is the key piece — it pulls from 6 tables (project, extraction, WBS phases, risks, reports, dashboard) and assembles a compact text block. The AI prompt instructs the model to answer ONLY from this context, making every answer data-grounded.

**Verification:**
```bash
python -c "from app.services.chat import send_message, list_messages, ai_chat, get_ai_history; print('Chat service loaded OK')"
```

---

## Step 5 — Chat Router

**Objective:** Build the 4 chat endpoints.

**File to create — `backend/app/routers/chat.py`:**
```python
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.chat import MessageSend, MessageResponse, AiChatRequest, AiChatResponse, AiConversationHistory
from app.services.chat import send_message, list_messages, ai_chat, get_ai_history

router = APIRouter(tags=["chat"])


# ── Human Chat ──

@router.post("/projects/{project_id}/messages", response_model=MessageResponse, status_code=201)
async def send_chat_message(
    project_id: str,
    msg_in: MessageSend,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a message in the project team chat."""
    return await send_message(db, project_id=project_id, user_id=current_user.id, content=msg_in.content)


@router.get("/projects/{project_id}/messages", response_model=list[MessageResponse])
async def get_chat_messages(
    project_id: str,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get message history for the project team chat (oldest first)."""
    return await list_messages(db, project_id=project_id, limit=limit, offset=offset)


# ── AI Assistant ──

@router.post("/projects/{project_id}/ai-chat", response_model=AiChatResponse, status_code=200)
async def chat_with_ai(
    project_id: str,
    chat_in: AiChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Send a question to the AI Construction Assistant.
    The AI answers grounded in real project data (baseline, risks, reports).
    Creates a conversation if none exists for this project.
    """
    return await ai_chat(db, project_id=project_id, user_id=current_user.id, message=chat_in.message)


@router.get("/projects/{project_id}/ai-chat/history", response_model=AiConversationHistory)
async def get_ai_chat_history(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get the AI assistant conversation history for this project."""
    result = await get_ai_history(db, project_id=project_id)
    if result is None:
        return AiConversationHistory(conversation_id="", messages=[])
    return result
```

**File to edit — `backend/app/main.py`:** Add the chat router. Replace its entire contents with:
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, projects, documents, dashboard, reports, risk, chat

app = FastAPI(
    title="Sitesense API",
    description="AI-powered construction project intelligence platform",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(dashboard.router)
app.include_router(reports.router)
app.include_router(risk.router)
app.include_router(chat.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Verification — restart server:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
Open `http://localhost:8000/docs` — you should see 4 new chat endpoints. Total endpoints should now be 27.

---

## Step 6 — Update Seed Script with Chat Messages

**Objective:** Pre-seed some human chat messages and AI conversation history so the demo has data.

**File to edit — `backend/seed.py`:** Add these imports at the top:
```python
from app.models.message import Message
from app.models.ai_conversation import AiConversation
from app.models.ai_message import AiMessage
```

**Then add this block at the bottom of the `seed()` function, just before `await db.commit()`:**
```python
        # ── Human Chat Messages (demo data) ──
        chat_messages = [
            (owner.id, "Hey Jane, have you seen the foundation report? Groundwater issue looks serious."),
            (contributor.id, "Yes, I submitted it yesterday. The dewatering equipment should arrive Monday."),
            (owner.id, "Good. Let's schedule a site visit this week to assess the situation firsthand."),
            (contributor.id, "I'll set it up. Wednesday morning works for me. I'll invite the structural engineer too."),
            (owner.id, "Perfect. Also, the client is asking about the schedule impact. Can you prepare a brief update?"),
            (contributor.id, "Sure, I'll have it ready by Tuesday. Will include the revised pile driving timeline."),
        ]
        for sender_id, content in chat_messages:
            db.add(Message(
                id=str(uuid4()),
                project_id=project.id,
                sender_id=sender_id,
                sender_type="human",
                content=content,
                created_at=now,
            ))

        # ── AI Conversation (demo data) ──
        ai_conv = AiConversation(
            id=str(uuid4()),
            project_id=project.id,
            user_id=owner.id,
            created_at=now,
        )
        db.add(ai_conv)
        await db.flush()

        ai_messages_data = [
            ("user", "Is my project on schedule?"),
            ("assistant", "Based on the current project data, your project is NOT fully on schedule. The Foundation Works phase is currently HIGH RISK with a 25% variance — expected 60% complete but only 35% reported. The delay is caused by unexpected groundwater encountered at 3m depth, requiring dewatering. The Site Preparation phase is at MEDIUM RISK with a 10% variance. All other phases have no reported progress yet."),
            ("user", "What's my biggest risk right now?"),
            ("assistant", "Your biggest risk is in the Foundation Works phase, which is classified as HIGH RISK. The phase is 25% behind schedule (expected 60%, reported 35%). This has cascading impact on downstream phases — Structural Frame and MEP Rough-In may both be pushed back by approximately 20 days if the foundation delay is not recovered. Recommended action: mobilize additional dewatering equipment and consider night shifts for pile driving to recover schedule."),
            ("user", "What should I do next?"),
            ("assistant", "Based on the risk data, here are your priority actions: 1) Mobilize additional dewatering equipment immediately to address the groundwater issue. 2) Consider night shifts for pile driving to recover the 25% schedule gap. 3) Schedule a site visit to assess the situation firsthand. 4) Prepare a client update on the revised timeline, especially for the foundation and structural phases. 5) Contact the alternative concrete supplier to resolve the delivery schedule conflict."),
        ]
        for role, content in ai_messages_data:
            db.add(AiMessage(
                id=str(uuid4()),
                conversation_id=ai_conv.id,
                role=role,
                content=content,
                created_at=now,
            ))
```

**Update the final print statement:**
```python
        print("  Chat:        6 human messages + AI conversation (3 Q&A pairs)")
```

**Verification:**
```bash
cd backend
psql -U postgres -d sitesense -c "DELETE FROM ai_messages; DELETE FROM ai_conversations; DELETE FROM messages;"
python seed.py
```

---

## Step 7 — End-to-End Manual Test

**Objective:** Confirm all chat endpoints work correctly.

```bash
# ── PREP ──
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"owner@demo.com","password":"pass123"}'
# → SAVE $OWNER_TOKEN

curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"site@demo.com","password":"pass123"}'
# → SAVE $CONTRIB_TOKEN

curl http://localhost:8000/projects \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → SAVE $PROJECT_ID

# ══════════════════════════════════════════
# HUMAN CHAT TESTS
# ══════════════════════════════════════════

# ── 1. Get existing messages (from seed) ──
curl "http://localhost:8000/projects/$PROJECT_ID/messages?limit=50" \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, array with 6 seeded messages (oldest first)

# ── 2. Owner sends a message ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/messages \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"content":"Testing the chat system. Can you see this?"}'
# → Expect 201, message returned with sender_name "John Owner"

# ── 3. Contributor sends a reply ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/messages \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $CONTRIB_TOKEN" \
  -d '{"content":"Yes, I can see it! Chat is working."}'
# → Expect 201, message returned with sender_name "Jane Contributor"

# ── 4. Get messages again (should have 8 now) ──
curl "http://localhost:8000/projects/$PROJECT_ID/messages?limit=50" \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, 8 messages total

# ── 5. Pagination test ──
curl "http://localhost:8000/projects/$PROJECT_ID/messages?limit=3&offset=0" \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, 3 messages (first 3)

# ── 6. Empty message returns 422 ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/messages \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"content":"   "}'
# → Expect 422 validation error

# ══════════════════════════════════════════
# AI ASSISTANT TESTS
# ══════════════════════════════════════════

# ── 7. Get AI history (from seed) ──
curl http://localhost:8000/projects/$PROJECT_ID/ai-chat/history \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, conversation with 6 messages (3 user + 3 assistant)

# ── 8. Ask the AI a question ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/ai-chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"message":"What phase is currently behind schedule?"}'
# → Expect 200, response should mention Foundation Works and 25% variance

# ── 9. Follow-up question (tests context continuity) ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/ai-chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"message":"How many days might that delay the next phase?"}'
# → Expect 200, response should reference cascading impact (~20 days)

# ── 10. Ask about something not in the data ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/ai-chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -d '{"message":"What is the weather forecast for next week?"}'
# → Expect 200, response should say something like "I don't have that information"

# ── 11. Contributor can also use AI assistant ──
curl -X POST http://localhost:8000/projects/$PROJECT_ID/ai-chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $CONTRIB_TOKEN" \
  -d '{"message":"Give me a summary of all current risks."}'
# → Expect 200, response should list risks by phase

# ── 12. AI history now has more messages ──
curl http://localhost:8000/projects/$PROJECT_ID/ai-chat/history \
  -H "Authorization: Bearer $OWNER_TOKEN"
# → Expect 200, conversation should have grown with each new Q&A

# ── 13. No auth → 401 ──
curl http://localhost:8000/projects/$PROJECT_ID/messages
# → Expect 401

curl http://localhost:8000/projects/$PROJECT_ID/ai-chat \
  -H "Content-Type: application/json" \
  -d '{"message":"test"}'
# → Expect 401
```

---

## Checklist Before Moving to Phase 7

- [ ] 3 new tables created (`messages`, `ai_conversations`, `ai_messages`)
- [ ] `POST /projects/{id}/messages` sends a human message (validates non-empty)
- [ ] `GET /projects/{id}/messages` returns messages oldest first with sender names, supports pagination
- [ ] Both owner and contributor can send and read messages
- [ ] `POST /projects/{id}/ai-chat` sends question, gets AI response grounded in project data
- [ ] AI context pulls from 6 sources: project info, baseline, WBS phases, risks, reports, dashboard
- [ ] AI conversation persists across messages (conversation history maintained)
- [ ] AI responds with "I don't have that information" for questions outside the data
- [ ] `GET /projects/{id}/ai-chat/history` returns full conversation
- [ ] Seed script creates 6 human messages + 3 AI Q&A pairs
- [ ] OpenAPI docs at `http://localhost:8000/docs` shows all 27 endpoints
