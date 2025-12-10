"""Chat-related schemas for request/response validation."""

from typing import List, Optional

from pydantic import BaseModel, Field


class Message(BaseModel):
    """Chat message model."""

    role: str = Field(..., description="Message role: 'system', 'user', or 'assistant'")
    content: str = Field(..., description="Message content")


class ChatCompletionRequest(BaseModel):
    """Request schema for chat completion."""

    messages: List[Message] = Field(..., description="List of chat messages")
    model: Optional[str] = Field(None, description="Model to use (optional)")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Sampling temperature")
    max_tokens: Optional[int] = Field(None, gt=0, description="Maximum tokens to generate")


class ChatCompletionResponse(BaseModel):
    """Response schema for chat completion."""

    id: str
    model: str
    choices: List[dict]
    usage: dict


class TextGenerationRequest(BaseModel):
    """Request schema for simple text generation."""

    prompt: str = Field(..., description="User prompt")
    system_prompt: Optional[str] = Field(None, description="Optional system prompt")
    model: Optional[str] = Field(None, description="Model to use (optional)")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Sampling temperature")
    max_tokens: Optional[int] = Field(None, gt=0, description="Maximum tokens to generate")


class TextGenerationResponse(BaseModel):
    """Response schema for text generation."""

    content: str = Field(..., description="Generated text")


class ErrorResponse(BaseModel):
    """Error response schema."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Error details")

