# DocuMind retrieval-only results

30 questions across 2 documents (27 answerable, 3 unanswerable) · no LLM (retrieval only) · embeddings `all-MiniLM-L6-v2` · top-8 retrieval · chunks of 1000 chars with 200 overlap · PDF text cleaning on

## Summary

| Metric | Result |
|---|---|
| Retrieval hit rate (expected page in top-8, page-level) | 26/27 (96%) |
| Evidence retrieval rate (answering passage in top-8 chunks) | 21/27 (78%) |

## Per document

| Document | Answerable | Page hit | Evidence retrieved |
|---|---|---|---|
| 01-Biazzo.pdf | 14 | 13/14 (93%) | 10/14 (71%) |
| Bulletin_pdf.pdf | 13 | 13/13 (100%) | 11/13 (85%) |

## Questions whose answering passage was NOT retrieved (6)

**01-Biazzo.pdf** - Which databases were searched, and in which year?
- Expected pages [2]; retrieved pages [2, 3, 5, 6]
- Passage that answers it: pubmed, embase and the cochrane library

**01-Biazzo.pdf** - In the 2014 Centeno et al. study, which patients had better results in the multivariate analysis?
- Expected pages [3]; retrieved pages [2, 4, 5, 6]
- Passage that answers it: better results for patients aged < 55 years

**01-Biazzo.pdf** - What was the follow-up range and the average follow-up across the studies?
- Expected pages [1, 5]; retrieved pages [2, 4, 5, 6]
- Passage that answers it: 3-30 months, average 13.6

**01-Biazzo.pdf** - What further research do the authors recommend?
- Expected pages [1, 6]; retrieved pages [1, 2, 3, 6, 7]
- Passage that answers it: above all rcts to evaluate the efficacy of mscs

**Bulletin_pdf.pdf** - How many patients had Hodgkin disease and how many had non-Hodgkin lymphoma?
- Expected pages [2]; retrieved pages [1, 2, 3, 4]
- Passage that answers it: 34 (58%) were in the hd

**Bulletin_pdf.pdf** - Which factors remained significant in the multivariate analysis?
- Expected pages [1, 3]; retrieved pages [1, 2, 3, 4]
- Passage that answers it: only septic shock and time to relapse after the first cr remained significant
