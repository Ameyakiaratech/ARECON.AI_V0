"""Import the approved question workbook as a draft, and optionally lock it.

Examples (run from the backend folder):
  uv run python -m scripts.seed_question_bank --file data/Tender_Report_Question_Dataset.xlsx --dry-run
  uv run python -m scripts.seed_question_bank --file data/Tender_Report_Question_Dataset.xlsx \
      --actor admin --lock
"""

import argparse
import asyncio
from collections import Counter
from pathlib import Path

from app.container import build_container
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.services.jobs import NullJobQueue
from app.services.question_bank.importer import parse_question_workbook


def _print_summary(path: Path) -> None:
    bank = parse_question_workbook(path.read_bytes())
    print(f"Parsed {len(bank.questions)} questions from {path.name}")
    for domain, count in sorted(Counter(q.domain for q in bank.questions).items()):
        print(f"  {count:4d}  {domain}")
    types = Counter(q.answer_type.value for q in bank.questions)
    print("Inferred answer types:", dict(types))


async def _import(path: Path, actor: str, lock: bool) -> None:
    settings = get_settings()
    container = build_container(settings, queue=NullJobQueue())
    try:
        await container.mongo.ensure_indexes()
        version = await container.bank.import_workbook(
            filename=path.name, data=path.read_bytes(), actor=actor
        )
        print(f"Imported draft version {version.version} ({version.question_count} questions)")
        if lock:
            locked = await container.bank.lock(version.version, actor=actor)
            print(f"Locked version {locked.version}; pattern profile stored")
    finally:
        await container.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--file", type=Path, required=True, help="Question workbook (.xlsx)")
    parser.add_argument(
        "--dry-run", action="store_true", help="Validate and summarise only; no database writes"
    )
    parser.add_argument("--actor", default="admin", help="Username recorded in the audit log")
    parser.add_argument(
        "--lock", action="store_true", help="Lock the imported draft (runs LLM pattern analysis)"
    )
    args = parser.parse_args()

    _print_summary(args.file)
    if args.dry_run:
        return
    configure_logging(get_settings().log_level)
    asyncio.run(_import(args.file, args.actor, args.lock))


if __name__ == "__main__":
    main()
