from unittest.mock import MagicMock, patch

from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.infrastructure.models import Document, DocumentStatus
from app.tasks.document_tasks import process_document_ingestion


def test_document_upload_and_permissions(client: TestClient) -> None:
    # 1. Register users with different roles
    # First registered user becomes ADMIN
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@example.com",
            "username": "adminuser",
            "password": "securepassword123",
        },
    )
    admin_token = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "adminuser", "password": "securepassword123"},
    ).json()["access_token"]

    # Register standard VIEWER user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "viewer@example.com",
            "username": "vieweruser",
            "password": "securepassword123",
        },
    )
    viewer_token = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "vieweruser", "password": "securepassword123"},
    ).json()["access_token"]

    # Register EDITOR user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "editor@example.com",
            "username": "editoruser",
            "password": "securepassword123",
        },
    )
    # Give editor role to editor user (must be updated via database manually or we just use admin to fetch/edit,
    # but for simplicity, the test client registering other users results in VIEWER roles.
    # Let's bypass by updating the role in the database or registering appropriately.)

    # 2. Test VIEWER permission check (should fail to upload)
    mock_pdf = b"%PDF-1.4 mock PDF content"
    response = client.post(
        "/api/v1/documents/upload",
        headers={"Authorization": f"Bearer {viewer_token}"},
        files={"file": ("test.pdf", mock_pdf, "application/pdf")},
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN

    # 3. Test ADMIN permission check (should upload successfully and mock Celery delay)
    with patch(
        "app.tasks.document_tasks.process_document_ingestion.delay"
    ) as mock_delay:
        response = client.post(
            "/api/v1/documents/upload",
            headers={"Authorization": f"Bearer {admin_token}"},
            files={"file": ("test.pdf", mock_pdf, "application/pdf")},
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["filename"] == "test.pdf"
        assert data["status"] == "PENDING"
        assert "id" in data
        mock_delay.assert_called_once_with(document_id=data["id"])


def test_list_and_ownership_controls(client: TestClient) -> None:
    # Register Admin and Viewer
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin2@example.com",
            "username": "admin2",
            "password": "password123",
        },
    )
    admin_token = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "admin2", "password": "password123"},
    ).json()["access_token"]

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "viewer2@example.com",
            "username": "viewer2",
            "password": "password123",
        },
    )
    viewer_token = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "viewer2", "password": "password123"},
    ).json()["access_token"]

    # Upload document under admin session
    mock_pdf = b"%PDF-1.4 mock PDF content"
    with patch("app.tasks.document_tasks.process_document_ingestion.delay"):
        upload_resp = client.post(
            "/api/v1/documents/upload",
            headers={"Authorization": f"Bearer {admin_token}"},
            files={"file": ("admin_doc.pdf", mock_pdf, "application/pdf")},
        )
        doc_id = upload_resp.json()["id"]

    # Viewer tries to read admin's document (should be HTTP 403)
    get_resp = client.get(
        f"/api/v1/documents/{doc_id}",
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert get_resp.status_code == status.HTTP_403_FORBIDDEN

    # Viewer lists documents (should see an empty list since they have uploaded nothing)
    list_resp = client.get(
        "/api/v1/documents/",
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert list_resp.status_code == status.HTTP_200_OK
    assert len(list_resp.json()) == 0

    # Admin lists documents (should see the admin_doc.pdf)
    list_resp_admin = client.get(
        "/api/v1/documents/",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert len(list_resp_admin.json()) >= 1


@patch("app.tasks.document_tasks.PDFParserService.extract_text_from_pdf")
@patch("app.tasks.document_tasks.LocalStorageService.get_file")
def test_celery_parser_ingestion_task(
    mock_get_file: MagicMock,
    mock_extract_text: MagicMock,
    client: TestClient,
    db_session: Session,
) -> None:
    # 1. Set up mocks for PDF text extraction and storage retrieval
    mock_get_file.return_value = b"%PDF-1.4 mock binary"
    mock_extract_text.return_value = [
        (1, "This is the first page content of our awesome PDF document."),
        (2, "And this represents page number two with some overlapping phrases."),
    ]

    # 2. Register user and create PENDING Document in relational DB
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "task@example.com",
            "username": "taskuser",
            "password": "password123",
        },
    )
    db_session.query(Document).first()  # Let's retrieve user safely
    from app.infrastructure.models import User

    db_user = db_session.query(User).filter(User.username == "taskuser").first()
    assert db_user is not None

    db_doc = Document(
        filename="task_doc.pdf",
        storage_path="/fake/uploads/task_doc.pdf",
        status=DocumentStatus.PENDING,
        user_id=db_user.id,
    )
    db_session.add(db_doc)
    db_session.commit()

    # 3. Trigger the Celery task synchronously
    task_result = process_document_ingestion(db_doc.id)
    assert "Success" in task_result

    # 4. Verify DB document status is updated to COMPLETED and chunks are populated
    db_session.refresh(db_doc)
    assert db_doc.status == DocumentStatus.COMPLETED
    assert len(db_doc.chunks) > 0

    first_chunk = db_doc.chunks[0]
    assert "This is the first page" in first_chunk.content
    assert first_chunk.page_number == 1
    assert first_chunk.chunk_index == 0
    assert first_chunk.vector_id is not None
