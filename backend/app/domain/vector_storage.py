from abc import ABC, abstractmethod
from typing import Any


class VectorStorageService(ABC):
    """Abstract interface defining the contract for vector database operations."""

    @abstractmethod
    def create_collection(self, collection_name: str, vector_size: int) -> None:
        """Create a new vector collection if it does not already exist."""
        pass

    @abstractmethod
    def upsert_chunks(
        self,
        collection_name: str,
        ids: list[str],
        vectors: list[list[float]],
        payloads: list[dict[str, Any]],
    ) -> None:
        """Upsert a batch of vectors and their corresponding metadata payloads."""
        pass

    @abstractmethod
    def search_similarity(
        self,
        collection_name: str,
        query_vector: list[float],
        limit: int = 5,
        score_threshold: float = 0.5,
    ) -> list[dict[str, Any]]:
        """Perform a cosine similarity vector search and return matching payloads with scores."""
        pass

    @abstractmethod
    def delete_collection(self, collection_name: str) -> None:
        """Delete an entire vector collection."""
        pass
