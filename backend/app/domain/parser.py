import io
from pypdf import PdfReader


class Chunk:
    def __init__(self, content: str, page_number: int, chunk_index: int) -> None:
        self.content = content
        self.page_number = page_number
        self.chunk_index = chunk_index


class PDFParserService:
    """Enterprise domain service for extracting, cleaning, and sliding-window chunking PDF document text."""

    @staticmethod
    def extract_text_from_pdf(pdf_bytes: bytes) -> list[tuple[int, str]]:
        """Extract text page-by-page from raw PDF bytes. Returns list of (page_num, text)."""
        pages_content = []
        
        pdf_file = io.BytesIO(pdf_bytes)
        reader = PdfReader(pdf_file)
        
        for idx, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            # Basic cleaning: strip double spaces, normalize line endings
            cleaned_text = " ".join(text.split())
            pages_content.append((idx + 1, cleaned_text))  # 1-based page index
            
        return pages_content

    @staticmethod
    def chunk_text(
        pages_content: list[tuple[int, str]],
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> list[Chunk]:
        """Perform a sliding window character-based chunking with designated overlaps."""
        chunks = []
        chunk_counter = 0

        for page_num, text in pages_content:
            if not text.strip():
                continue

            start = 0
            while start < len(text):
                end = start + chunk_size
                chunk_text = text[start:end]
                
                # Strip leading/trailing whitespaces from the chunk
                chunk_text = chunk_text.strip()
                if chunk_text:
                    chunks.append(
                        Chunk(
                            content=chunk_text,
                            page_number=page_num,
                            chunk_index=chunk_counter,
                        )
                    )
                    chunk_counter += 1

                # Slide window forward by chunk_size - chunk_overlap
                start += chunk_size - chunk_overlap

        return chunks
