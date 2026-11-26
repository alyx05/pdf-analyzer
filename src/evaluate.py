"""Evaluate retrieval + answer quality against questions with known answers.

Run from the project root:
    python src/evaluate.py data/your_test.pdf
    python src/evaluate.py data/your_test.pdf data/questions.json

Metrics:
  - Retrieval hit: was the expected page among the retrieved chunks?
  - Answer correct: does the answer contain all expected keywords?
Results are written to data/results.md
"""
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

import llm
from pdf_utils import chunk_pages, extract_pages
from retrieval import VectorIndex

load_dotenv()
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def main(pdf_path: str, q_path: str = str(DATA_DIR / "questions.json"), k: int = 4):
    pages = extract_pages(Path(pdf_path).read_bytes())
    index = VectorIndex(chunk_pages(pages))
    client = llm.get_client()
    cases = json.loads(Path(q_path).read_text(encoding="utf-8"))

    rows, hit, correct = [], 0, 0
    for c in cases:
        ans, hits = llm.answer(client, index, c["question"], k)
        got_page = c.get("expected_page") in {ch.page for ch, _ in hits}
        got_ans = all(kw.lower() in ans.lower() for kw in c["expected_keywords"])
        hit += got_page
        correct += got_ans
        rows.append(f"| {c['question'][:60]} | {'✅' if got_page else '❌'} | {'✅' if got_ans else '❌'} |")

    n = len(cases)
    report = (
        f"# Evaluation results\n\nDocument: `{pdf_path}` · {n} questions · top-{k} retrieval\n\n"
        f"- Retrieval hit rate: **{hit}/{n}** ({hit / n:.0%})\n"
        f"- Answer accuracy: **{correct}/{n}** ({correct / n:.0%})\n\n"
        "| Question | Retrieval hit | Answer correct |\n|---|---|---|\n" + "\n".join(rows) + "\n"
    )
    (DATA_DIR / "results.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main(*sys.argv[1:3])