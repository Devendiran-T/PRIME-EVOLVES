"""Centralized application exceptions."""

from typing import Any


class AppException(Exception):
    """Base application error mapped to structured HTTP responses."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        error_code: str = "APPLICATION_ERROR",
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details


class NotFoundException(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str = "Resource not found", details: Any = None) -> None:
        super().__init__(
            message,
            status_code=404,
            error_code="NOT_FOUND",
            details=details,
        )


class ValidationException(AppException):
    """Raised on domain or input validation failure."""

    def __init__(self, message: str = "Validation failed", details: Any = None) -> None:
        super().__init__(
            message,
            status_code=422,
            error_code="VALIDATION_ERROR",
            details=details,
        )


class RateLimitException(AppException):
    """Raised when a client exceeds configured rate limits."""

    def __init__(self, message: str = "Rate limit exceeded") -> None:
        super().__init__(
            message,
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
        )


class ProviderUnavailableException(AppException):
    """Raised when a market data provider is unavailable or disconnected."""

    def __init__(self, message: str = "Market provider unavailable") -> None:
        super().__init__(
            message,
            status_code=503,
            error_code="PROVIDER_UNAVAILABLE",
        )


class UnauthorizedException(AppException):
    """Raised when authentication fails or credentials/tokens are invalid."""

    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(
            message,
            status_code=401,
            error_code="UNAUTHORIZED",
        )


class ForbiddenException(AppException):
    """Raised when an authenticated user lacks permission or is restricted."""

    def __init__(self, message: str = "Access forbidden") -> None:
        super().__init__(
            message,
            status_code=403,
            error_code="FORBIDDEN",
        )


class ConflictException(AppException):
    """Raised when a unique resource already exists."""

    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(
            message,
            status_code=409,
            error_code="CONFLICT",
        )
