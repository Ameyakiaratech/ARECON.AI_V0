"""Measure pre-tender extraction against correct answers for real notices.

Usage (from the project folder, with Ollama running and nomic-embed-text installed):

    uv run python -m scripts.evaluate_pretender --gold gold.json NIT.pdf Corrigendum.pdf

gold.json maps question IDs to the correct answer text, or to "not_stated" when the documents do not say:

    {"PT-B01": "12,50,00,000", "PT-E03": "not_stated"}

An answer is correct when the expected text appears in the extracted value (commas and spaces ignored,
case ignored). Reports: correct, wrong value, missed (should be found, shown not stated), and false
positives (not stated in the documents, but an answer was given). Nothing is written to the database.
"""

import argparse
import asyncio
import json
import re
import time
from pathlib import Path

from app.core.config import get_settings
from app.models.pretender import AnswerStatus
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.ingestion.parsers import ParsedPage
from app.services.pretender.extractor import answer_all
from app.services.pretender.index import build_passage_index, embed_index
from app.services.pretender.ocr import parse_pretender_document
from app.services.pretender.question_bank import seed_questions

NOT_STATED = "not_stated"


def _squash(text: str) -> str:
    return re.sub(r"[\s,]+", "", text).lower()


def _judge(expected: str, status: AnswerStatus, value: str | None) -> str:
    if expected == NOT_STATED:
        return "correct" if status == AnswerStatus.NOT_STATED else "false_positive"
    if status != AnswerStatus.FOUND:
        return "missed"
    return "correct" if _squash(expected) in _squash(value or "") else "wrong"


async def run(paths: list[Path], gold: dict[str, str]) -> None:
    settings = get_settings()
    gateway = LLMGateway(settings)
    budget = CallBudget(settings.llm_max_calls_per_job)
    started = time.perf_counter()
    parsed: list[tuple[str, list[ParsedPage]]] = []
    for path in paths:
        extension = path.suffix.lower().lstrip(".")
        parsed.append((path.name, parse_pretender_document(extension, path.read_bytes(), settings)))
    questions = seed_questions()
    index = build_passage_index(parsed)
    await embed_index(index, questions, gateway, budget)
    outcomes = answer_all(questions, index)
    elapsed = time.perf_counter() - started
    await gateway.close()

    counts = {"correct": 0, "wrong": 0, "missed": 0, "false_positive": 0}
    print(f"{'ID':8} {'result':15} expected -> got")
    for question in questions:
        if question.id not in gold:
            continue
        outcome = outcomes[question.id]
        verdict = _judge(gold[question.id], outcome.status, outcome.value)
        counts[verdict] += 1
        got = outcome.value if outcome.status == AnswerStatus.FOUND else "(not stated)"
        print(f"{question.id:8} {verdict:15} {gold[question.id]} -> {str(got)[:80]}")
    judged = sum(counts.values())
    print()
    print(
        f"questions judged: {judged}   correct: {counts['correct']}   wrong: {counts['wrong']}   "
        f"missed: {counts['missed']}   false positives: {counts['false_positive']}"
    )
    if judged:
        print(f"accuracy: {counts['correct'] / judged:.0%}")
    print(f"ranking: {'semantic (nomic)' if index.ranked else 'keyword only (embedding model unavailable)'}")
    print(f"time: {elapsed:.1f}s for {len(paths)} document(s), {len(index.sentences)} sentences")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("documents", nargs="+", type=Path)
    parser.add_argument(
        "--gold", type=Path, required=True, help="JSON file mapping question IDs to expected answers"
    )
    args = parser.parse_args()
    gold = json.loads(args.gold.read_text(encoding="utf-8"))
    asyncio.run(run(args.documents, gold))


if __name__ == "__main__":
    main()
