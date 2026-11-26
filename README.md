# DocuMind AI — Intelligent PDF Analysis & Retrieval

Upload a PDF and **summarize** it, **chat** with it, or **extract structured JSON** — with answers
grounded in the document and **page-level source citations**.

## Features
- **Summaries** – map-reduce summarization so long documents fit the context window
- **RAG Q&A** – sentence-transformer embeddings + FAISS semantic search; the LLM answers only from retrieved context
- **Structured extraction** – user-defined fields returned as JSON (`null` when absent, no guessing)
- **Source references** – every answer shows the retrieved chunks and page numbers

## Architecture
```
PDF → PyMuPDF (text per page) → overlapping chunks (page-tagged)
    → all-MiniLM-L6-v2 embeddings → FAISS index
Question → embed → top-k chunks → prompt (context only, cite pages) → OpenAI → answer + sources
```

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # add your OPENAI_API_KEY
streamlit run app.py
```

## Evaluation
Edit `eval/questions.json` with questions whose answers you know from a test PDF, then:
```bash
python eval/evaluate.py path/to/test.pdf eval/questions.json
```
Reports **retrieval hit rate** (was the right page retrieved?) and **answer accuracy** (keyword match).
Paste your results here:

| Document | Questions | Retrieval hit | Answer accuracy |
|---|---|---|---|
| _your test PDF_ | _n_ | _x%_ | _y%_ |

## Design decisions & limitations
- Chunk size 1000 chars / 200 overlap, split at sentence boundaries where possible
- `temperature=0` for reproducible answers
- Scanned (image-only) PDFs aren't supported — would need OCR
- Extraction uses the first ~40k characters; very long docs would need chunked extraction
- Single document per session, no persistence (by design, to keep scope tight)

## Deploy
Push to GitHub → [Streamlit Community Cloud](https://streamlit.io/cloud) → add `OPENAI_API_KEY` in Secrets.
