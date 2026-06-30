import logging
from typing import Any, cast

from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.exceptions import UnexpectedResponse

from app.core.config import settings
from app.domain.vector_storage import VectorStorageService

logger = logging.getLogger("qdrant_storage")


class QdrantVectorStorage(VectorStorageService):
    """Concrete implementation of VectorStorageService using Qdrant client."""

    def __init__(self) -> None:
        self.client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
            timeout=5,
        )

    def create_collection(self, collection_name: str, vector_size: int) -> None:
        try:
            # Check if collection already exists to prevent re-creation exceptions
            if not self.client.collection_exists(collection_name):
                self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=models.VectorParams(
                        size=vector_size,
                        distance=models.Distance.COSINE,
                    ),
                )
                logger.info(
                    f"Qdrant: Created collection '{collection_name}' with size {vector_size}."
                )
        except Exception as e:
            logger.error(
                f"Failed to check or create Qdrant collection '{collection_name}': {e}"
            )
            raise RuntimeError(f"Qdrant collection creation error: {e}") from e

    def upsert_chunks(
        self,
        collection_name: str,
        ids: list[str],
        vectors: list[list[float]],
        payloads: list[dict[str, Any]],
    ) -> None:
        try:
            self.client.upsert(
                collection_name=collection_name,
                points=models.Batch(
                    ids=cast(list[int | str], ids),
                    vectors=vectors,
                    payloads=payloads,
                ),
            )
            logger.info(
                f"Qdrant: Successfully upserted {len(ids)} chunks to '{collection_name}'."
            )
        except Exception as e:
            logger.error(
                f"Failed to upsert points to Qdrant collection '{collection_name}': {e}"
            )
            raise RuntimeError(f"Qdrant upsert error: {e}") from e

    def search_similarity(
        self,
        collection_name: str,
        query_vector: list[float],
        limit: int = 5,
        score_threshold: float = 0.5,
    ) -> list[dict[str, Any]]:
        try:
            results = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold,
            )

            payloads = []
            for hit in results:
                payload = hit.payload or {}
                # Inject hit score and unique vector ID into payload for ease of parsing upstream
                payload["search_score"] = hit.score
                payload["vector_id"] = str(hit.id)
                payloads.append(payload)

            return payloads
        except UnexpectedResponse as e:
            logger.warning(f"Qdrant collection '{collection_name}' search failed: {e}")
            return []
        except Exception as e:
            logger.error(f"Qdrant search error: {e}")
            raise RuntimeError(f"Qdrant query search failure: {e}") from e

    def delete_collection(self, collection_name: str) -> None:
        try:
            if self.client.collection_exists(collection_name):
                self.client.delete_collection(collection_name=collection_name)
                logger.info(
                    f"Qdrant: Successfully deleted collection '{collection_name}'."
                )
        except Exception as e:
            logger.error(f"Failed to delete Qdrant collection '{collection_name}': {e}")
            raise RuntimeError(f"Qdrant deletion error: {e}") from e
