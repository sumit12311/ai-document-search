from unittest.mock import MagicMock, patch

from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.infrastructure.models import (
    ChatMessage,
    ChatSession,
    Document,
    DocumentStatus,
    User,
)


@patch("app.api.v1.chat.QdrantVectorStorage.search_similarity")
@patch("app.api.v1.chat.OpenAIService.generate_completion")
@patch("app.api.v1.chat.OpenAIService.generate_embedding")
def test_document_rag_chat_success(
    mock_generate_embedding: MagicMock,
    mock_generate_completion: MagicMock,
    mock_search_similarity: MagicMock,
    client: TestClient,
    db_session: Session,
) -> None:
    # 1. Set up users and standard Document upload
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "chat@example.com",
            "username": "chatuser",
            "password": "password123",
        },
    )
    user_token = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "chatuser", "password": "password123"},
    ).json()["access_token"]

    db_user = db_session.query(User).filter(User.username == "chatuser").first()
    assert db_user is not None

    db_doc = Document(
        filename="rag_doc.pdf",
        storage_path="/fake/uploads/rag_doc.pdf",
        status=DocumentStatus.COMPLETED,
        user_id=db_user.id,
    )
    db_session.add(db_doc)
    db_session.commit()

    # 2. Configure Mocks
    mock_generate_embedding.return_value = [0.1] * 1536
    mock_search_similarity.return_value = [
        {
            "document_id": db_doc.id,
            "content": "Qdrant is an incredibly fast, highly scalable vector database designed for production.",
            "page_number": 3,
            "chunk_index": 12,
            "search_score": 0.89,
        }
    ]
    mock_generate_completion.return_value = "According to the document, Qdrant is an incredibly fast, highly scalable vector database."

    # 3. Trigger first RAG chat turn (creates session automatically)
    response = client.post(
        f"/api/v1/documents/{db_doc.id}/chat",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"prompt": "What is Qdrant?"},
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "answer" in data
    assert "session_id" in data
    assert (
        data["answer"]
        == "According to the document, Qdrant is an incredibly fast, highly scalable vector database."
    )
    assert len(data["referenced_chunks"]) == 1
    assert data["referenced_chunks"][0]["page_number"] == 3
    assert data["referenced_chunks"][0]["search_score"] == 0.89

    session_id = data["session_id"]

    # 4. Check relational message mapping inside DB
    db_messages = (
        db_session.query(ChatMessage).filter(ChatMessage.session_id == session_id).all()
    )
    assert len(db_messages) == 2
    assert db_messages[0].role == "user"
    assert db_messages[0].content == "What is Qdrant?"
    assert db_messages[1].role == "assistant"

    # 5. Fetch Session History via endpoint
    history_resp = client.get(
        f"/api/v1/documents/sessions/{session_id}",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert history_resp.status_code == status.HTTP_200_OK
    history_data = history_resp.json()
    assert history_data["id"] == session_id
    assert len(history_data["messages"]) == 2


@patch("app.api.v1.chat.QdrantVectorStorage.search_similarity")
@patch("app.api.v1.chat.OpenAIService.generate_completion")
@patch("app.api.v1.chat.OpenAIService.generate_embedding")
def test_rag_chat_multi_turn_memory(
    mock_generate_embedding: MagicMock,
    mock_generate_completion: MagicMock,
    mock_search_similarity: MagicMock,
    client: TestClient,
    db_session: Session,
) -> None:
    # 1. Register and Login
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "memory@example.com",
            "username": "memuser",
            "password": "password123",
        },
    )
    user_token = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "memuser", "password": "password123"},
    ).json()["access_token"]

    db_user = db_session.query(User).filter(User.username == "memuser").first()
    assert db_user is not None

    db_doc = Document(
        filename="mem_doc.pdf",
        storage_path="/fake/uploads/mem_doc.pdf",
        status=DocumentStatus.COMPLETED,
        user_id=db_user.id,
    )
    db_session.add(db_doc)
    db_session.commit()

    # 2. Setup standard mocks
    mock_generate_embedding.return_value = [0.1] * 1536
    mock_search_similarity.return_value = []
    mock_generate_completion.return_value = "Turn response"

    # Create pre-existing session and chat messages
    session = ChatSession(user_id=db_user.id, document_id=db_doc.id)
    db_session.add(session)
    db_session.commit()

    user_msg = ChatMessage(
        session_id=session.id, role="user", content="Hi, my name is Sumit."
    )
    asst_msg = ChatMessage(
        session_id=session.id, role="assistant", content="Hello Sumit!"
    )
    db_session.add(user_msg)
    db_session.add(asst_msg)
    db_session.commit()

    # 3. Trigger second turn referencing session_id
    response = client.post(
        f"/api/v1/documents/{db_doc.id}/chat",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"prompt": "What is my name?", "session_id": session.id},
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["session_id"] == session.id

    # Verify memory injection compiles
    mock_generate_completion.assert_called_once()
    called_args = mock_generate_completion.call_args[1]
    assert "Sumit" in called_args["user_prompt"]
