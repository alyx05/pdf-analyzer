"""LLM prompts: summarization, grounded Q&A, structured extraction (Gemini)."""
import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from retrieval import VectorIndex

load_dotenv()  # finds .env in the project root
# Change in .env if this model is unavailable on your free tier (see https://aistudio.google.com)
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
DEFAULT_FIELDS = ["people_and_organizations", "dates", "monetary_amounts", "key_topics"]


def get_client(api_key: str | None = None) -> genai.Client:
    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key:
        raise ValueError("Missing Gemini API key. Set GEMINI_API_KEY in your .env file.")
    return genai.Client(api_key=key)


RETRY_CODES = {429, 500, 502, 503, 504}  # temporary errors worth retrying
MAX_RETRIES = 4  # waits 2s, 4s, 8s, 16s between attempts


def _is_daily_quota(e: Exception) -> bool:
    """Gemini names the exhausted limit in the error (e.g. ...PerDay... vs ...PerMinute...)."""
    return "perday" in str(e).lower().replace(" ", "").replace("_", "")


def _chat(client: genai.Client, system: str, user: str, json_mode: bool = False) -> str:
    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=0,
        response_mime_type="application/json" if json_mode else None,
    )
    for attempt in range(MAX_RETRIES + 1):
        try:
            resp = client.models.generate_content(model=MODEL, contents=user, config=config)
            return (resp.text or "").strip()
        except errors.APIError as e:
            if e.code not in RETRY_CODES or attempt == MAX_RETRIES or (e.code == 429 and _is_daily_quota(e)):
                raise
            time.sleep(2 ** (attempt + 1))


def explain_error(e: Exception) -> str:
    """Turn an API error into a short, friendly message for the UI."""
    code = getattr(e, "code", None)
    if code in (500, 502, 503, 504):
        return "Gemini is busy right now (high demand). I retried several times, so please try again in a minute."
    if code == 429 and _is_daily_quota(e):
        return ("Gemini's daily free quota for this model is used up. It resets at midnight Pacific time. "
                "Or set GEMINI_MODEL in .env to a model that still has quota (see aistudio.google.com/rate-limit).")
    if code == 429:
        return ("Gemini rate limit or free-tier quota reached. Wait a minute and try again; "
                "if it keeps happening, you may have used up today's free quota.")
    if code in (401, 403):
        return "Gemini rejected the API key. Check GEMINI_API_KEY in your .env file."
    if code == 404:
        return "Gemini model not found. Set GEMINI_MODEL in your .env to a model available to you."
    return f"Gemini request failed: {e}"


def _labelled(pages: list[str]) -> str:
    return "\n\n".join(f"[Page {i}]\n{t.strip()}" for i, t in enumerate(pages, 1) if t.strip())


def _blocks(text: str, size: int = 12000) -> list[str]:
    return [text[i : i + size] for i in range(0, len(text), size)]


def summarize(client: genai.Client, pages: list[str], style: str = "concise") -> str:
    """Map-reduce summary so long documents still fit in the context window."""
    full = _labelled(pages)
    sys = f"You summarize documents accurately and {style}ly. Never invent facts."
    blocks = _blocks(full)
    if len(blocks) == 1:
        return _chat(client, sys, f"Summarize this document with a short overview and key bullet points:\n\n{full}")
    partials = [_chat(client, sys, f"Summarize this section of a longer document:\n\n{b}") for b in blocks]
    merged = "\n\n".join(partials)
    return _chat(client, sys, f"Combine these section summaries into one overview with key bullet points:\n\n{merged}")


def answer(client: genai.Client, index: VectorIndex, question: str, k: int = 4):
    """RAG: retrieve top-k chunks, answer only from them, return sources."""
    hits = index.search(question, k)
    context = "\n\n".join(f"[Page {c.page}] {c.text}" for c, _ in hits)
    sys = (
        "Answer the question using ONLY the provided context. Cite page numbers like (p. 3). "
        "If the context does not contain the answer, say you could not find it in the document."
    )
    text = _chat(client, sys, f"Context:\n{context}\n\nQuestion: {question}")
    return text, hits


def extract(client: genai.Client, pages: list[str], fields: list[str] | None = None) -> dict:
    """Return the requested fields as structured JSON (null if absent)."""
    fields = fields or DEFAULT_FIELDS
    sys = (
        "You extract information from documents. Respond with a single JSON object whose keys are "
        "exactly the requested fields. Use null when a field is not present. Do not guess."
    )
    text = _labelled(pages)[:40000]
    raw = _chat(client, sys, f"Fields: {json.dumps(fields)}\n\nDocument:\n{text}", json_mode=True)
    return json.loads(raw)