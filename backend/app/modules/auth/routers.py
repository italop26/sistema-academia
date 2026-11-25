import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.security import HTTPAuthorizationCredentials

from app.core.config import get_settings
from app.core.dependencies import BusinessSession
from app.core.errors import ApplicationError
from app.modules.auth.dependencies import CurrentUser, bearer, get_auth_service, require_admin
from app.modules.auth.schemas import BootstrapRequest, LoginRequest, TokenResponse
from app.modules.auth.services import AuthService
from app.modules.users.models import User
from app.modules.users.repositories import UserRepository
from app.modules.users.schemas import UserPublic
from app.modules.users.services import UserService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/setup")
def setup_status(session: BusinessSession):
    return {
        "available": bool(get_settings().bootstrap_token)
        and not UserRepository(session).has_admin()
    }


@router.post("/setup", response_model=UserPublic, status_code=201)
def setup(data: BootstrapRequest, session: BusinessSession):
    expected = get_settings().bootstrap_token
    if not expected or not secrets.compare_digest(
        data.setup_code.get_secret_value().encode(), expected.get_secret_value().encode()
    ):
        raise ApplicationError(
            "setup_denied", "Código de configuração inválido ou indisponível.", 403
        )
    return UserService(UserRepository(session)).bootstrap_admin(data)


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    return service.login(data)


@router.get("/me", response_model=UserPublic)
def me(user: CurrentUser) -> UserPublic:
    return UserPublic.model_validate(user)


@router.get("/admin", response_model=UserPublic)
def admin(user: Annotated[User, Depends(require_admin)]) -> UserPublic:
    return UserPublic.model_validate(user)


@router.post("/logout", status_code=204)
def logout(
    user: CurrentUser,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> Response:
    service.logout(credentials.credentials)
    return Response(status_code=204)
