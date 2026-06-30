import logging
import uuid

from app.core.celery_app import celery_app
from app.domain.parser import PDFParserService
from app.infrastructure.database import SessionLocal
from app.infrastructure.local_storage import LocalStorageService
from app.infrastructure.models import Document, DocumentChunk, DocumentStatus

logger = logging.getLogger("celery_tasks")


@celery_app.task(name="app.tasks.document_tasks.process_document")  # type: ignore[misc]
def process_document_ingestion(document_id: int) -> str:
    """Asynchronous background worker executing full text parsing, chunking, and metadata mapping."""
    db = SessionLocal()
    storage = LocalStorageService()

    try:
        # 1. Fetch document and transition state to PROCESSING
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            logger.error(
                f"Ingestion failed: Document {document_id} not found in database."
            )
            return f"Error: Document {document_id} not found."

        document.status = DocumentStatus.PROCESSING
        db.commit()
        logger.info(
            f"Ingestion starting for Document {document_id}: '{document.filename}'"
        )

        # 2. Extract and Parse PDF content
        file_bytes = storage.get_file(document.storage_path)
        pages_content = PDFParserService.extract_text_from_pdf(file_bytes)

        # 3. Create overlapping chunks
        chunks = PDFParserService.chunk_text(
            pages_content, chunk_size=1000, chunk_overlap=200
        )

        # 4. Save metadata chunks relationally
        for _idx, chunk in enumerate(chunks):
            # Generate temporary UUID for vector_id (to be mapped to Qdrant Vector DB in Milestone 4)
            vector_uuid = str(uuid.uuid4())

            db_chunk = DocumentChunk(
                document_id=document.id,
                content=chunk.content,
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                vector_id=vector_uuid,
            )
            db.add(db_chunk)

        # 5. Finalize processing state
        document.status = DocumentStatus.COMPLETED
        db.commit()
        logger.info(
            f"Ingestion successful for Document {document_id}: parsed {len(chunks)} text chunks."
        )
        return f"Success: Parsed {len(chunks)} chunks."

    except Exception as e:
        logger.error(
            f"Critical exception in Document {document_id} ingestion pipeline: {e}"
        )
        db.rollback()

        # Mark document as failed in case of unhandled errors
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if document:
                document.status = DocumentStatus.FAILED
                db.commit()
        except Exception as db_err:
            logger.error(
                f"Failed to set FAILED state on Document {document_id}: {db_err}"
            )

        raise e

    finally:
        db.close()
