"""Score a tender's answers against a gold CSV (columns: question_id, expected).

uv run python -m scripts.evaluate --tender-id <id> --gold gold_answers.csv
"""

import argparse
import asyncio
import csv
from pathlib import Path

from app.container import build_container
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.services.evaluation import GoldAnswer, evaluate
from app.services.jobs import NullJobQueue


def load_gold(path: Path) -> list[GoldAnswer]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not {"question_id", "expected"}.issubset(reader.fieldnames):
            raise SystemExit("gold CSV must have columns: question_id, expected")
        return [GoldAnswer(row["question_id"].strip(), row["expected"].strip()) for row in reader]


async def _run(tender_id: str, gold_path: Path) -> None:
    container = build_container(get_settings(), queue=NullJobQueue())
    try:
        answers = await container.review.list_answers(tender_id)
        report = evaluate(answers, load_gold(gold_path))
    finally:
        await container.close()

    print(f"Questions scored: {report.total}")
    print(f"Correct:          {report.correct} ({report.accuracy:.1%})")
    print(f"Not found:        {report.not_found} ({report.not_found_rate:.1%})")
    print(f"Missing:          {report.missing}")
    for mismatch in report.mismatches[:50]:
        print(f"  {mismatch['question_id']}: {mismatch['reason']}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--tender-id", required=True)
    parser.add_argument("--gold", type=Path, required=True)
    args = parser.parse_args()
    configure_logging(get_settings().log_level)
    asyncio.run(_run(args.tender_id, args.gold))


if __name__ == "__main__":
    main()
