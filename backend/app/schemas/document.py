from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.infrastructure.models import DocumentStatus


class DocumentChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    content: str
    page_number: int
    chunk_index: int
    vector_id: str


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    status: DocumentStatus
    user_id: int
    created_at: datetime
    updated_at: datetime


class DocumentDetailResponse(DocumentResponse):
    chunks: list[DocumentChunkResponse]
