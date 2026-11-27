"""Evaluate DocuMind on questions with known answers, across several PDFs.

Run from the project root:
    python src/evaluate.py                          # full run (uses Gemini, ~1 request per question)
    python src/evaluate.py --retrieval-only         # NO Gemini calls: tests retrieval only
    python src/evaluate.py --retrieval-only --k 8 --chunk-size 1500
    python src/evaluate.py --retrieval-only --no-clean      # text cleaning off, for before/after
    python src/evaluate.py --judge                  # also grade answers with the LLM

PDFs are read from data/. Each question in data/questions.json looks like:
    {"pdf": "paper.pdf", "question": "...", "expected_answer": "...",
     "expected_keywords": ["9|nine"], "expected_page": [1, 3],
     "evidence": "short exact passage from the PDF|alternative wording", "answerable": true}
'a|b' means either alternative counts. "answerable": false marks questions the document
cannot answer; the correct behaviour is then to say so instead of guessing.

Metrics
  - Retrieval hit rate (page-level): an expected page is among the retrieved chunks' pages.
    Generous: the right page can be retrieved while the right passage is not.
  - Evidence retrieval rate (chunk-level): the passage that answers the question is inside the
    retrieved chunks. This is the retrieval number to trust.
  - Keyword-match accuracy: every expected keyword appears in the answer (crude: misses
    paraphrases, can pass partly wrong answers).
  - Refusal accuracy: unanswerable questions correctly declined.
  - LLM-judge accuracy (--judge): Gemini grades answers against expected_answer.
Each failed answer is labelled as a retrieval failure (evidence not retrieved) or a generation
failure (evidence retrieved, answer still wrong). Outputs go to data/ (results.md/.json, or
retrieval_k4_chunk1000_clean.md/.json etc. for --retrieval-only: one file per setting).
"""
import argparse
import json
import re
import time
import unicodedata
from pathlib import Path

from dotenv import load_dotenv

import llm
from pdf_utils import DEFAULT_CHUNK_SIZE, DEFAULT_OVERLAP, chunk_pages, extract_pages
from retrieval import MODEL_NAME as EMBED_MODEL
from retrieval import VectorIndex

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SAMPLES_DIR = DATA_DIR  # PDFs sit directly in data/
NOT_FOUND = ("could not find", "couldn't find", "not mentioned", "does not contain",
             "not in the document", "no information", "not provided", "not specified")


def load_index(name: str, cache: dict, chunk_size: int, overlap: int, clean: bool = True) -> VectorIndex:
    if name not in cache:
        path = SAMPLES_DIR / name
        if not path.exists():
            raise FileNotFoundError(f"{path} not found - put the PDF in data/")
        cache[name] = VectorIndex(chunk_pages(extract_pages(path.read_bytes(), clean), chunk_size, overlap))
    return cache[name]


def _norm(s: str) -> str:
    """Lowercase, expand ligatures and re-join line-end hyphenation, so matching ignores PDF artifacts."""
    s = unicodedata.normalize("NFKC", s).lower()
    return re.sub(r"(?<=[a-z])- (?=[a-z])", "", s)


def kw_match(keyword: str, text: str) -> bool:
    """A keyword may list alternatives separated by '|' (e.g. '9|nine'); any one counts."""
    t = _norm(text)
    return any(_norm(alt.strip()) in t for alt in keyword.split("|"))


def expected_pages(case: dict) -> list[int]:
    p = case.get("expected_page")
    return [] if p is None else (p if isinstance(p, list) else [p])


def evidence_found(case: dict, context: str) -> bool:
    """Is the passage that answers the question inside the retrieved text?"""
    if case.get("evidence"):
        return kw_match(case["evidence"], context)
    return all(kw_match(kw, context) for kw in case.get("expected_keywords", []))


def is_refusal(answer: str) -> bool:
    return any(p in answer.lower() for p in NOT_FOUND)


def diagnose(r: dict):
    """Why did an answerable question fail? None if it didn't."""
    if not r["answerable"] or r["keyword_correct"] is not False:
        return None
    if r["evidence_retrieved"] is False:
        return "Retrieval: the supporting passage was not in the retrieved chunks"
    if is_refusal(r["answer"]):
        return "Generation: refused although the supporting passage was retrieved"
    return "Generation: answer incomplete or wrong although the supporting passage was retrieved"


