"""Custom exception handlers."""

from fastapi import Request, status
from fastapi.responses import JSONResponse


async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled exceptions."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc) if request.app.debug else "An unexpected error occurred",
        },
    )

