"""PDF text extraction and page-aware chunking."""
from dataclasses import dataclass

import pymupdf


@dataclass
class Chunk:
    id: int
    page: int
    text: str


def extract_pages(data: bytes) -> list[str]:
    """Return the text of each page of a PDF given as raw bytes."""
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return [page.get_text("text") for page in doc]


def chunk_pages(pages: list[str], chunk_size: int = 1000, overlap: int = 200) -> list[Chunk]:
    """Split each page into overlapping chunks, remembering the page number."""
    chunks: list[Chunk] = []
    for page_no, raw in enumerate(pages, start=1):
        text = " ".join(raw.split())
        if not text:
            continue
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):  # prefer to cut at a sentence boundary
                cut = text.rfind(". ", start + chunk_size // 2, end)
                if cut != -1:
                    end = cut + 1
            piece = text[start:end].strip()
            if piece:
                chunks.append(Chunk(id=len(chunks), page=page_no, text=piece))
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks