# DocuMind AI — Intelligent PDF Analysis & Retrieval

Upload a PDF and **summarize** it, **chat** with it, or **extract structured JSON** — with answers
grounded in the document and **page-level source citations**.

## Features
- **Summaries** – map-reduce summarization so long documents fit the context window
- **RAG Q&A** – sentence-transformer embeddings + FAISS semantic search; the LLM answers only from retrieved context
- **Structured extraction** – user-defined fields returned as JSON (`null` when absent, no guessing)
- **Source references** – every answer shows the retrieved chunks and page numbers

## Project structure
```
.
├── .env                 # your API key (not committed)
├── .venv/               # virtual environment
├── requirements.txt
├── README.md
├── data/                # test PDFs, questions.json, results.md
└── src/
    ├── app.py           # Streamlit UI
    ├── llm.py           # prompts: summary, Q&A, extraction
    ├── pdf_utils.py     # PDF text extraction + chunking
    ├── retrieval.py     # embeddings + FAISS search
    └── evaluate.py      # evaluation script
```

## Architecture
```
PDF → PyMuPDF (text per page) → overlapping chunks (page-tagged)
    → all-MiniLM-L6-v2 embeddings → FAISS index
Question → embed → top-k chunks → prompt (context only, cite pages) → Gemini → answer + sources
```

## Get a free Gemini API key
Create one at [Google AI Studio](https://aistudio.google.com/app/apikey). The free tier has rate limits, so if you see a 429 error, wait a minute and retry.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # add your GEMINI_API_KEY (.env lives in the project root)
streamlit run src/app.py
```

## Evaluation
`data/questions.json` holds 30 questions across 2 papers (27 answerable, 3 the document cannot answer), each with an
expected answer, keywords, expected page(s) and the exact passage that answers it. Questions were drafted with LLM
assistance and checked manually against the PDFs. Run from the project root:
```bash
python src/evaluate.py --retrieval-only     # no Gemini calls: tests retrieval only, tune --k / --chunk-size here
python src/evaluate.py                      # full run; add --judge for LLM-graded accuracy as a second opinion
```
Metrics: page-level retrieval hit, **evidence retrieval rate** (is the answering passage inside the retrieved chunks?),
**keyword-match accuracy** (a crude proxy), and refusal accuracy on unanswerable questions. Every failed answer is
labelled a *retrieval* failure (passage not retrieved) or a *generation* failure (passage retrieved, answer still wrong).
Reports land in `data/results.md` and `data/retrieval_results.md`; raw answers and retrieved chunks are in the `.json` files.

Results: see [`data/results.md`](data/results.md). Settings were tuned on this same 30-question set, so treat the
final numbers as indicative, not as a held-out test.

## Design decisions & limitations
- Chunk size 1000 chars / 200 overlap, split at sentence boundaries where possible
- `temperature=0` for reproducible answers
- Scanned (image-only) PDFs aren't supported — would need OCR
- Extraction uses the first ~40k characters; very long docs would need chunked extraction
- Single document per session, no persistence (by design, to keep scope tight)

## Deploy (Streamlit Community Cloud)
1. Push the repo to GitHub (`.env` is gitignored; commit `data/` PDFs only if their license allows).
2. On share.streamlit.io choose the repo, set the main file to `src/app.py`.
3. In *Advanced settings → Secrets* add `GEMINI_API_KEY = "your-key"`. The app reads it from the environment, so
   the key never reaches the browser.
4. The app opens with a sample document preloaded, shows a friendly message on Gemini rate limits (429) or
   overload (503), and caps requests per session (`MAX_REQUESTS_PER_SESSION`, default 30).