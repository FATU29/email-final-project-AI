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


class ErrorResponse(BaseModel):
    """Error response schema."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Error details")

