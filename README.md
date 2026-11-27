# DocuMind AI — Intelligent PDF Analysis & Retrieval

Upload a PDF and **summarize** it, **chat** with it, or **extract structured JSON**, with answers
grounded in the document and **page-level source citations**.

**Live demo:** https://pdf-analyzer-lbw4ybh9ghdsfegcyclkgk.streamlit.app/
(runs on a free Gemini quota, so if it shows a rate-limit message, wait a minute and retry)

## Features
- **Summaries**: map-reduce summarization so long documents fit the context window
- **RAG Q&A**: sentence-transformer embeddings + FAISS semantic search; the LLM answers only from retrieved context
- **Structured extraction**: user-defined fields returned as JSON (`null` when absent, no guessing)
- **Source references**: every answer shows the retrieved chunks and page numbers

## Tech stack
Python · Streamlit · PyMuPDF · Gemini (`gemini-3.1-flash-lite`) · sentence-transformers (`all-MiniLM-L6-v2`) · FAISS

## Architecture
```
PDF → PyMuPDF (text per page) → text cleaning → overlapping chunks (page-tagged)
    → all-MiniLM-L6-v2 embeddings → FAISS index
Question → embed → top-4 chunks → prompt (context only, cite pages) → Gemini → answer + sources
```

## Results

Evaluated on 30 questions over 2 medical papers (27 answerable, 3 unanswerable) with `gemini-3.1-flash-lite`,
`all-MiniLM-L6-v2`, top-4 retrieval, 1500-char chunks / 300 overlap.

| Metric | Result |
|---|---|
| Keyword-match accuracy (answerable) | 22/27 (81%) |
| Evidence retrieval rate (answering passage in retrieved chunks) | 21/27 (78%) |
| Page-level retrieval hit | 25/27 (93%) |
| Refusal accuracy (unanswerable) | 3/3 (100%) |

**Retrieval tuning** (retrieval-only runs, no LLM calls; evidence retrieval rate):

| Setting | Evidence retrieved |
|---|---|
| 1000/200 chunks, k=4, text cleaning off | 18/27 (67%) |
| 1000/200 chunks, k=4, text cleaning on | 18/27 (67%) |
| 1000/200 chunks, k=8, text cleaning on | 21/27 (78%) |
| **1500/300 chunks, k=4, text cleaning on** | **21/27 (78%)** |

Keyword-match accuracy rose from 67% (first full run, 1000/200 chunks) to 81% after tuning. Larger chunks matched
k=8 while sending the LLM only 4 chunks. PDF text cleaning (ligatures, hyphenation) showed no measurable effect on this set.

### Failure analysis
- **Most failures are retrieval misses, not hallucinations.** When the answering passage isn't retrieved, the model
  tends to say it couldn't find the answer, and it declined all 3 unanswerable questions correctly.
- **Chunk-boundary failure.** On the "limitations" question, the retrieved chunk started mid-sentence and held only the
  tail of the authors' list, so the model answered from the fragment and listed the wrong items.
- **Embedding-model misses.** Some passages (e.g. the Centeno 2014 multivariate result, the Pak VAS change) were not
  retrieved under any setting tested, even though the text extracts cleanly. A stronger embedding model is the next lever.
- **Wrong-passage answers.** In the first run, a survival-subgroup count was given as the cohort size: a plausible
  answer built from partial context.
- **Known quirk:** chunks can start mid-word because the overlap window is character-based. Word-boundary chunking
  is untested future work.

### Caveats
- Settings were tuned on the same 30 questions, so treat the numbers as indicative, not a held-out test.
- Between the first and final runs, two questions were corrected (one expected page added, one reworded).
- One evidence phrase ("further research") came from a different page's wording than the retrieved chunk, so that
  question passed on keywords but counts as an evidence miss. The retrieval metric is slightly conservative there.
- Keyword matching is a crude proxy; read the failure list in `data/results.md` rather than trusting the percentage alone.
- Only 2 documents and 3 unanswerable questions, so results will shift with other documents and models.

