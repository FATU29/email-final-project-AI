"""Custom exception classes for the AI service."""

from fastapi import HTTPException, status


class AIServiceError(Exception):
    """Base exception for AI service errors."""

    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class OpenAIAPIError(AIServiceError):
    """Exception raised when OpenAI API call fails."""

    def __init__(self, message: str):
        super().__init__(message, status_code=status.HTTP_502_BAD_GATEWAY)


class InvalidRequestError(AIServiceError):
    """Exception raised for invalid request parameters."""

    def __init__(self, message: str):
        super().__init__(message, status_code=status.HTTP_400_BAD_REQUEST)


class ConfigurationError(AIServiceError):
    """Exception raised for configuration errors."""

    def __init__(self, message: str):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


def handle_ai_service_error(exc: AIServiceError) -> HTTPException:
    """Convert AIServiceError to HTTPException."""
    return HTTPException(status_code=exc.status_code, detail=exc.message)