def judge(client, case: dict, answer: str) -> bool:
    if case.get("answerable", True):
        reference = case.get("expected_answer") or ", ".join(case["expected_keywords"])
    else:
        reference = "The document does not contain the answer. A correct response says it could not find it."
    raw = llm._chat(
        client,
        "You are a strict grader. Decide if the answer is consistent with the reference and does not "
        'add unsupported claims. Reply with JSON only: {"correct": true or false}.',
        f"Question: {case['question']}\nReference: {reference}\nAnswer: {answer}",
        json_mode=True,
    )
    return bool(json.loads(raw).get("correct"))


def rate(values: list) -> str:
    vals = [v for v in values if v is not None]
    return f"{sum(vals)}/{len(vals)} ({sum(vals) / len(vals):.0%})" if vals else "n/a"


def run(q_path: Path, k: int, use_judge: bool, pause: float, chunk_size: int, overlap: int,
        retrieval_only: bool, clean: bool = True, max_consecutive_errors: int = 3):
    """Returns (results, total_questions). Stops early if requests keep failing (e.g. quota used up)."""
    cases = json.loads(q_path.read_text(encoding="utf-8"))
    client = None if retrieval_only else llm.get_client()
    cache, results, consecutive = {}, [], 0
    for i, c in enumerate(cases, 1):
        answerable = c.get("answerable", True)
        row = {"pdf": c["pdf"], "question": c["question"], "answerable": answerable,
               "expected_answer": c.get("expected_answer", ""), "expected_keywords": c.get("expected_keywords", []),
               "expected_pages": expected_pages(c), "evidence": c.get("evidence", ""),
               "error": None, "answer": "", "keyword_correct": None, "judge_correct": None, "judge_error": None}
        try:
            index = load_index(c["pdf"], cache, chunk_size, overlap, clean)
            if retrieval_only:
                hits = index.search(c["question"], k)
            else:
                row["answer"], hits = llm.answer(client, index, c["question"], k)
            context = " ".join(ch.text for ch, _ in hits)
            row["retrieved_pages"] = sorted({ch.page for ch, _ in hits})
            row["retrieved_chunks"] = [{"page": ch.page, "score": round(s, 3), "text": ch.text} for ch, s in hits]
            row["retrieval_hit"] = (bool(set(row["expected_pages"]) & set(row["retrieved_pages"]))
                                    if answerable and row["expected_pages"] else None)
            row["evidence_retrieved"] = evidence_found(c, context) if answerable else None
            if not retrieval_only:
                row["keyword_correct"] = (all(kw_match(kw, row["answer"]) for kw in c["expected_keywords"])
                                          if answerable else is_refusal(row["answer"]))
        except Exception as e:  # reported as an error, never counted as a wrong answer
            row.update(retrieved_pages=[], retrieved_chunks=[], retrieval_hit=None, evidence_retrieved=None,
                       error=f"{llm.explain_error(e)} [{type(e).__name__}: {str(e)[:600]}]")
        else:
            if use_judge and not retrieval_only:  # a judge failure must not throw away a good answer
                try:
                    row["judge_correct"] = judge(client, c, row["answer"])
                except Exception as e:
                    row["judge_error"] = f"{llm.explain_error(e)} [{type(e).__name__}: {str(e)[:600]}]"
        results.append(row)
        if row["error"]:
            status = "ERR "
        elif retrieval_only:
            status = "n/a " if row["evidence_retrieved"] is None else ("HIT " if row["evidence_retrieved"] else "MISS")
        else:
            status = "OK  " if row["keyword_correct"] else "FAIL"
        print(f"[{i}/{len(cases)}] {status} {c['pdf']}: {c['question'][:70]}")
        if row["error"]:
            print(f"        -> {row['error']}")
        if row["judge_error"]:
            print(f"        -> judge failed: {row['judge_error']}")
        consecutive = consecutive + 1 if row["error"] else 0
        if consecutive >= max_consecutive_errors:
            print(f"\nStopping: {consecutive} requests in a row failed, so the rest would too. "
                  "Fix the error above (key, model name or daily quota) and re-run.")
            break
        if not retrieval_only:
            time.sleep(pause)  # be gentle with free-tier rate limits
    return results, len(cases)


