from typing import Any

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Unified application error mapped to API error envelope."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


class ValidationAppError(AppError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            "VALIDATION_ERROR",
            message,
            status_code=422,
            details=details,
        )


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__("NOT_FOUND", message, status_code=404)


class LlmUnavailableError(AppError):
    def __init__(self, message: str = "LLM provider unreachable") -> None:
        super().__init__("LLM_UNAVAILABLE", message, status_code=503)


class AiParseFailedError(AppError):
    def __init__(self, message: str = "Failed to parse structured output") -> None:
        super().__init__("AI_PARSE_FAILED", message, status_code=422)


class ZeroBasedUnbalancedError(AppError):
    def __init__(self, message: str, *, delta: float) -> None:
        super().__init__(
            "ZERO_BASED_UNBALANCED",
            message,
            status_code=422,
            details={"delta": delta},
        )


class SpendRejectedError(AppError):
    def __init__(self, message: str = "Spend rejected by budget approval") -> None:
        super().__init__("SPEND_REJECTED", message, status_code=400)


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Unauthorized") -> None:
        super().__init__("UNAUTHORIZED", message, status_code=401)


class DemoDisabledError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "DEMO_DISABLED",
            "Demo APIs are disabled",
            status_code=403,
        )


def error_body(code: str, message: str, details: dict[str, Any] | None = None) -> dict:
    err: dict[str, Any] = {"code": code, "message": message}
    if details:
        err["details"] = details
    return {"ok": False, "data": None, "error": err}


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(exc.code, exc.message, exc.details or None),
    )


async def http_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(
                str(detail["code"]),
                str(detail.get("message", "Error")),
                detail.get("details"),
            ),
        )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body("HTTP_ERROR", str(detail)),
    )
