# DocuMind evaluation results

30 questions across 2 documents (27 answerable, 3 unanswerable) · LLM `gemini-3.1-flash-lite` · embeddings `all-MiniLM-L6-v2` · top-4 retrieval · temperature 0

## Summary

| Metric | Result |
|---|---|
| Retrieval hit rate (expected page in top-4) | 24/27 (89%) |
| Keyword-match accuracy (answerable questions) | 18/27 (67%) |
| Refusal accuracy (unanswerable questions) | 3/3 (100%) |

## Per document

| Document | Questions | Retrieval hit | Keyword-match accuracy |
|---|---|---|---|
| 01-Biazzo.pdf | 16 | 12/14 (86%) | 11/16 (69%) |
| Bulletin_pdf.pdf | 14 | 12/13 (92%) | 10/14 (71%) |

## Failures and misses (10)

**01-Biazzo.pdf** - How many studies were included in this systematic review?
- Expected: Nine studies. (pages [1, 3]); retrieved pages [2, 5, 6]
- Got: There were 9 studies included in this systematic review (p. 2).
- Keyword match: pass · retrieval: MISS

**01-Biazzo.pdf** - What study designs did the included studies have?
- Expected: 7 retrospective case series, 1 prospective case series and 1 prospective cohort study. (pages [2, 3]); retrieved pages [2, 4, 6]
- Got: The included studies had the following study designs: retrospective case series, prospective case series, and prospective cohort (p. 2).
- Keyword match: FAIL · retrieval: hit

**01-Biazzo.pdf** - Which databases were searched, and in which year?
- Expected: PubMed, EMBASE and the Cochrane Library, on 24 May 2019. (pages [2]); retrieved pages [2, 3, 5, 6]
- Got: I could not find the answer in the document.
- Keyword match: FAIL · retrieval: hit

**01-Biazzo.pdf** - How many injections did Mardones et al. give, and when were they given?
- Expected: 3 injections: on the day of aspiration, then at 7 and 14 days. (pages [3]); retrieved pages [3, 5]
- Got: I could not find the specific number of injections or the timing of those injections for the study by Mardones et al. in the provided document.
- Keyword match: FAIL · retrieval: hit

**01-Biazzo.pdf** - In the 2014 Centeno et al. study, which patients had better results in the multivariate analysis?
- Expected: Patients younger than 55 years. (pages [3]); retrieved pages [2, 4, 5, 6]
- Got: I could not find the answer in the document. While the text mentions Centeno et al. (p. 6), it does not provide the results of a multivariate analysis for their 2014 study.
- Keyword match: FAIL · retrieval: MISS

**01-Biazzo.pdf** - What was the follow-up range and the average follow-up across the studies?
- Expected: 3-30 months, average 13.6 months. (pages [1, 5]); retrieved pages [2, 5, 6]
- Got: Based on the provided document, the follow-up information is as follows:

*   **Mardones et al. (21):** The average follow-up was 16–40 months (p. 5) or 27.9 months (range 16–40 months) (p. 5).
*   **Rodriguez-Fontan et al. (19):** The average follow-up was 13 months (p. 5).
*   **Emadedin et al. (2
- Keyword match: FAIL · retrieval: hit

**Bulletin_pdf.pdf** - How many patients who underwent auto HSCT were analysed in this study?
- Expected: 59 patients. (pages [1, 2]); retrieved pages [1, 3]
- Got: I could not find the specific number of patients who underwent auto HSCT in the provided document.
- Keyword match: FAIL · retrieval: hit

**Bulletin_pdf.pdf** - How many patients had Hodgkin disease and how many had non-Hodgkin lymphoma?
- Expected: 34 (58%) Hodgkin disease and 25 (42%) non-Hodgkin lymphoma. (pages [2]); retrieved pages [1, 3, 4]
- Got: I could not find the total number of patients with non-Hodgkin lymphoma in the document. Regarding Hodgkin disease (HD), the text states there were 29 patients (p. 3).
- Keyword match: FAIL · retrieval: MISS

**Bulletin_pdf.pdf** - Which factors remained significant in the multivariate analysis?
- Expected: Septic shock and time to relapse after the first complete remission. (pages [1, 3]); retrieved pages [1, 2, 4]
- Got: I could not find the specific factors that remained significant in the multivariate analysis in the provided document. The text states that "Cox-regression was used to check the hazard ratio of signiﬁcant variables" (p. 1) and that "Age was the only factor signiﬁcantly associated with both OS and DF
- Keyword match: FAIL · retrieval: hit

**Bulletin_pdf.pdf** - What limitations did the authors list for this study?
- Expected: Retrospective design, varied lymphoma population, and possible selection bias. (pages [3]); retrieved pages [3, 4]
- Got: I could not find the answer in the document. The provided text discusses study findings, comparisons to previous research, and statistical outcomes, but it does not explicitly list the limitations of the study.
- Keyword match: FAIL · retrieval: hit

## Method and limitations

- Keyword matching is a crude proxy: it can fail correct paraphrases and pass partly wrong answers. Read the failure list rather than trusting the percentage alone.
- Questions and expected answers were written by hand from the source PDFs.
- Small sample (30 questions); results will shift with other documents, models and settings.
