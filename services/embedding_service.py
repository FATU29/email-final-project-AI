"""Embedding service for generating text embeddings using OpenAI."""

import logging
from typing import List, Optional

from openai import OpenAI

from config import settings
from utils.exceptions import ConfigurationError, OpenAIAPIError

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating text embeddings using OpenAI's embedding API."""

    # Constants
    EMBEDDING_MODEL = "text-embedding-3-small"
    EMBEDDING_DIMENSIONS = 1536
    MAX_TEXT_LENGTH = 8000

    def __init__(self):
        """Initialize embedding service (client initialized lazily)."""
        self._client: Optional[OpenAI] = None

    @property
    def client(self) -> OpenAI:
        """Lazy initialization of OpenAI client."""
        if self._client is None:
            if not settings.openai_api_key:
                raise ConfigurationError(
                    "OpenAI API key is required. Set OPENAI_API_KEY or OPEN_AI_KEY environment variable."
                )
            self._client = OpenAI(api_key=settings.openai_api_key)
            logger.info("OpenAI client initialized for embeddings")
        return self._client

    def is_available(self) -> bool:
        """Check if the embedding service is configured and available."""
        return bool(settings.openai_api_key)

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text to generate embedding for

        Returns:
            List of embedding values

        Raises:
            OpenAIAPIError: If API call fails
        """
        if not text or not text.strip():
            raise OpenAIAPIError("Text cannot be empty for embedding generation")

        try:
            # Truncate if too long
            clean_text = text.strip()
            if len(clean_text) > self.MAX_TEXT_LENGTH:
                clean_text = clean_text[: self.MAX_TEXT_LENGTH]

            response = self.client.embeddings.create(
                input=clean_text,
                model=self.EMBEDDING_MODEL,
                dimensions=self.EMBEDDING_DIMENSIONS,
            )

            embedding = response.data[0].embedding
            logger.debug(f"Generated embedding with {len(embedding)} dimensions")
            return embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}", exc_info=True)
            raise OpenAIAPIError(f"Failed to generate embedding: {str(e)}")

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch.

        Args:
            texts: List of texts to generate embeddings for

        Returns:
            List of embeddings (same order as input)

        Raises:
            OpenAIAPIError: If API call fails
        """
        if not texts:
            return []

        try:
            # Clean and truncate texts
            clean_texts = []
            for text in texts:
                clean_text = text.strip() if text else ""
                if len(clean_text) > self.MAX_TEXT_LENGTH:
                    clean_text = clean_text[: self.MAX_TEXT_LENGTH]
                clean_texts.append(clean_text if clean_text else " ")

            response = self.client.embeddings.create(
                input=clean_texts,
                model=self.EMBEDDING_MODEL,
                dimensions=self.EMBEDDING_DIMENSIONS,
            )

            # Sort by index to maintain order
            sorted_data = sorted(response.data, key=lambda x: x.index)
            embeddings = [item.embedding for item in sorted_data]

            logger.debug(f"Generated {len(embeddings)} embeddings in batch")
            return embeddings

        except Exception as e:
            logger.error(f"Error generating batch embeddings: {str(e)}", exc_info=True)
            raise OpenAIAPIError(f"Failed to generate batch embeddings: {str(e)}")

    def build_email_text(self, subject: Optional[str], body: Optional[str]) -> str:
        """
        Build text for embedding from email subject and body.

        Args:
            subject: Email subject
            body: Email body or preview

        Returns:
            Combined text for embedding
        """
        parts = []
        if subject:
            parts.append(f"Subject: {subject}")
        if body:
            # Clean HTML tags
            import re
            clean_body = re.sub(r"<[^>]+>", " ", body)
            clean_body = re.sub(r"\s+", " ", clean_body).strip()
            parts.append(f"Content: {clean_body}")

        return "\n\n".join(parts) if parts else ""

    @staticmethod
    def cosine_similarity(embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embedding vectors.

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Cosine similarity score (0 to 1, higher is more similar)
        """
        if not embedding1 or not embedding2 or len(embedding1) != len(embedding2):
            return 0.0

        dot_product = sum(a * b for a, b in zip(embedding1, embedding2))
        norm1 = sum(a * a for a in embedding1) ** 0.5
        norm2 = sum(b * b for b in embedding2) ** 0.5

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)


# Global service instance
embedding_service = EmbeddingService()

