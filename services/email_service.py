"""Email service for AI-powered email operations."""

import asyncio
import json
import re
import time
from typing import List

from schemas.email import (
    BatchEmbeddingRequest,
    BatchEmbeddingResponse,
    BatchSummarizationRequest,
    BatchSummarizationResponse,
    EmailForEmbedding,
    EmailItem,
    EmailSummarizationRequest,
    EmailSummarizationResponse,
    EmbeddingSearchRequest,
    EmbeddingSearchResponse,
    EmbeddingSearchResultItem,
    GenerateEmbeddingRequest,
    GenerateEmbeddingResponse,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from services.embedding_service import embedding_service
from services.openai_service import openai_service
from utils.email_processing import (
    calculate_max_tokens,
    clean_email_body,
    truncate_text,
)
from utils.exceptions import InvalidRequestError, OpenAIAPIError
from utils.prompts import (
    EMAIL_SUMMARY_SYSTEM_PROMPT,
    SEMANTIC_SEARCH_SYSTEM_PROMPT,
    build_email_summary_prompt,
    build_semantic_search_prompt,
)


class EmailService:
    """Service for email-related AI operations."""

    # Constants
    MAX_EMAIL_BODY_LENGTH = 10000
    MAX_SEARCH_CONTEXT_LENGTH = 2000
    MAX_CONCURRENT_REQUESTS = 10
    SUMMARY_TEMPERATURE = 0.3
    SEARCH_TEMPERATURE = 0.2
    MIN_RELEVANCE_SCORE = 0.3

    async def summarize_email(
        self, request: EmailSummarizationRequest
    ) -> EmailSummarizationResponse:
        """
        Generate a summary for a single email.

        Args:
            request: Email summarization request

        Returns:
            Email summarization response with generated summary

        Raises:
            OpenAIAPIError: If OpenAI API call fails
        """
        try:
            # Clean and truncate email body
            clean_body = clean_email_body(request.body, max_length=self.MAX_EMAIL_BODY_LENGTH)

            # Build prompt
            prompt = build_email_summary_prompt(
                subject=request.subject,
                from_email=request.from_email,
                body=clean_body,
            )

            # Calculate max tokens
            max_tokens = calculate_max_tokens(request.max_length)

            # Generate summary
            summary = await openai_service.generate_text(
                prompt=prompt,
                system_prompt=EMAIL_SUMMARY_SYSTEM_PROMPT,
                temperature=self.SUMMARY_TEMPERATURE,
                max_tokens=max_tokens,
            )

            # Truncate if needed
            summary = truncate_text(summary.strip(), request.max_length)

            return EmailSummarizationResponse(summary=summary)
        except Exception as e:
            if isinstance(e, OpenAIAPIError):
                raise
            raise OpenAIAPIError(f"Failed to generate email summary: {str(e)}")

    async def summarize_emails_batch(
        self, request: BatchSummarizationRequest
    ) -> BatchSummarizationResponse:
        """
        Generate summaries for multiple emails concurrently.

        Args:
            request: Batch summarization request

        Returns:
            Batch summarization response with summaries for all emails

        Raises:
            InvalidRequestError: If request is invalid
            OpenAIAPIError: If OpenAI API call fails
        """
        if not request.emails:
            raise InvalidRequestError("At least one email is required")

        # Process emails concurrently with rate limiting
        semaphore = asyncio.Semaphore(self.MAX_CONCURRENT_REQUESTS)

        async def summarize_single(email: EmailItem) -> dict:
            """Summarize a single email."""
            async with semaphore:
                try:
                    # Clean email body
                    clean_body = clean_email_body(
                        email.body, max_length=self.MAX_EMAIL_BODY_LENGTH
                    )

                    # Build prompt
                    prompt = build_email_summary_prompt(
                        subject=email.subject,
                        from_email=email.from_email,
                        body=clean_body,
                    )

                    # Calculate max tokens
                    max_tokens = calculate_max_tokens(request.max_length)

                    # Generate summary
                    summary = await openai_service.generate_text(
                        prompt=prompt,
                        system_prompt=EMAIL_SUMMARY_SYSTEM_PROMPT,
                        temperature=self.SUMMARY_TEMPERATURE,
                        max_tokens=max_tokens,
                    )

                    # Truncate if needed
                    summary = truncate_text(summary.strip(), request.max_length)

                    return {
                        "email_id": email.email_id,
                        "summary": summary,
                    }
                except Exception as e:
                    # Return error for this email but continue with others
                    return {
                        "email_id": email.email_id,
                        "summary": f"Error generating summary: {str(e)}",
                    }

        # Process all emails concurrently
        tasks = [summarize_single(email) for email in request.emails]
        results = await asyncio.gather(*tasks)

        return BatchSummarizationResponse(summaries=results)

    async def semantic_search(
        self, request: SemanticSearchRequest
    ) -> SemanticSearchResponse:
        """
        Perform semantic search to find relevant emails.

        Args:
            request: Semantic search request

        Returns:
            Semantic search response with relevant emails

        Raises:
            InvalidRequestError: If request is invalid
            OpenAIAPIError: If OpenAI API call fails
        """
        if not request.emails:
            raise InvalidRequestError("At least one email is required for search")

        if not request.query or not request.query.strip():
            raise InvalidRequestError("Search query cannot be empty")

        try:
            # Build context with all emails
            emails_context = []
            for email in request.emails:
                clean_body = clean_email_body(
                    email.body, max_length=self.MAX_SEARCH_CONTEXT_LENGTH
                )
                emails_context.append(
                    f"Email ID: {email.email_id}\n"
                    f"Subject: {email.subject or '(No Subject)'}\n"
                    f"From: {email.from_email or 'Unknown'}\n"
                    f"Content: {clean_body}\n"
                )

            # Build search prompt
            search_prompt = build_semantic_search_prompt(
                query=request.query,
                emails_context=emails_context,
                top_k=request.top_k,
            )

            # Generate search results
            response_text = await openai_service.generate_text(
                prompt=search_prompt,
                system_prompt=SEMANTIC_SEARCH_SYSTEM_PROMPT,
                temperature=self.SEARCH_TEMPERATURE,
                max_tokens=2000,  # Allow enough tokens for multiple results
            )

            # Parse JSON response
            results = self._parse_search_results(response_text, request.top_k)

            return SemanticSearchResponse(results=results)
        except json.JSONDecodeError as e:
            raise OpenAIAPIError(f"Failed to parse search results: {str(e)}")
        except Exception as e:
            if isinstance(e, (InvalidRequestError, OpenAIAPIError)):
                raise
            raise OpenAIAPIError(f"Failed to perform semantic search: {str(e)}")

    def _parse_search_results(self, response_text: str, top_k: int) -> List[dict]:
        """
        Parse JSON search results from AI response.

        Args:
            response_text: Raw response text from AI
            top_k: Maximum number of results to return

        Returns:
            List of formatted search results
        """
        # Extract JSON from response (handle cases where LLM adds extra text)
        json_match = re.search(r"\[.*\]", response_text, re.DOTALL)
        if json_match:
            results = json.loads(json_match.group())
        else:
            # Try parsing the whole response
            results = json.loads(response_text)

        # Validate and format results
        formatted_results = []
        for result in results[:top_k]:
            if isinstance(result, dict) and "email_id" in result:
                relevance_score = float(result.get("relevance_score", 0.0))
                # Only include results above minimum relevance threshold
                if relevance_score >= self.MIN_RELEVANCE_SCORE:
                    formatted_results.append(
                        {
                            "email_id": result["email_id"],
                            "relevance_score": relevance_score,
                            "reason": result.get("reason", "Relevant to search query"),
                        }
                    )

        # Sort by relevance score descending
        formatted_results.sort(key=lambda x: x["relevance_score"], reverse=True)

        return formatted_results

    # ==================== Embedding-based Semantic Search Methods ====================

    async def generate_embedding(
        self, request: GenerateEmbeddingRequest
    ) -> GenerateEmbeddingResponse:
        """
        Generate embedding for a single email.

        Args:
            request: Embedding generation request

        Returns:
            Embedding generation response with vector

        Raises:
            OpenAIAPIError: If embedding generation fails
        """
        try:
            text = embedding_service.build_email_text(request.subject, request.body)
            if not text:
                raise InvalidRequestError("Either subject or body must be provided")

            embedding = embedding_service.generate_embedding(text)
            return GenerateEmbeddingResponse(
                embedding=embedding,
                dimensions=len(embedding),
            )
        except Exception as e:
            if isinstance(e, (InvalidRequestError, OpenAIAPIError)):
                raise
            raise OpenAIAPIError(f"Failed to generate embedding: {str(e)}")

    async def generate_embeddings_batch(
        self, request: BatchEmbeddingRequest
    ) -> BatchEmbeddingResponse:
        """
        Generate embeddings for multiple emails in batch.

        Args:
            request: Batch embedding request

        Returns:
            Batch embedding response with embeddings for all emails

        Raises:
            InvalidRequestError: If request is invalid
            OpenAIAPIError: If embedding generation fails
        """
        if not request.emails:
            raise InvalidRequestError("At least one email is required")

        try:
            # Build texts for all emails
            texts = []
            email_ids = []
            for email in request.emails:
                text = embedding_service.build_email_text(email.subject, email.body)
                texts.append(text if text else " ")
                email_ids.append(email.email_id)

            # Generate embeddings in batch
            embeddings = embedding_service.generate_embeddings_batch(texts)

            # Build response
            results = []
            for email_id, emb in zip(email_ids, embeddings):
                results.append({
                    "email_id": email_id,
                    "embedding": emb,
                })

            return BatchEmbeddingResponse(embeddings=results)

        except Exception as e:
            if isinstance(e, (InvalidRequestError, OpenAIAPIError)):
                raise
            raise OpenAIAPIError(f"Failed to generate batch embeddings: {str(e)}")

    async def embedding_search(
        self, request: EmbeddingSearchRequest
    ) -> EmbeddingSearchResponse:
        """
        Perform embedding-based semantic search.

        This method uses pre-computed embeddings when available,
        and generates embeddings on-the-fly for emails without them.

        Args:
            request: Embedding search request

        Returns:
            Embedding search response with ranked results

        Raises:
            InvalidRequestError: If request is invalid
            OpenAIAPIError: If search fails
        """
        import logging
        logger = logging.getLogger(__name__)

        start_time = time.time()

        if not request.emails:
            raise InvalidRequestError("At least one email is required for search")

        if not request.query or not request.query.strip():
            raise InvalidRequestError("Search query cannot be empty")

        try:
            # Generate embedding for the query
            query_embedding = embedding_service.generate_embedding(request.query.strip())
            logger.info(f"🔍 Query: '{request.query}' | Query embedding length: {len(query_embedding)}")

            # Process emails and calculate similarity scores
            scored_results = []
            emails_with_embedding = 0
            emails_without_embedding = 0
            all_scores = []

            for email in request.emails:
                email_embedding = email.embedding

                # Generate embedding if not provided
                if not email_embedding:
                    emails_without_embedding += 1
                    text = embedding_service.build_email_text(email.subject, email.body)
                    if text:
                        try:
                            email_embedding = embedding_service.generate_embedding(text)
                        except Exception:
                            continue  # Skip emails that fail embedding generation
                else:
                    emails_with_embedding += 1

                if email_embedding:
                    score = embedding_service.cosine_similarity(query_embedding, email_embedding)
                    all_scores.append((email.email_id, email.subject, score))
                    if score >= request.min_score:
                        scored_results.append(
                            EmbeddingSearchResultItem(
                                email_id=email.email_id,
                                similarity_score=round(score, 4),
                            )
                        )

            # Log top scores for debugging
            all_scores.sort(key=lambda x: x[2], reverse=True)
            logger.info(f"📊 Emails with pre-computed embedding: {emails_with_embedding}, without: {emails_without_embedding}")
            logger.info(f"📊 Top 5 scores: {all_scores[:5]}")
            logger.info(f"📊 Min score threshold: {request.min_score}, Results above threshold: {len(scored_results)}")

            # Sort by similarity score descending
            scored_results.sort(key=lambda x: x.similarity_score, reverse=True)

            # Limit to top_k results
            results = scored_results[: request.top_k]

            processing_time_ms = int((time.time() - start_time) * 1000)

            return EmbeddingSearchResponse(
                query=request.query,
                results=results,
                total_results=len(results),
                processing_time_ms=processing_time_ms,
            )

        except Exception as e:
            if isinstance(e, (InvalidRequestError, OpenAIAPIError)):
                raise
            raise OpenAIAPIError(f"Failed to perform embedding search: {str(e)}")


# Global service instance
email_service = EmailService()

