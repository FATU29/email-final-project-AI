"""Email router for email-related AI endpoints."""

from fastapi import APIRouter, HTTPException, status

from schemas.email import (
    BatchEmbeddingRequest,
    BatchEmbeddingResponse,
    BatchSummarizationRequest,
    BatchSummarizationResponse,
    EmbeddingSearchRequest,
    EmbeddingSearchResponse,
    EmailSummarizationRequest,
    EmailSummarizationResponse,
    ErrorResponse,
    GenerateEmbeddingRequest,
    GenerateEmbeddingResponse,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from services.email_service import email_service
from services.embedding_service import embedding_service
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


# ==================== Embedding-based Semantic Search Endpoints ====================


@router.get("/embedding/status")
async def embedding_status():
    """
    Check if embedding service is available (OpenAI API configured).
    """
    available = embedding_service.is_available()
    return {
        "available": available,
        "message": "Embedding service is available" if available else "OpenAI API key not configured",
    }


@router.post(
    "/embedding/generate",
    response_model=GenerateEmbeddingResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def generate_embedding(request: GenerateEmbeddingRequest):
    """
    Generate embedding for a single email.

    This endpoint generates a vector embedding for the provided email content
    using OpenAI's text-embedding-3-small model.
    """
    try:
        return await email_service.generate_embedding(request)
    except AIServiceError as e:
        raise handle_ai_service_error(e)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )


@router.post(
    "/embedding/generate/batch",
    response_model=BatchEmbeddingResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def generate_embeddings_batch(request: BatchEmbeddingRequest):
    """
    Generate embeddings for multiple emails in batch.

    This endpoint processes multiple emails and generates embeddings for each.
    More efficient than calling the single endpoint multiple times.
    """
    try:
        return await email_service.generate_embeddings_batch(request)
    except AIServiceError as e:
        raise handle_ai_service_error(e)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )


@router.post(
    "/search/embedding",
    response_model=EmbeddingSearchResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def embedding_search(request: EmbeddingSearchRequest):
    """
    Perform embedding-based semantic search.

    This endpoint uses vector embeddings to find semantically similar emails.
    It converts the query to an embedding and compares it with email embeddings
    using cosine similarity.

    Emails can include pre-computed embeddings, or embeddings will be generated
    on-the-fly if not provided.

    Example: Searching for "money" will find emails about "invoice", "price", "salary"
    even if the word "money" doesn't appear in them.
    """
    try:
        return await email_service.embedding_search(request)
    except AIServiceError as e:
        raise handle_ai_service_error(e)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )

