"""Embeddings + FAISS vector search."""
from functools import lru_cache

import faiss
import numpy as np
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from pdf_utils import Chunk

load_dotenv()  # so HF_TOKEN from .env is picked up before the model downloads

MODEL_NAME = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def _model() -> SentenceTransformer:
    return SentenceTransformer(MODEL_NAME)


class VectorIndex:
    def __init__(self, chunks: list[Chunk]):
        if not chunks:
            raise ValueError("No text found in this PDF (it may be scanned images).")
        self.chunks = chunks
        emb = _model().encode(
            [c.text for c in chunks], normalize_embeddings=True, convert_to_numpy=True
        ).astype("float32")
        self.index = faiss.IndexFlatIP(emb.shape[1])  # cosine sim (vectors normalized)
        self.index.add(emb)

    def search(self, query: str, k: int = 4) -> list[tuple[Chunk, float]]:
        q = _model().encode([query], normalize_embeddings=True, convert_to_numpy=True).astype("float32")
        scores, ids = self.index.search(q, min(k, len(self.chunks)))
        return [(self.chunks[i], float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]