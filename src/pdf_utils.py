"""PDF text extraction and page-aware chunking."""
import re
import unicodedata
from dataclasses import dataclass

import pymupdf


@dataclass
class Chunk:
    id: int
    page: int
    text: str


def clean_text(text: str) -> str:
    """Fix common PDF extraction artifacts that hurt retrieval.

    - NFKC turns ligatures into plain letters ("\ufb01ve" -> "five", "signi\ufb01cant" -> "significant")
    - words hyphenated across a line break are re-joined ("esti-\nmated" -> "estimated")
    Only joins when the next line starts lowercase, so "non-\nHodgkin" keeps its hyphen.
    """
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"(?<=[a-z])-[ \t]*\n[ \t]*(?=[a-z])", "", text)


def extract_pages(data: bytes, clean: bool = True) -> list[str]:
    """Return the text of each page of a PDF given as raw bytes."""
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        pages = [page.get_text("text") for page in doc]
    return [clean_text(p) for p in pages] if clean else pages

DEFAULT_CHUNK_SIZE = 1500
DEFAULT_OVERLAP = 300


def chunk_pages(pages: list[str], chunk_size: int = DEFAULT_CHUNK_SIZE,
                overlap: int = DEFAULT_OVERLAP) -> list[Chunk]:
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