from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import AdminDep, ContainerDep
from app.api.schemas import CreateUserRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    container: ContainerDep,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> TokenResponse:
    client = request.client.host if request.client else "unknown"
    container.login_limiter.check(client)
    token = await container.auth.login(form.username, form.password)
    return TokenResponse(access_token=token)


@router.post("/users", response_model=UserResponse, status_code=201)
async def create_user(body: CreateUserRequest, _admin: AdminDep, container: ContainerDep) -> UserResponse:
    user = await container.auth.create_user(username=body.username, password=body.password, role=body.role)
    return UserResponse(username=user.username, role=user.role)
