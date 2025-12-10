"""Exception handlers for FastAPI."""

import logging

from fastapi import Request, status
from fastapi.responses import JSONResponse

from utils.exceptions import AIServiceError, handle_ai_service_error

logger = logging.getLogger(__name__)


async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled exceptions."""
    # Handle custom AI service errors
    if isinstance(exc, AIServiceError):
        http_exc = handle_ai_service_error(exc)
        return JSONResponse(
            status_code=http_exc.status_code,
            content={"error": "AI Service Error", "detail": http_exc.detail},
        )

    # Log unexpected errors
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc) if request.app.debug else "An unexpected error occurred",
        },
    )

