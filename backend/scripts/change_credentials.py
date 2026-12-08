"""Change a user's username and password. Both are typed at the prompt, never passed as arguments.

The role and creation date are kept. The change is recorded in the audit log.

uv run python -m scripts.change_credentials --username ameya
"""

import argparse
import asyncio
import getpass
import re
from datetime import UTC, datetime

from app.container import build_container
from app.core.config import get_settings
from app.core.security import hash_password
from app.db.repositories import UserRepository
from app.models.domain import UserRecord
from app.services.auth import MIN_PASSWORD_LENGTH
from app.services.jobs import NullJobQueue

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,64}$")


async def _change(current: str) -> None:
    container = build_container(get_settings(), queue=NullJobQueue())
    try:
        await container.mongo.ensure_indexes()
        users = UserRepository(container.mongo.db)
        collection = container.mongo.db["users"]
        existing = await users.get(current)
        if existing is None:
            raise SystemExit(f"No user named '{current}'.")

        new_username = input(f"New username [{current}]: ").strip() or current
        if not USERNAME_PATTERN.match(new_username):
            raise SystemExit("Usernames use 3 to 64 letters, digits, dots, dashes or underscores.")
        if new_username != current and await users.get(new_username) is not None:
            raise SystemExit(f"The username '{new_username}' is already in use.")

        new_password = getpass.getpass("New password (typed hidden): ")
        if len(new_password) < MIN_PASSWORD_LENGTH:
            raise SystemExit(f"The password must be at least {MIN_PASSWORD_LENGTH} characters.")
        if getpass.getpass("Repeat new password: ") != new_password:
            raise SystemExit("The two passwords do not match. Nothing was changed.")

        print(f"\nPlan: user '{current}' becomes '{new_username}' with role '{existing.role.value}'.")
        if input("Type 'yes' to apply: ").strip().lower() != "yes":
            print("Cancelled. Nothing was changed.")
            return

        record = UserRecord(
            username=new_username,
            password_hash=hash_password(new_password),
            role=existing.role,
            created_at=existing.created_at,
        )
        if new_username == current:
            await collection.replace_one(
                {"_id": current}, {"_id": new_username, **record.model_dump(mode="json")}
            )
        else:
            await users.insert(record)
            await collection.delete_one({"_id": current})

        await container.audit.record(
            "user.credentials_changed",
            actor=current,
            payload={"from": current, "to": new_username, "at": datetime.now(UTC).isoformat()},
        )
        print(f"Done. Sign in as '{new_username}' with the new password.")
    finally:
        await container.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Change a user's username and password")
    parser.add_argument("--username", required=True, help="The current username")
    args = parser.parse_args()
    asyncio.run(_change(args.username))


if __name__ == "__main__":
    main()
