from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, DbSession
from app.schemas.common import ErrorResponse
from app.schemas.token import RefreshRequest, TokenPair
from app.schemas.user import UserRead, UserRegister
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])

ERRORS = {
    401: {"model": ErrorResponse, "description": "Invalid credentials or token"},
    403: {"model": ErrorResponse, "description": "Account deactivated"},
    409: {"model": ErrorResponse, "description": "Email already registered"},
    422: {"model": ErrorResponse, "description": "Validation error"},
}


@router.post(
    "/register",
    response_model=UserRead,
    status_code=201,
    summary="Register a customer account",
    responses=ERRORS,
)
def register(payload: UserRegister, db: DbSession) -> UserRead:
    """Registration always creates a CUSTOMER; a `role` in the body is ignored."""
    return UserRead.model_validate(auth_service.register(db, payload))


@router.post("/login", response_model=TokenPair, summary="Log in (form-encoded)", responses=ERRORS)
def login(db: DbSession, form: OAuth2PasswordRequestForm = Depends()) -> TokenPair:
    """`username` is the email. Returns a short-lived access token and a refresh token."""
    user = auth_service.authenticate(db, form.username, form.password)
    return auth_service.issue_tokens(db, user)


@router.post(
    "/refresh",
    response_model=TokenPair,
    summary="Exchange a refresh token for a new pair",
    responses=ERRORS,
)
def refresh(payload: RefreshRequest, db: DbSession) -> TokenPair:
    """Rotates the refresh token: the submitted token is revoked immediately."""
    return auth_service.rotate_refresh_token(db, payload.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke one refresh token (idempotent)",
    responses=ERRORS,
)
def logout(payload: RefreshRequest, db: DbSession) -> Response:
    auth_service.logout(db, payload.refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/logout-all",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke every session of the current user",
    responses=ERRORS,
)
def logout_all(db: DbSession, current_user: CurrentUser) -> Response:
    auth_service.logout_all(db, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserRead, summary="Current profile", responses=ERRORS)
def me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
