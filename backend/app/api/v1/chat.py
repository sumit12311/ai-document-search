from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.infrastructure.database import get_db
from app.infrastructure.models import ChatMessage, ChatSession, Document, User, UserRole
from app.infrastructure.openai_service import OpenAIService
from app.infrastructure.qdrant_storage import QdrantVectorStorage
from app.schemas.chat import (
    ChatSessionResponse,
    RAGChatRequest,
    RAGChatResponse,
    ReferencedChunk,
)

router = APIRouter()


@router.post("/{doc_id}/chat", response_model=RAGChatResponse)
def document_rag_chat(
    doc_id: int,
    payload: RAGChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Conversational RAG Chat. Searches Qdrant, compiles context, and queries GPT-4 with conversation memory."""
    # 1. Fetch document and validate resource ownership
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found."
        )

    if current_user.role != UserRole.ADMIN and document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to chat with this document.",
        )

    # 2. Get or create Chat Session
    session_id = payload.session_id
    if session_id:
        session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found."
            )
        if current_user.role != UserRole.ADMIN and session.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to session.",
            )
    else:
        session = ChatSession(user_id=current_user.id, document_id=doc_id)
        db.add(session)
        db.commit()
        db.refresh(session)
        session_id = session.id

    # 3. Instantiate AI Services
    openai = OpenAIService()
    qdrant = QdrantVectorStorage()

    # 4. Generate user prompt embedding vector
    query_vector = openai.generate_embedding(payload.prompt)

    # 5. Search similar overlapping text chunks inside Qdrant Vector DB
    search_hits = qdrant.search_similarity(
        collection_name="documents",
        query_vector=query_vector,
        limit=4,
        score_threshold=0.3,
    )

    # 6. Format context excerpts and build referenced chunk schemas
    context_blocks = []
    referenced_chunks = []

    for hit in search_hits:
        # Match only hits belonging to this specific document
        if hit.get("document_id") == doc_id:
            page_num = hit.get("page_number", 0)
            chunk_idx = hit.get("chunk_index", 0)
            content = hit.get("content", "")
            score = hit.get("search_score", 0.0)

            context_blocks.append(f"Excerpts [Page {page_num}]:\n{content}\n")
            referenced_chunks.append(
                ReferencedChunk(
                    page_number=page_num,
                    chunk_index=chunk_idx,
                    content=content,
                    search_score=score,
                )
            )

    # 7. Construct conversational history memory context
    # Load past 6 turns of this session
    history_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(6)
        .all()
    )
    # Reverse to keep chronological order
    history_messages.reverse()

    history_text_blocks = []
    for msg in history_messages:
        role_label = "User" if msg.role == "user" else "Assistant"
        history_text_blocks.append(f"{role_label}: {msg.content}")

    history_context = "\n".join(history_text_blocks)

    # 8. Build rich system prompt with context injection
    system_prompt = (
        "You are an expert technical AI assistant designed to answer questions about a PDF document.\n"
        "Analyze the provided context excerpts and answer the user query accurately.\n"
        "Strictly adhere to the following rules:\n"
        "1. Base your answer ONLY on the provided context excerpts.\n"
        "2. If the answer cannot be found in the context, politely state that the document does not contain that information.\n"
        "3. Do not invent, hallucinate, or extrapolate facts beyond the context.\n\n"
        f"--- CONTEXT EXCERPTS FROM DOCUMENT (Filename: {document.filename}) ---\n"
        f"{chr(10).join(context_blocks)}\n"
    )

    user_prompt = ""
    if history_context:
        user_prompt += f"--- RECENT CONVERSATION HISTORY ---\n" f"{history_context}\n\n"
    user_prompt += f"User Query: {payload.prompt}"

    # 9. Execute OpenAI chat completion
    answer = openai.generate_completion(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.3,
    )

    # 10. Persist historical conversation messages relationally
    user_msg = ChatMessage(session_id=session_id, role="user", content=payload.prompt)
    assistant_msg = ChatMessage(session_id=session_id, role="assistant", content=answer)
    db.add(user_msg)
    db.add(assistant_msg)

    session.updated_at = datetime.utcnow()
    db.commit()

    return RAGChatResponse(
        answer=answer,
        session_id=session_id,
        referenced_chunks=referenced_chunks,
    )


@router.get("/{doc_id}/sessions", response_model=list[ChatSessionResponse])
def list_document_sessions(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """List all conversational sessions for a specific document."""
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found."
        )

    if current_user.role != UserRole.ADMIN and document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Access denied."
        )

    return db.query(ChatSession).filter(ChatSession.document_id == doc_id).all()


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
def get_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieve details of a specific chat session with its full conversation history."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Session not found."
        )

    if current_user.role != UserRole.ADMIN and session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Access denied."
        )

    return session
