# DocuMind retrieval-only results

30 questions across 2 documents (27 answerable, 3 unanswerable) · no LLM (retrieval only) · embeddings `all-MiniLM-L6-v2` · top-4 retrieval · chunks of 1000 chars with 200 overlap · PDF text cleaning OFF

## Summary

| Metric | Result |
|---|---|
| Retrieval hit rate (expected page in top-4, page-level) | 25/27 (93%) |
| Evidence retrieval rate (answering passage in top-4 chunks) | 18/27 (67%) |

## Per document

| Document | Answerable | Page hit | Evidence retrieved |
|---|---|---|---|
| 01-Biazzo.pdf | 14 | 13/14 (93%) | 9/14 (64%) |
| Bulletin_pdf.pdf | 13 | 12/13 (92%) | 9/13 (69%) |

## Questions whose answering passage was NOT retrieved (9)

**01-Biazzo.pdf** - Which databases were searched, and in which year?
- Expected pages [2]; retrieved pages [2, 3, 5, 6]
- Passage that answers it: pubmed, embase and the cochrane library

**01-Biazzo.pdf** - How did the VAS score change in the Pak et al. (2013) study?
- Expected pages [3, 4]; retrieved pages [2, 4, 5]
- Passage that answers it: 6,55 pre-treatment versus 4,43

**01-Biazzo.pdf** - In the 2014 Centeno et al. study, which patients had better results in the multivariate analysis?
- Expected pages [3]; retrieved pages [2, 4, 5, 6]
- Passage that answers it: better results for patients aged < 55 years

**01-Biazzo.pdf** - What was the follow-up range and the average follow-up across the studies?
- Expected pages [1, 5]; retrieved pages [2, 5, 6]
- Passage that answers it: 3-30 months, average 13.6

**01-Biazzo.pdf** - What further research do the authors recommend?
- Expected pages [1, 6]; retrieved pages [1, 2, 6]
- Passage that answers it: above all rcts to evaluate the efficacy of mscs

**Bulletin_pdf.pdf** - How many patients who underwent auto HSCT were analysed in this study?
- Expected pages [1, 2]; retrieved pages [1, 3]
- Passage that answers it: clinical records of 59 patients|total of 59 patients

**Bulletin_pdf.pdf** - How many patients had Hodgkin disease and how many had non-Hodgkin lymphoma?
- Expected pages [2]; retrieved pages [1, 3, 4]
- Passage that answers it: 34 (58%) were in the hd

**Bulletin_pdf.pdf** - Which factors remained significant in the multivariate analysis?
- Expected pages [1, 3]; retrieved pages [1, 2, 4]
- Passage that answers it: only septic shock and time to relapse after the first cr remained significant

**Bulletin_pdf.pdf** - What limitations did the authors list for this study?
- Expected pages [3]; retrieved pages [3, 4]
- Passage that answers it: possible selection bias that would exclude
