"""Domain exceptions. The API layer maps each one to an HTTP status and a stable error code."""

from typing import Any


class AppError(Exception):
    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class ValidationFailedError(AppError):
    status_code = 422
    code = "validation_failed"


class FileRejectedError(AppError):
    status_code = 422
    code = "file_rejected"


class RateLimitedError(AppError):
    status_code = 429
    code = "rate_limited"


class LLMNotConfiguredError(AppError):
    status_code = 503
    code = "llm_not_configured"


class LLMGatewayError(AppError):
    status_code = 502
    code = "llm_gateway_error"


class BudgetExceededError(AppError):
    status_code = 429
    code = "llm_budget_exceeded"


class ReportRenderError(AppError):
    status_code = 500
    code = "report_render_failed"
