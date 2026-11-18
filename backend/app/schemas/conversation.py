from datetime import datetime
from typing import Literal, Any

from pydantic import BaseModel, Field


class ConversationMessage(BaseModel):

    role: Literal["user", "assistant"]

    content: str

    timestamp: datetime


class ConversationCreateRequest(BaseModel):

    dataset_id: str

    question: str = Field(
        min_length=3,
        max_length=1000
    )


class ConversationResponse(BaseModel):

    conversation_id: str

    dataset_id: str

    dataset_name: str

    messages: list[ConversationMessage] = Field(
        default_factory=list
    )


class ConversationListResponse(BaseModel):

    total: int

    conversations: list[dict[str, Any]]

class ConversationMessageCreate(BaseModel):
    role: Literal["user","assistant"]

    content: str = Field(
        min_length=1,
        max_length=10000
    )

class ConversationMessageRequest(BaseModel):

    question: str = Field(
        min_length=3,
        max_length=1000
    )


class ConversationChatResponse(BaseModel):

    conversation_id: str
    dataset_id: str
    dataset_name: str

    status: Literal["ready", "clarification"]

    operation: str | None = None
    result: Any = None
    explanation: str | None = None
    clarification_question: str | None = None

    messages: list[ConversationMessage] = Field(
        default_factory=list
    )