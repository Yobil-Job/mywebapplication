from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.schemas.chat import MessageSend, MessageResponse, AiChatRequest, AiChatResponse, AiConversationHistory
from app.services.chat import send_message, list_messages, ai_chat, get_ai_history

router = APIRouter(tags=["chat"])


@router.post(
    "/projects/{project_id}/messages",
    response_model=MessageResponse,
    status_code=201,
    summary="Send a chat message",
    description="Send a text message to the project team chat. Messages persist and are visible to all project members.",
    responses={
        201: {"description": "Message sent"},
        403: {"description": "Not a project member"},
    },
)
async def send_chat_message(
    project_id: str,
    msg_in: MessageSend,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await send_message(db, project_id=project_id, user_id=current_user.id, content=msg_in.content)


@router.get(
    "/projects/{project_id}/messages",
    response_model=list[MessageResponse],
    summary="Get chat message history",
    description="Returns project chat messages ordered oldest-first. Use `limit` and `offset` for pagination.",
)
async def get_chat_messages(
    project_id: str,
    limit: int = Query(default=50, le=200, description="Max messages to return (default 50, max 200)"),
    offset: int = Query(default=0, ge=0, description="Number of messages to skip"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await list_messages(db, project_id=project_id, limit=limit, offset=offset)


@router.post(
    "/projects/{project_id}/ai-chat",
    response_model=AiChatResponse,
    status_code=200,
    summary="Chat with AI assistant",
    description=(
        "Ask the AI assistant a question about the project. The AI is grounded in real project data "
        "(WBS phases, risk assessments, progress reports) and will give specific, actionable answers. "
        "Conversations persist across requests."
    ),
    responses={
        200: {"description": "AI response returned"},
        403: {"description": "Not a project member"},
    },
)
async def chat_with_ai(
    project_id: str,
    chat_in: AiChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await ai_chat(db, project_id=project_id, user_id=current_user.id, message=chat_in.message)


@router.get(
    "/projects/{project_id}/ai-chat/history",
    response_model=AiConversationHistory,
    summary="Get AI conversation history",
    description="Returns the full AI conversation for this project, including both user questions and assistant responses.",
)
async def get_ai_chat_history(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await get_ai_history(db, project_id=project_id)
    if result is None:
        return AiConversationHistory(conversation_id="", messages=[])
    return result
