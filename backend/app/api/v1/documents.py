from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.deps import RoleChecker, get_current_user
from app.infrastructure.database import get_db
from app.infrastructure.local_storage import LocalStorageService
from app.infrastructure.models import Document, DocumentStatus, User, UserRole
from app.schemas.document import DocumentDetailResponse, DocumentResponse
from app.tasks.document_tasks import process_document_ingestion

router = APIRouter()


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(RoleChecker(allowed_roles=[UserRole.ADMIN, UserRole.EDITOR]))
    ],
)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Upload a PDF document. Triggers background text chunk parsing and ingestion (ADMIN/EDITOR only)."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF files are supported.",
        )

    # 1. Read file bytes and save to unique storage path
    try:
        file_content = await file.read()
        storage = LocalStorageService()
        storage_path = storage.save_file(file_content, file.filename)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist file in storage: {e}",
        ) from e

    # 2. Persist Document record with PENDING state
    db_doc = Document(
        filename=file.filename,
        storage_path=storage_path,
        status=DocumentStatus.PENDING,
        user_id=current_user.id,
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)

    # 3. Queue the background parsing ingestion pipeline task
    try:
        process_document_ingestion.delay(document_id=db_doc.id)
    except Exception as e:
        # Gracefully log Celery queue failure but do not crash the user request
        print(f"Warning: Celery background queuing failed: {e}")

    return db_doc


@router.get("/", response_model=list[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieve all uploaded documents. Admins see all, standard users see their own uploads."""
    if current_user.role == UserRole.ADMIN:
        return db.query(Document).all()
    return db.query(Document).filter(Document.user_id == current_user.id).all()


@router.get("/{doc_id}", response_model=DocumentDetailResponse)
def get_document_details(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieve detail of a specific document with its overlapping text chunks."""
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found."
        )

    # Rigorous resource ownership checks
    if current_user.role != UserRole.ADMIN and document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this document.",
        )

    return document


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a document, its relational chunk fragments, and its local storage file."""
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found."
        )

    # Rigorous resource ownership checks
    if current_user.role != UserRole.ADMIN and document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this document.",
        )

    # 1. Delete physical storage file
    try:
        storage = LocalStorageService()
        storage.delete_file(document.storage_path)
    except Exception as e:
        print(f"Warning: Failed to delete physical file from storage: {e}")

    # 2. Database delete (cascade drops document chunks as well)
    db.delete(document)
    db.commit()
