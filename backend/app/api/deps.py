"""FastAPI dependencies: container access, JWT authentication and role checks."""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer

from app.container import Container
from app.core.errors import ForbiddenError
from app.core.security import CurrentUser, decode_access_token
from app.models.domain import Role

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_container(request: Request) -> Container:
    return request.app.state.container


ContainerDep = Annotated[Container, Depends(get_container)]


async def get_current_user(
    container: ContainerDep,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> CurrentUser:
    username, role = decode_access_token(token, container.settings)
    return CurrentUser(username=username, role=role)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_roles(*roles: Role) -> Callable[..., Awaitable[CurrentUser]]:
    """Admins are allowed on every endpoint; other roles must match exactly."""
    allowed = {*roles, Role.ADMIN}

    async def dependency(user: CurrentUserDep) -> CurrentUser:
        if user.role not in allowed:
            raise ForbiddenError("your role does not permit this action")
        return user

    return dependency


AnalystDep = Annotated[CurrentUser, Depends(require_roles(Role.ANALYST))]
ReviewerDep = Annotated[CurrentUser, Depends(require_roles(Role.REVIEWER))]
AnalystOrReviewerDep = Annotated[CurrentUser, Depends(require_roles(Role.ANALYST, Role.REVIEWER))]
AdminDep = Annotated[CurrentUser, Depends(require_roles())]