## Project structure
```
.
├── .env                 # your API key (not committed)
├── requirements.txt
├── README.md
├── data/                # sample PDFs, questions.json, results reports
└── src/
    ├── app.py           # Streamlit UI
    ├── llm.py           # prompts: summary, Q&A, extraction; retry and error handling
    ├── pdf_utils.py     # PDF text extraction, cleaning, chunking
    ├── retrieval.py     # embeddings + FAISS search
    └── evaluate.py      # evaluation script
```

## Run locally
Get a free key at [Google AI Studio](https://aistudio.google.com/app/apikey).
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # add your GEMINI_API_KEY (.env lives in the project root)
streamlit run src/app.py
```
Leave `GEMINI_MODEL` unset to use the default, `gemini-3.1-flash-lite`.

## Evaluation
`data/questions.json` holds 30 questions across 2 papers (27 answerable, 3 the document cannot answer), each with an
expected answer, keywords, expected page(s) and the passage that answers it. Questions were drafted with LLM
assistance and checked manually against the PDFs.
```bash
python src/evaluate.py --retrieval-only     # no Gemini calls: tests retrieval only; try --k / --chunk-size here
python src/evaluate.py                      # full run; add --judge for LLM-graded accuracy as a second opinion
```
Metrics: page-level retrieval hit, **evidence retrieval rate** (is the answering passage inside the retrieved chunks?),
**keyword-match accuracy**, and refusal accuracy on unanswerable questions. Every failed answer is labelled a
*retrieval* failure or a *generation* failure.
Reports land in `data/results.md` (full run) and `data/retrieval_<settings>.md` (one file per retrieval-only setting,
e.g. `retrieval_k4_chunk1500_clean.md`); raw answers and retrieved chunks are in the matching `.json` files.

## Design decisions & limitations
- Chunk size 1500 chars / 300 overlap, split at sentence boundaries where possible; top-4 retrieval (chosen from the tuning runs above)
- `temperature=0` for reproducible answers
- Automatic retries on Gemini 429/503 errors, with friendly messages in the UI
- Scanned (image-only) PDFs aren't supported; they would need OCR
- Extraction uses the first ~40k characters; very long docs would need chunked extraction
- Single document per session, no persistence (by design, to keep scope tight)

## Deploy (Streamlit Community Cloud)
1. Push the repo to GitHub (`.env` is gitignored; commit `data/` PDFs only if their license allows).
2. On share.streamlit.io choose the repo and set the main file to `src/app.py`.
3. In *Advanced settings → Secrets* add `GEMINI_API_KEY = "your-key"`. The app reads it from the environment, so
   the key never reaches the browser. Leave `GEMINI_MODEL` unset.
4. The app opens with a sample document preloaded, shows a friendly message on Gemini rate limits (429) or
   overload (503), and caps requests per session (`MAX_REQUESTS_PER_SESSION`, default 30).

## Sample documents
The evaluation uses two published papers:
- `Bulletin_pdf.pdf`: Hidayat I, Khan MA, Awan MN, Siddiq A, Shamim N, Khan H. *Outcomes of Autologous Haematopoietic
  Stem Cell Transplant in Lymphomas: A Single Centre Study.* J Coll Physicians Surg Pak 2025; 35(04):508-512.
  DOI: [10.29271/jcpsp.2025.04.508](https://doi.org/10.29271/jcpsp.2025.04.508). Published by the journal as Open Access;
  see the DOI page for the licence terms.
- `01-Biazzo.pdf`: Biazzo A, Masia F, Verde F. *Mesenchymal stem cell therapy for hip osteoarthritis: a systematic review.*
  Acta Orthop Belg 2021; 87 e-supplement 1:1-7. © Acta Orthopaedica Belgica. Not redistributed in this repository;
  download it from the journal and place it in `data/` to reproduce the evaluation.