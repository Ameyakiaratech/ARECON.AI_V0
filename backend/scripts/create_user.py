"""Create a user (analyst, reviewer or admin). The password is prompted for, never passed as an argument.

uv run python -m scripts.create_user --username admin --role admin
"""

import argparse
import asyncio
import getpass

from app.container import build_container
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.models.domain import Role
from app.services.jobs import NullJobQueue


async def _create(username: str, role: Role, password: str) -> None:
    container = build_container(get_settings(), queue=NullJobQueue())
    try:
        await container.mongo.ensure_indexes()
        user = await container.auth.create_user(username=username, password=password, role=role)
        print(f"Created user '{user.username}' with role '{user.role.value}'")
    finally:
        await container.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an application user")
    parser.add_argument("--username", required=True)
    parser.add_argument("--role", required=True, choices=[r.value for r in Role])
    args = parser.parse_args()
    password = getpass.getpass("Password (min 12 characters): ")
    configure_logging(get_settings().log_level)
    asyncio.run(_create(args.username, Role(args.role), password))


if __name__ == "__main__":
    main()
