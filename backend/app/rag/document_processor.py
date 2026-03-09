import os
import uuid
from typing import List, Tuple
from dataclasses import dataclass

from pypdf import PdfReader
import pdfplumber

from app.config import get_settings

settings = get_settings()


@dataclass
class DocumentChunk:
    """A chunk of text from a document."""
    id: str
    content: str
    metadata: dict
    page_number: int
    chunk_index: int


class DocumentProcessor:
    """
    Processes PDF documents for RAG.
    Extracts text, chunks it, and prepares for embedding.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def extract_text_from_pdf(self, file_path: str) -> List[Tuple[int, str]]:
        """
        Extract text from a PDF file.
        Returns list of (page_number, text) tuples.
        """
        pages = []

        try:
            # Try pdfplumber first (better for complex layouts)
            with pdfplumber.open(file_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        pages.append((i + 1, text))
        except Exception as e:
            print(f"pdfplumber failed, trying PyPDF2: {e}")

            # Fallback to PyPDF2
            try:
                reader = PdfReader(file_path)
                for i, page in enumerate(reader.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        pages.append((i + 1, text))
            except Exception as e:
                raise ValueError(f"Failed to extract text from PDF: {e}")

        return pages

    def chunk_text(
        self,
        text: str,
        page_number: int,
        doc_id: str,
        filename: str,
    ) -> List[DocumentChunk]:
        """
        Split text into overlapping chunks.
        """
        chunks = []

        # Simple chunking by character count with overlap
        start = 0
        chunk_index = 0

        while start < len(text):
            end = start + self.chunk_size

            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence end (.!?) near the chunk boundary
                for i in range(min(100, len(text) - end)):
                    if text[end + i] in ".!?\n":
                        end = end + i + 1
                        break

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunk = DocumentChunk(
                    id=f"{doc_id}_{page_number}_{chunk_index}",
                    content=chunk_text,
                    metadata={
                        "doc_id": doc_id,
                        "filename": filename,
                        "page_number": page_number,
                        "chunk_index": chunk_index,
                    },
                    page_number=page_number,
                    chunk_index=chunk_index,
                )
                chunks.append(chunk)
                chunk_index += 1

            start = end - self.chunk_overlap

        return chunks

    def process_pdf(
        self,
        file_path: str,
        filename: str,
        doc_id: str = None,
    ) -> List[DocumentChunk]:
        """
        Process a PDF file and return chunks ready for embedding.
        """
        if doc_id is None:
            doc_id = str(uuid.uuid4())

        # Extract text from all pages
        pages = self.extract_text_from_pdf(file_path)

        if not pages:
            raise ValueError("No text content found in PDF")

        # Chunk each page
        all_chunks = []
        for page_number, text in pages:
            page_chunks = self.chunk_text(
                text=text,
                page_number=page_number,
                doc_id=doc_id,
                filename=filename,
            )
            all_chunks.extend(page_chunks)

        return all_chunks

    def process_text(
        self,
        text: str,
        filename: str = "text_input",
        doc_id: str = None,
    ) -> List[DocumentChunk]:
        """
        Process raw text and return chunks.
        """
        if doc_id is None:
            doc_id = str(uuid.uuid4())

        return self.chunk_text(
            text=text,
            page_number=1,
            doc_id=doc_id,
            filename=filename,
        )


# Singleton instance
document_processor = DocumentProcessor()


def get_document_processor() -> DocumentProcessor:
    return document_processor
