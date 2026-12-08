"""User management and login."""

from datetime import UTC, datetime

from app.core.config import Settings
from app.core.errors import ConflictError, UnauthorizedError, ValidationFailedError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.repositories import UserRepository
from app.models.domain import Role, UserRecord

MIN_PASSWORD_LENGTH = 12
# Used to keep login timing similar when the username does not exist.
_DUMMY_HASH = hash_password("not-a-real-password-for-timing")


class AuthService:
    def __init__(self, users: UserRepository, settings: Settings) -> None:
        self._users = users
        self._settings = settings

    async def login(self, username: str, password: str) -> str:
        user = await self._users.get(username)
        valid = verify_password(password, user.password_hash if user else _DUMMY_HASH)
        if user is None or not valid:
            raise UnauthorizedError("Invalid username or password")
        return create_access_token(username=user.username, role=user.role, settings=self._settings)

    async def create_user(self, *, username: str, password: str, role: Role) -> UserRecord:
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationFailedError(f"password must be at least {MIN_PASSWORD_LENGTH} characters")
        if await self._users.get(username) is not None:
            raise ConflictError("user already exists")
        record = UserRecord(
            username=username,
            password_hash=hash_password(password),
            role=role,
            created_at=datetime.now(UTC),
        )
        await self._users.insert(record)
        return record
