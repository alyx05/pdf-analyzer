# DocuMind evaluation results

30 questions across 2 documents (27 answerable, 3 unanswerable) · LLM `gemini-3.1-flash-lite` · embeddings `all-MiniLM-L6-v2` · top-4 retrieval · chunks of 1500 chars with 300 overlap · PDF text cleaning on

## Summary

| Metric | Result |
|---|---|
| Retrieval hit rate (expected page in top-4, page-level) | 25/27 (93%) |
| Evidence retrieval rate (answering passage in top-4 chunks) | 21/27 (78%) |
| Keyword-match accuracy (answerable questions) | 22/27 (81%) |
| Refusal accuracy (unanswerable questions) | 3/3 (100%) |

## Why answerable questions failed

| Cause | Count |
|---|---|
| Retrieval: the supporting passage was not in the retrieved chunks | 5 |

## Per document

| Document | Questions | Page hit | Evidence retrieved | Keyword-match accuracy |
|---|---|---|---|---|
| 01-Biazzo.pdf | 16 | 13/14 (93%) | 10/14 (71%) | 13/16 (81%) |
| Bulletin_pdf.pdf | 14 | 12/13 (92%) | 11/13 (85%) | 12/14 (86%) |

## Failures and misses (6)

**01-Biazzo.pdf** - How did the VAS score change in the Pak et al. (2013) study?
- Expected: From 6.55 before treatment to 4.43 after (last follow-up 26 months). (pages [3, 4]); retrieved pages [4, 5]
- Got: I could not find the answer in the document. While the text mentions Pak et al. (2013) in the context of study characteristics and adverse events, it does not provide the VAS score data for that specific study (p. 4, 5).
- Keyword match: FAIL · page hit: yes · evidence retrieved: NO
- Cause: Retrieval: the supporting passage was not in the retrieved chunks

**01-Biazzo.pdf** - In the 2014 Centeno et al. study, which patients had better results in the multivariate analysis?
- Expected: Patients younger than 55 years. (pages [3]); retrieved pages [4, 5]
- Got: I could not find the answer in the document.
- Keyword match: FAIL · page hit: NO · evidence retrieved: NO
- Cause: Retrieval: the supporting passage was not in the retrieved chunks

**01-Biazzo.pdf** - What was the follow-up range and the average follow-up across the studies?
- Expected: 3-30 months, average 13.6 months. (pages [1, 5]); retrieved pages [2, 4, 5]
- Got: Based on the provided document, the follow-up range and average follow-up are as follows:

*   **Follow-up range:** The document mentions a range of 16–40 months for the study by Mardones et al. (p. 5).
*   **Average follow-up:** The document states an average follow-up of 27.9 months for the study
- Keyword match: FAIL · page hit: yes · evidence retrieved: NO
- Cause: Retrieval: the supporting passage was not in the retrieved chunks

**01-Biazzo.pdf** - What further research do the authors recommend?
- Expected: Randomized controlled trials comparing MSCs with PRP and HA injections, using standardized tools and no adjuvants. (pages [1, 6]); retrieved pages [1, 2, 6]
- Got: The authors recommend performing randomized controlled trials to evaluate the efficacy of mesenchymal stem cells compared to validated infiltrative treatments with platelet-rich plasma and hyaluronic acid (p. 1).
- Keyword match: pass · page hit: yes · evidence retrieved: NO
- Cause: Answer passed; retrieval metric missed (see above)

**Bulletin_pdf.pdf** - What was the most common peri-transplant complication?
- Expected: Febrile neutropenia (43 patients, 75%). (pages [2]); retrieved pages [1, 3]
- Got: I could not find the answer to what the "most common" peri-transplant complication was in the provided document. The text states that "complications following transplantation were common" and notes that "one-fourth of patients experienced septic shock" (p. 3), but it does not rank the complications
- Keyword match: FAIL · page hit: NO · evidence retrieved: NO
- Cause: Retrieval: the supporting passage was not in the retrieved chunks

**Bulletin_pdf.pdf** - What limitations did the authors list for this study?
- Expected: Retrospective design, varied lymphoma population, and possible selection bias. (pages [3]); retrieved pages [2, 3, 4]
- Got: The limitations listed by the authors for this study are comorbidities, PET-positive PR, and failed mobilisation (p. 3).
- Keyword match: FAIL · page hit: yes · evidence retrieved: NO
- Cause: Retrieval: the supporting passage was not in the retrieved chunks

## Method and limitations

- Keyword matching is a crude proxy: it can fail correct paraphrases and pass partly wrong answers. Read the failure list rather than trusting the percentage alone.
- Questions, expected answers and evidence passages were drafted with LLM assistance and checked manually against the source PDFs.
- Small sample (30 questions, only 3 unanswerable); results will shift with other documents, models and settings.
