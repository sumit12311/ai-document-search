from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    role: str
    content: str
    created_at: datetime


class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    document_id: int
    created_at: datetime
    updated_at: datetime
    messages: list[ChatMessageResponse] = []


class RAGChatRequest(BaseModel):
    prompt: str
    session_id: int | None = None  # Optional. Creates a new session if omitted


class ReferencedChunk(BaseModel):
    page_number: int
    chunk_index: int
    content: str
    search_score: float


class RAGChatResponse(BaseModel):
    answer: str
    session_id: int
    referenced_chunks: list[ReferencedChunk]
