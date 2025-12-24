"""Email-related schemas for summarization and semantic search."""

from typing import List, Optional

from pydantic import BaseModel, Field


class EmailSummarizationRequest(BaseModel):
    """Request schema for email summarization."""

    subject: str = Field(..., description="Email subject")
    from_email: str = Field(..., description="Sender email address")
    body: str = Field(..., description="Email body content")
    max_length: Optional[int] = Field(None, ge=50, le=2000, description="Maximum summary length in characters. If not provided, no truncation is applied.")


class EmailSummarizationResponse(BaseModel):
    """Response schema for email summarization."""

    summary: str = Field(..., description="Generated email summary")


class EmailItem(BaseModel):
    """Email item for batch operations."""

    email_id: str = Field(..., description="Unique email identifier")
    subject: str = Field(..., description="Email subject")
    from_email: str = Field(..., description="Sender email address")
    body: str = Field(..., description="Email body content")


class BatchSummarizationRequest(BaseModel):
    """Request schema for batch email summarization."""

    emails: List[EmailItem] = Field(..., description="List of emails to summarize")
    max_length: Optional[int] = Field(None, ge=50, le=2000, description="Maximum summary length in characters. If not provided, no truncation is applied.")


class BatchSummarizationResponse(BaseModel):
    """Response schema for batch email summarization."""

    summaries: List[dict] = Field(
        ...,
        description="List of summaries with email_id and summary",
        json_schema_extra={"example": [{"email_id": "123", "summary": "Summary text"}]},
    )


class SemanticSearchRequest(BaseModel):
    """Request schema for semantic email search."""

    query: str = Field(..., description="Search query to find relevant emails")
    emails: List[EmailItem] = Field(..., description="List of emails to search through")
    top_k: int = Field(5, ge=1, le=20, description="Number of top results to return")


class SemanticSearchResponse(BaseModel):
    """Response schema for semantic email search."""

    results: List[dict] = Field(
        ...,
        description="List of relevant emails with email_id, relevance_score, and reason",
        json_schema_extra={
            "example": [
                {
                    "email_id": "123",
                    "relevance_score": 0.95,
                    "reason": "This email matches because...",
                }
            ]
        },
    )


# ==================== Embedding-based Semantic Search Schemas ====================


class EmailForEmbedding(BaseModel):
    """Email item for embedding generation."""

    email_id: str = Field(..., description="Unique email identifier")
    subject: Optional[str] = Field(None, description="Email subject")
    body: Optional[str] = Field(None, description="Email body or preview content")
    from_email: Optional[str] = Field(None, description="Sender email address")
    from_name: Optional[str] = Field(None, description="Sender name")
    embedding: Optional[List[float]] = Field(None, description="Pre-computed embedding if available")


class GenerateEmbeddingRequest(BaseModel):
    """Request schema for generating embedding for a single email."""

    subject: Optional[str] = Field(None, description="Email subject")
    body: Optional[str] = Field(None, description="Email body or preview content")


class GenerateEmbeddingResponse(BaseModel):
    """Response schema for embedding generation."""

    embedding: List[float] = Field(..., description="Generated embedding vector")
    dimensions: int = Field(..., description="Number of dimensions in the embedding")


class BatchEmbeddingRequest(BaseModel):
    """Request schema for batch embedding generation."""

    emails: List[EmailForEmbedding] = Field(..., description="List of emails to generate embeddings for")


class BatchEmbeddingResponse(BaseModel):
    """Response schema for batch embedding generation."""

    embeddings: List[dict] = Field(
        ...,
        description="List of embeddings with email_id and embedding vector",
        json_schema_extra={"example": [{"email_id": "123", "embedding": [0.1, 0.2, ...]}]},
    )


class EmbeddingSearchRequest(BaseModel):
    """Request schema for embedding-based semantic search."""

    query: str = Field(..., description="Search query to find relevant emails")
    emails: List[EmailForEmbedding] = Field(..., description="List of emails with their embeddings")
    top_k: int = Field(10, ge=1, le=100, description="Number of top results to return")
    min_score: float = Field(0.3, ge=0.0, le=1.0, description="Minimum similarity score threshold")


class EmbeddingSearchResultItem(BaseModel):
    """Individual search result item for embedding-based search."""

    email_id: str = Field(..., description="Email identifier")
    similarity_score: float = Field(..., description="Cosine similarity score (0.0 to 1.0)")


class EmbeddingSearchResponse(BaseModel):
    """Response schema for embedding-based semantic search."""

    query: str = Field(..., description="Original search query")
    results: List[EmbeddingSearchResultItem] = Field(..., description="List of relevant emails ranked by similarity")
    total_results: int = Field(..., description="Total number of results returned")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")


class ErrorResponse(BaseModel):
    """Error response schema."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Error details")

