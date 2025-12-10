"""Chat router for AI chat endpoints."""

from fastapi import APIRouter, HTTPException, status

from schemas.chat import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ErrorResponse,
    TextGenerationRequest,
    TextGenerationResponse,
)
from services.openai_service import openai_service

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


@router.post(
    "/completion",
    response_model=ChatCompletionResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def chat_completion(request: ChatCompletionRequest):
    """
    Create a chat completion using OpenAI.

    This endpoint accepts a list of messages and returns a completion response.
    """
    try:
        # Convert Pydantic models to dict format for OpenAI
        messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]

        response = await openai_service.chat_completion(
            messages=messages,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )

        return ChatCompletionResponse(**response)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate chat completion: {str(e)}",
        )


@router.post(
    "/generate",
    response_model=TextGenerationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def generate_text(request: TextGenerationRequest):
    """
    Generate text from a prompt using OpenAI.

    This is a simplified endpoint for single prompt text generation.
    """
    try:
        content = await openai_service.generate_text(
            prompt=request.prompt,
            system_prompt=request.system_prompt,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )

        return TextGenerationResponse(content=content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate text: {str(e)}",
        )

