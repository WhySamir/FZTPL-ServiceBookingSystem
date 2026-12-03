from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, DbSession
from app.core.auth_cookies import clear_auth_cookies, REFRESH_COOKIE_NAME, set_auth_cookies
from app.core.config import get_settings
from app.core.errors import AppError, UnauthorizedError, error_response
from app.schemas.common import ErrorResponse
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


@router.post("/login", response_model=UserRead, summary="Log in and set HttpOnly cookies", responses=ERRORS)
def login(response: Response, db: DbSession, form: OAuth2PasswordRequestForm = Depends()) -> UserRead:
    """`username` is the email. Authentication tokens are only returned as HttpOnly cookies."""
    user = auth_service.authenticate(db, form.username, form.password)
    pair = auth_service.issue_tokens(db, user)
    set_auth_cookies(response, pair, get_settings())
    return UserRead.model_validate(user)


@router.post(
    "/refresh",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Rotate the HttpOnly refresh cookie",
    responses=ERRORS,
)
def refresh(request: Request, db: DbSession) -> Response:
    """Rotate the refresh cookie; token values are never exposed in JSON."""
    settings = get_settings()
    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    try:
        if not raw_token:
            raise UnauthorizedError("Invalid refresh token.", code="TOKEN_INVALID")
        pair = auth_service.rotate_refresh_token(db, raw_token)
    except AppError as exc:
        response = error_response(exc.status_code, exc.code, exc.message, exc.fields)
        clear_auth_cookies(response, settings)
        return response

    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    set_auth_cookies(response, pair, settings)
    return response


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke the refresh cookie and clear auth cookies",
    responses=ERRORS,
)
def logout(request: Request, db: DbSession) -> Response:
    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw_token:
        auth_service.logout(db, raw_token)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_auth_cookies(response, get_settings())
    return response


@router.post(
    "/logout-all",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke every session of the current user",
    responses=ERRORS,
)
def logout_all(db: DbSession, current_user: CurrentUser) -> Response:
    auth_service.logout_all(db, current_user)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_auth_cookies(response, get_settings())
    return response


@router.get("/me", response_model=UserRead, summary="Current profile", responses=ERRORS)
def me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
