from __future__ import annotations

from pydantic import BaseModel, Field


class TokenPair(BaseModel):
    """Access token for the API; refresh token to obtain the next pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # access token lifetime, seconds
    refresh_expires_in: int  # refresh token lifetime, seconds


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=512)