def _header(results, k, settings, title):
    n_docs = len({r["pdf"] for r in results})
    ans = sum(r["answerable"] for r in results)
    model = "no LLM (retrieval only)" if settings["retrieval_only"] else f"LLM `{llm.MODEL}`"
    return [f"# {title}", "",
            f"{len(results)} questions across {n_docs} documents ({ans} answerable, {len(results) - ans} unanswerable)"
            f" · {model} · embeddings `{EMBED_MODEL}` · top-{k} retrieval · "
            f"chunks of {settings['chunk_size']} chars with {settings['overlap']} overlap · "
            f"PDF text cleaning {'on' if settings['clean'] else 'OFF'}", ""]


def _retrieval_rows(ans_rows, k):
    return [f"| Retrieval hit rate (expected page in top-{k}, page-level) | {rate([r['retrieval_hit'] for r in ans_rows])} |",
            f"| Evidence retrieval rate (answering passage in top-{k} chunks) | {rate([r['evidence_retrieved'] for r in ans_rows])} |"]


def _misses(rows):
    lines = []
    for r in rows:
        lines += [f"**{r['pdf']}** - {r['question']}",
                  f"- Expected pages {r['expected_pages'] or 'n/a'}; retrieved pages {r['retrieved_pages']}",
                  f"- Passage that answers it: {r['evidence'] or r['expected_keywords']}", ""]
    return lines


def build_retrieval_report(results, k, settings):
    ok = [r for r in results if r["error"] is None]
    ans_rows = [r for r in ok if r["answerable"]]
    lines = _header(results, k, settings, "DocuMind retrieval-only results") + [
        "## Summary", "", "| Metric | Result |", "|---|---|"] + _retrieval_rows(ans_rows, k)
    lines += ["", "## Per document", "", "| Document | Answerable | Page hit | Evidence retrieved |", "|---|---|---|---|"]
    for pdf in sorted({r["pdf"] for r in ans_rows}):
        rows = [r for r in ans_rows if r["pdf"] == pdf]
        lines.append(f"| {pdf} | {len(rows)} | {rate([r['retrieval_hit'] for r in rows])} | "
                     f"{rate([r['evidence_retrieved'] for r in rows])} |")
    miss = [r for r in ans_rows if r["evidence_retrieved"] is False]
    lines += ["", f"## Questions whose answering passage was NOT retrieved ({len(miss)})", ""] + _misses(miss)
    return "\n".join(lines)


