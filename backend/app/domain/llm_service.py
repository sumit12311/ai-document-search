from abc import ABC, abstractmethod


class LLMService(ABC):
    """Abstract interface defining the contract for Large Language Model and embedding services."""

    @abstractmethod
    def generate_embedding(self, text: str) -> list[float]:
        """Convert a single text segment into a high-dimensional dense float vector."""
        pass

    @abstractmethod
    def generate_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        """Convert a batch of text segments into high-dimensional dense float vectors."""
        pass

    @abstractmethod
    def generate_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        """Execute a text generation prompt against the language model."""
        pass
