"""OpenAI service for AI operations."""

import logging
from typing import List, Optional

from openai import OpenAI

from config import settings
from utils.exceptions import ConfigurationError, OpenAIAPIError

logger = logging.getLogger(__name__)


class OpenAIService:
    """Service for interacting with OpenAI API."""

    def __init__(self):
        """Initialize OpenAI service (client initialized lazgitily)."""
        self._client = None
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens
        self.temperature = settings.openai_temperature

    @property
    def client(self):
        """Lazy initialization of OpenAI client."""
        if self._client is None:
            if not settings.openai_api_key:
                raise ConfigurationError(
                    "OpenAI API key is required. Set OPENAI_API_KEY or OPEN_AI_KEY environment variable."
                )
            self._client = OpenAI(api_key=settings.openai_api_key)
            logger.info("OpenAI client initialized")
        return self._client

    async def chat_completion(
        self,
        messages: List[dict],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict:
        """
        Create a chat completion using OpenAI API.

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            model: Optional model override (defaults to settings)
            temperature: Optional temperature override (defaults to settings)
            max_tokens: Optional max_tokens override (defaults to settings)

        Returns:
            Dictionary containing the completion response

        Raises:
            Exception: If API call fails
        """
        try:
            logger.debug(
                f"Creating chat completion with model={model or self.model}, "
                f"temperature={temperature if temperature is not None else self.temperature}"
            )
            response = self.client.chat.completions.create(
                model=model or self.model,
                messages=messages,
                temperature=temperature if temperature is not None else self.temperature,
                max_tokens=max_tokens or self.max_tokens,
            )

            logger.debug(
                f"Chat completion successful. Tokens used: {response.usage.total_tokens}"
            )

            return {
                "id": response.id,
                "model": response.model,
                "choices": [
                    {
                        "index": choice.index,
                        "message": {
                            "role": choice.message.role,
                            "content": choice.message.content,
                        },
                        "finish_reason": choice.finish_reason,
                    }
                    for choice in response.choices
                ],
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
            }
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}", exc_info=True)
            raise OpenAIAPIError(f"OpenAI API error: {str(e)}")

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate text from a prompt using OpenAI API.

        Args:
            prompt: User prompt text
            system_prompt: Optional system prompt
            model: Optional model override
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override

        Returns:
            Generated text content
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self.chat_completion(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return response["choices"][0]["message"]["content"]


# Global service instance (will be created when first accessed)
# The service can be created even without API key, but will fail when used
openai_service = OpenAIService()