def build_report(results: list[dict], k: int, use_judge: bool, settings: dict) -> str:
    ok = [r for r in results if r["error"] is None]
    ans_rows = [r for r in ok if r["answerable"]]
    unans_rows = [r for r in ok if not r["answerable"]]
    lines = _header(results, k, settings, "DocuMind evaluation results") + [
        "## Summary", "", "| Metric | Result |", "|---|---|"] + _retrieval_rows(ans_rows, k) + [
        f"| Keyword-match accuracy (answerable questions) | {rate([r['keyword_correct'] for r in ans_rows])} |",
        f"| Refusal accuracy (unanswerable questions) | {rate([r['keyword_correct'] for r in unans_rows])} |"]
    if use_judge:
        lines.append(f"| LLM-judge accuracy (all questions) | {rate([r['judge_correct'] for r in ok])} |")
    if len(ok) < len(results):
        lines.append(f"| Requests that errored (excluded) | {len(results) - len(ok)} |")

    causes = {}
    for r in ans_rows:
        d = diagnose(r)
        if d:
            causes[d] = causes.get(d, 0) + 1
    if causes:
        lines += ["", "## Why answerable questions failed", "", "| Cause | Count |", "|---|---|"]
        lines += [f"| {c} | {n} |" for c, n in sorted(causes.items(), key=lambda x: -x[1])]

    lines += ["", "## Per document", "",
              "| Document | Questions | Page hit | Evidence retrieved | Keyword-match accuracy |", "|---|---|---|---|---|"]
    for pdf in sorted({r["pdf"] for r in ok}):
        rows = [r for r in ok if r["pdf"] == pdf]
        a = [r for r in rows if r["answerable"]]
        lines.append(f"| {pdf} | {len(rows)} | {rate([r['retrieval_hit'] for r in a])} | "
                     f"{rate([r['evidence_retrieved'] for r in a])} | {rate([r['keyword_correct'] for r in rows])} |")

    fails = [r for r in ok if r["keyword_correct"] is False or r["evidence_retrieved"] is False
             or r["retrieval_hit"] is False]
    lines += ["", f"## Failures and misses ({len(fails)})", ""]
    for r in fails:
        cause = diagnose(r) or ("Unanswerable question was not declined" if not r["answerable"]
                                else "Answer passed; retrieval metric missed (see above)")
        lines += [
            f"**{r['pdf']}** - {r['question']}",
            f"- Expected: {r['expected_answer'] or r['expected_keywords'] or '(should decline)'} "
            f"(pages {r['expected_pages'] or 'n/a'}); retrieved pages {r['retrieved_pages']}",
            f"- Got: {r['answer'][:300].strip()}",
            f"- Keyword match: {'pass' if r['keyword_correct'] else 'FAIL'} · page hit: "
            f"{'n/a' if r['retrieval_hit'] is None else ('yes' if r['retrieval_hit'] else 'NO')} · evidence retrieved: "
            f"{'n/a' if r['evidence_retrieved'] is None else ('yes' if r['evidence_retrieved'] else 'NO')}",
            f"- Cause: {cause}", ""]
    if not fails:
        lines += ["No failures.", ""]
    errs = [r for r in results if r["error"]]
    if errs:
        lines += ["## Requests that errored", ""] + [f"- {r['question']}: {r['error']}" for r in errs] + [""]
    lines += [
        "## Method and limitations", "",
        "- Keyword matching is a crude proxy: it can fail correct paraphrases and pass partly wrong answers. "
        "Read the failure list rather than trusting the percentage alone.",
        "- Questions, expected answers and evidence passages were drafted with LLM assistance and checked "
        "manually against the source PDFs.",
        f"- Small sample ({len(results)} questions, only {len(unans_rows)} unanswerable); results will shift with "
        "other documents, models and settings.", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("questions", nargs="?", default=str(DATA_DIR / "questions.json"))
    ap.add_argument("--k", type=int, default=4, help="chunks retrieved per question")
    ap.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    ap.add_argument("--overlap", type=int, default=DEFAULT_OVERLAP)
    ap.add_argument("--no-clean", action="store_true", help="skip PDF text cleaning (for before/after comparison)")
    ap.add_argument("--retrieval-only", action="store_true", help="skip Gemini; evaluate retrieval only")
    ap.add_argument("--judge", action="store_true", help="also grade answers with the LLM")
    ap.add_argument("--pause", type=float, default=1.0, help="seconds between questions")
    a = ap.parse_args()
    q_path = Path(a.questions)
    if not q_path.exists():
        raise SystemExit(f"{q_path} not found. See data/questions.example.json for the format.")
    settings = {"chunk_size": a.chunk_size, "overlap": a.overlap, "retrieval_only": a.retrieval_only,
                "clean": not a.no_clean}
    results, total = run(q_path, a.k, a.judge, a.pause, a.chunk_size, a.overlap, a.retrieval_only,
                         clean=not a.no_clean)
    if a.retrieval_only:
        tag = f"k{a.k}_chunk{a.chunk_size}_{'clean' if not a.no_clean else 'raw'}"
        report, stem = build_retrieval_report(results, a.k, settings), f"retrieval_{tag}"
    else:
        report, stem = build_report(results, a.k, a.judge, settings), "results"
    if len(results) < total:
        report = (f"> **Run stopped early after {len(results)} of {total} questions** because requests kept failing; "
                  "these numbers are not a full evaluation.\n\n") + report
    (DATA_DIR / f"{stem}.md").write_text(report, encoding="utf-8")
    (DATA_DIR / f"{stem}.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + report)


if __name__ == "__main__":
    main()