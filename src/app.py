"""DocuMind AI - Streamlit front end."""
import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

import llm
from pdf_utils import chunk_pages, extract_pages
from retrieval import VectorIndex

load_dotenv()
SAMPLES_DIR = Path(__file__).resolve().parent.parent / "data"
SAMPLES = sorted(p.name for p in SAMPLES_DIR.glob("*.pdf")) if SAMPLES_DIR.exists() else []
# Soft cap on LLM requests per browser session, so a public demo's free quota isn't burned by accident
MAX_REQUESTS = int(os.getenv("MAX_REQUESTS_PER_SESSION", "30"))


def can_call() -> bool:
    if st.session_state.calls >= MAX_REQUESTS:
        st.warning("This demo's request limit for one session has been reached, which keeps the free "
                   "quota available for everyone. Refresh the page to start a new session.")
        return False
    st.session_state.calls += 1
    return True


st.set_page_config(page_title="DocuMind AI", page_icon="📄", layout="wide")
st.session_state.setdefault("calls", 0)
st.title("📄 DocuMind AI")
st.caption("Summarize a PDF, chat with it (with page citations), or extract structured data.")

with st.sidebar:
    st.header("Settings")
    # The key from .env stays on the server and is never sent to the browser.
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        api_key = st.text_input("Gemini API key", type="password")
    k = st.slider("Chunks retrieved per question", 2, 8, 4)
    st.markdown("---")
    uploaded = st.file_uploader("Upload your own PDF", type="pdf")
    sample = st.selectbox("...or try a sample document", SAMPLES) if SAMPLES else None

if uploaded:
    doc_name, doc_bytes = uploaded.name, uploaded.getvalue()
elif sample:
    doc_name, doc_bytes = sample, (SAMPLES_DIR / sample).read_bytes()
else:
    st.info("Upload a PDF in the sidebar to get started.")
    st.stop()
if not api_key:
    st.warning("Add GEMINI_API_KEY to your .env file, or enter a key in the sidebar.")
    st.stop()

# Process the PDF once per upload
if st.session_state.get("doc_name") != doc_name:
    with st.spinner("Reading and indexing document..."):
        try:
            pages = extract_pages(doc_bytes)
            chunks = chunk_pages(pages)
            st.session_state.update(
                doc_name=doc_name, pages=pages, index=VectorIndex(chunks),
                chat=[], summary=None, extraction=None,
            )
        except Exception as e:
            st.error(f"Could not process PDF: {e}")
            st.stop()

pages, index = st.session_state.pages, st.session_state.index
st.success(f"**{doc_name}** — {len(pages)} pages, {len(index.chunks)} chunks indexed")
client = llm.get_client(api_key)

tab_sum, tab_chat, tab_ext = st.tabs(["📝 Summary", "💬 Ask questions", "🧾 Extract data"])

with tab_sum:
    if st.button("Generate summary") and can_call():
        with st.spinner("Summarizing..."):
            try:
                st.session_state.summary = llm.summarize(client, pages)
            except Exception as e:
                st.error(llm.explain_error(e))
    if st.session_state.summary:
        st.markdown(st.session_state.summary)

with tab_chat:
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("Sources"):
                    for page, score, text in msg["sources"]:
                        st.markdown(f"**Page {page}** (similarity {score:.2f})")
                        st.caption(text)
    if (q := st.chat_input("Ask something about this document")) and can_call():
        with st.spinner("Thinking..."):
            try:
                text, hits = llm.answer(client, index, q, k)
            except Exception as e:
                st.error(llm.explain_error(e))
            else:
                sources = [(c.page, s, c.text) for c, s in hits]
                st.session_state.chat.append({"role": "user", "content": q})
                st.session_state.chat.append({"role": "assistant", "content": text, "sources": sources})
                st.rerun()

with tab_ext:
    fields_in = st.text_input(
        "Fields to extract (comma-separated)",
        value="people_and_organizations, dates, monetary_amounts, key_topics",
    )
    if st.button("Extract") and can_call():
        fields = [f.strip() for f in fields_in.split(",") if f.strip()]
        with st.spinner("Extracting..."):
            try:
                st.session_state.extraction = llm.extract(client, pages, fields)
            except Exception as e:
                st.error(llm.explain_error(e))
    if st.session_state.extraction:
        st.json(st.session_state.extraction)
        st.download_button("Download JSON", json.dumps(st.session_state.extraction, indent=2),
                           file_name="extraction.json", mime="application/json")