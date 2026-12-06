"""Shared API response and error schemas."""

from typing import Any

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Standardized API error payload."""

    error_code: str
    message: str
    request_id: str | None = None
    details: Any = None
