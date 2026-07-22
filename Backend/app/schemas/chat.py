from pydantic import BaseModel, Field
from datetime import datetime


class MessageSend(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000, description="Message text (1-5000 characters)")

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: str = Field(..., description="Message ID")
    project_id: str = Field(..., description="Project ID")
    sender_id: str = Field(..., description="Sender user ID")
    sender_name: str = Field(..., description="Sender display name")
    sender_type: str = Field(..., description="Sender type: 'human' or 'ai'")
    content: str = Field(..., description="Message text")
    created_at: datetime = Field(..., description="Send timestamp (UTC)")

    model_config = {"from_attributes": True}


class AiChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000, description="Question or prompt for the AI assistant")

    model_config = {"from_attributes": True}


class AiChatMessage(BaseModel):
    id: str = Field(..., description="Message ID")
    role: str = Field(..., description="Message role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    created_at: datetime = Field(..., description="Message timestamp (UTC)")

    model_config = {"from_attributes": True}


class AiChatResponse(BaseModel):
    conversation_id: str = Field(..., description="Conversation ID (persists across requests)")
    user_message: AiChatMessage = Field(..., description="The user message that was sent")
    assistant_message: AiChatMessage = Field(..., description="The AI assistant's response")

    model_config = {"from_attributes": True}


class AiConversationHistory(BaseModel):
    conversation_id: str = Field(..., description="Conversation ID")
    messages: list[AiChatMessage] = Field(..., description="Full conversation history (user + assistant messages)")

    model_config = {"from_attributes": True}
