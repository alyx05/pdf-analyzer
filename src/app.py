"""DocuMind AI - Streamlit front end."""
import os

import streamlit as st
from dotenv import load_dotenv

import llm
from pdf_utils import chunk_pages, extract_pages
from retrieval import VectorIndex

load_dotenv()
st.set_page_config(page_title="DocuMind AI", page_icon="📄", layout="wide")
st.title("📄 DocuMind AI")
st.caption("Upload a PDF, then summarize it, chat with it, or extract structured data.")

with st.sidebar:
    st.header("Settings")
    # The key from .env stays on the server and is never sent to the browser.
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        api_key = st.text_input("Gemini API key", type="password")
    k = st.slider("Chunks retrieved per question", 2, 8, 4)
    st.markdown("---")
    uploaded = st.file_uploader("Upload a PDF", type="pdf")

if not uploaded:
    st.info("Upload a PDF in the sidebar to get started.")
    st.stop()
if not api_key:
    st.warning("Add GEMINI_API_KEY to your .env file, or enter a key in the sidebar.")
    st.stop()

# Process the PDF once per upload
if st.session_state.get("doc_name") != uploaded.name:
    with st.spinner("Reading and indexing document..."):
        try:
            pages = extract_pages(uploaded.getvalue())
            chunks = chunk_pages(pages)
            st.session_state.update(
                doc_name=uploaded.name, pages=pages, index=VectorIndex(chunks),
                chat=[], summary=None, extraction=None,
            )
        except Exception as e:
            st.error(f"Could not process PDF: {e}")
            st.stop()

pages, index = st.session_state.pages, st.session_state.index
st.success(f"**{uploaded.name}** — {len(pages)} pages, {len(index.chunks)} chunks indexed")
client = llm.get_client(api_key)

tab_sum, tab_chat, tab_ext = st.tabs(["📝 Summary", "💬 Ask questions", "🧾 Extract data"])

with tab_sum:
    if st.button("Generate summary"):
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
    if q := st.chat_input("Ask something about this document"):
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
    if st.button("Extract"):
        fields = [f.strip() for f in fields_in.split(",") if f.strip()]
        with st.spinner("Extracting..."):
            try:
                st.session_state.extraction = llm.extract(client, pages, fields)
            except Exception as e:
                st.error(llm.explain_error(e))
    if st.session_state.extraction:
        st.json(st.session_state.extraction)
        import json
        st.download_button("Download JSON", json.dumps(st.session_state.extraction, indent=2),
                           file_name="extraction.json", mime="application/json")