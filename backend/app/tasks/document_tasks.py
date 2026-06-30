import logging
import uuid

from app.core.celery_app import celery_app
from app.domain.parser import PDFParserService
from app.infrastructure.database import SessionLocal
from app.infrastructure.local_storage import LocalStorageService
from app.infrastructure.models import Document, DocumentChunk, DocumentStatus
from app.infrastructure.openai_service import OpenAIService
from app.infrastructure.qdrant_storage import QdrantVectorStorage

logger = logging.getLogger("celery_tasks")


@celery_app.task(name="app.tasks.document_tasks.process_document")  # type: ignore[misc]
def process_document_ingestion(document_id: int) -> str:
    """Asynchronous background worker executing text parsing, OpenAI batch embeddings, and Qdrant upserts."""
    db = SessionLocal()
    storage = LocalStorageService()
    qdrant = QdrantVectorStorage()
    openai = OpenAIService()

    collection_name = "documents"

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
        if not chunks:
            logger.warning(
                f"No text extracted or chunks created for Document {document_id}."
            )
            document.status = DocumentStatus.COMPLETED
            db.commit()
            return "Success: Parsed 0 chunks."

        # 4. Generate high-dimensional embedding vectors in a high-efficiency batch API call
        chunk_texts = [c.content for c in chunks]
        embeddings = openai.generate_embeddings_batch(chunk_texts)

        # 5. Initialize vector collection inside Qdrant
        qdrant.create_collection(
            collection_name=collection_name,
            vector_size=openai.embedding_dimension,
        )

        # 6. Prepare vector upload arrays
        vector_ids = [str(uuid.uuid4()) for _ in chunks]
        payloads = [
            {
                "document_id": document.id,
                "content": chunk.content,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ]

        # 7. Upsert vectors in Qdrant
        qdrant.upsert_chunks(
            collection_name=collection_name,
            ids=vector_ids,
            vectors=embeddings,
            payloads=payloads,
        )

        # 8. Save metadata chunks relationally in PostgreSQL linked via Qdrant's vector_id UUID
        for idx, chunk in enumerate(chunks):
            db_chunk = DocumentChunk(
                document_id=document.id,
                content=chunk.content,
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                vector_id=vector_ids[idx],
            )
            db.add(db_chunk)

        # 9. Finalize processing state
        document.status = DocumentStatus.COMPLETED
        db.commit()
        logger.info(
            f"Ingestion successful for Document {document_id}: parsed and indexed {len(chunks)} chunks in Qdrant."
        )
        return f"Success: Parsed and indexed {len(chunks)} chunks."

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
