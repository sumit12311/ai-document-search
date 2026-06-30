import os
import uuid
from app.domain.storage_service import StorageService


class LocalStorageService(StorageService):
    """Concrete implementation of StorageService storing files on local disk."""

    def __init__(self, upload_dir: str = "uploads") -> None:
        self.upload_dir = upload_dir
        os.makedirs(self.upload_dir, exist_ok=True)

    def save_file(self, file_content: bytes, filename: str) -> str:
        # Generate clean unique identifier to prevent filename collisions
        unique_filename = f"{uuid.uuid4()}_{filename}"
        full_path = os.path.abspath(os.path.join(self.upload_dir, unique_filename))
        
        with open(full_path, "wb") as f:
            f.write(file_content)
            
        return full_path

    def get_file(self, storage_path: str) -> bytes:
        if not os.path.exists(storage_path):
            raise FileNotFoundError(f"Storage file not found at: {storage_path}")
            
        with open(storage_path, "rb") as f:
            return f.read()

    def delete_file(self, storage_path: str) -> None:
        if os.path.exists(storage_path):
            os.remove(storage_path)
