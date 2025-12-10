"""Email router for email-related AI endpoints."""

from fastapi import APIRouter, HTTPException, status

from schemas.email import (
    BatchSummarizationRequest,
    BatchSummarizationResponse,
    EmailSummarizationRequest,
    EmailSummarizationResponse,
    ErrorResponse,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from services.email_service import email_service
from utils.exceptions import (
    AIServiceError,
    ConfigurationError,
    InvalidRequestError,
    OpenAIAPIError,
    handle_ai_service_error,
)

router = APIRouter(prefix="/api/v1/email", tags=["email"])


@router.post(
    "/summarize",
    response_model=EmailSummarizationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def summarize_email(request: EmailSummarizationRequest):
    """
    Generate a concise summary of an email using OpenAI.

    This endpoint takes email content and returns a brief, actionable summary
    optimized for Kanban card display.
    """
    try:
        return await email_service.summarize_email(request)
    except AIServiceError as e:
        raise handle_ai_service_error(e)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )


@router.post(
    "/summarize/batch",
    response_model=BatchSummarizationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def summarize_emails_batch(request: BatchSummarizationRequest):
    """
    Generate summaries for multiple emails in batch.

    This endpoint processes multiple emails concurrently for better performance.
    Useful for populating Kanban boards with summaries.
    """
    try:
        return await email_service.summarize_emails_batch(request)
    except AIServiceError as e:
        raise handle_ai_service_error(e)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )


@router.post(
    "/search/semantic",
    response_model=SemanticSearchResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def semantic_search(request: SemanticSearchRequest):
    """
    Perform semantic search to find relevant emails based on a query.

    This endpoint uses AI to understand the intent behind the search query
    and find emails that are semantically relevant, not just keyword matches.
    """
    try:
        return await email_service.semantic_search(request)
    except AIServiceError as e:
        raise handle_ai_service_error(e)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )

