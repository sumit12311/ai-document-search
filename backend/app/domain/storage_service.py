from abc import ABC, abstractmethod


class StorageService(ABC):
    """Abstract interface defining the contract for storage engines."""

    @abstractmethod
    def save_file(self, file_content: bytes, filename: str) -> str:
        """Save raw bytes to storage and return its unique identifier/path."""
        pass

    @abstractmethod
    def get_file(self, storage_path: str) -> bytes:
        """Retrieve raw bytes from storage given its unique identifier/path."""
        pass

    @abstractmethod
    def delete_file(self, storage_path: str) -> None:
        """Remove file from storage given its unique identifier/path."""
        pass
