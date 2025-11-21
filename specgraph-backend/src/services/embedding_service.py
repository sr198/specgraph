"""
Embedding Service - Phase 1
Generates vector embeddings via OpenRouter API for semantic search
Spec reference: phase-1-core-infrastructure.md:139-157
"""

import asyncio
from typing import List, Optional, Dict, Any
import httpx
from datetime import datetime, timedelta

from ..services.config_service import EmbeddingConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class EmbeddingCache:
    """Simple in-memory cache for embeddings"""

    def __init__(self, ttl_seconds: int = 3600):
        self._cache: Dict[str, tuple[List[float], datetime]] = {}
        self._ttl = timedelta(seconds=ttl_seconds)

    def get(self, key: str) -> Optional[List[float]]:
        """Get cached embedding if not expired"""
        if key in self._cache:
            embedding, timestamp = self._cache[key]
            if datetime.utcnow() - timestamp < self._ttl:
                return embedding
            else:
                # Expired, remove from cache
                del self._cache[key]
        return None

    def set(self, key: str, embedding: List[float]) -> None:
        """Store embedding in cache"""
        self._cache[key] = (embedding, datetime.utcnow())

    def clear(self) -> None:
        """Clear all cached embeddings"""
        self._cache.clear()


class EmbeddingService:
    """
    Service for generating embeddings via OpenRouter API.

    Responsibilities:
    - Generate embeddings for spec content
    - Cache embeddings for performance
    - Count tokens
    - Batch processing for efficiency
    - Retry logic for API failures
    """

    def __init__(self, config: EmbeddingConfig):
        self.config = config
        self._cache = EmbeddingCache(ttl_seconds=config.cache_enabled and 3600 or 0)
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        """Async context manager entry"""
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.config.timeout),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self._client:
            await self._client.aclose()

    async def generate_embedding(
        self, text: str, use_cache: bool = True
    ) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text content to embed
            use_cache: Whether to use cached embeddings

        Returns:
            1536-dimensional embedding vector

        Raises:
            Exception: If embedding generation fails after retries
        """
        # Check cache first
        if use_cache and self.config.cache_enabled:
            cache_key = self._get_cache_key(text)
            cached_embedding = self._cache.get(cache_key)
            if cached_embedding:
                logger.debug("Using cached embedding")
                return cached_embedding

        # Generate new embedding with retry logic
        embedding = await self._generate_with_retry(text)

        # Cache the result
        if use_cache and self.config.cache_enabled:
            cache_key = self._get_cache_key(text)
            self._cache.set(cache_key, embedding)

        return embedding

    async def generate_embeddings_batch(
        self, texts: List[str], use_cache: bool = True
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch.

        Args:
            texts: List of text contents
            use_cache: Whether to use cached embeddings

        Returns:
            List of embedding vectors
        """
        # Process in batches to respect batch_size limit
        embeddings = []
        for i in range(0, len(texts), self.config.batch_size):
            batch = texts[i : i + self.config.batch_size]

            # Generate embeddings for this batch concurrently
            batch_tasks = [
                self.generate_embedding(text, use_cache=use_cache) for text in batch
            ]
            batch_embeddings = await asyncio.gather(*batch_tasks)
            embeddings.extend(batch_embeddings)

        logger.info(f"Generated {len(embeddings)} embeddings in batch")
        return embeddings

    async def _generate_with_retry(self, text: str) -> List[float]:
        """Generate embedding with retry logic"""
        last_exception = None

        for attempt in range(self.config.max_retries + 1):
            try:
                return await self._call_openrouter_api(text)
            except Exception as e:
                last_exception = e
                if attempt < self.config.max_retries:
                    delay = self.config.retry_delay * (2**attempt)  # Exponential backoff
                    logger.warning(
                        f"Embedding generation failed (attempt {attempt + 1}), "
                        f"retrying in {delay}s: {e}"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(
                        f"Embedding generation failed after {self.config.max_retries + 1} attempts"
                    )

        raise last_exception or Exception("Embedding generation failed")

    async def _call_openrouter_api(self, text: str) -> List[float]:
        """Call OpenRouter API to generate embedding"""
        if not self._client:
            raise RuntimeError("EmbeddingService must be used as async context manager")

        # OpenRouter API endpoint
        url = "https://openrouter.ai/api/v1/embeddings"

        payload = {
            "model": self.config.model,
            "input": text,
        }

        try:
            response = await self._client.post(url, json=payload)
            response.raise_for_status()

            data = response.json()

            # Extract embedding from response
            if "data" in data and len(data["data"]) > 0:
                embedding = data["data"][0]["embedding"]

                # Validate dimensions
                if len(embedding) != self.config.dimensions:
                    raise ValueError(
                        f"Expected {self.config.dimensions}-dim embedding, "
                        f"got {len(embedding)}"
                    )

                return embedding
            else:
                raise ValueError(f"Invalid response from OpenRouter: {data}")

        except httpx.HTTPStatusError as e:
            logger.error(f"OpenRouter API error: {e.response.status_code} - {e.response.text}")
            raise
        except httpx.TimeoutException:
            logger.error("OpenRouter API timeout")
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling OpenRouter API: {e}")
            raise

    def count_tokens(self, text: str) -> int:
        """
        Estimate token count for text.
        Simple heuristic: ~0.75 tokens per word.
        """
        # Simple word-based estimation
        # For production, consider using tiktoken library
        words = len(text.split())
        estimated_tokens = int(words * 1.33)  # ~0.75 words per token
        return estimated_tokens

    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text"""
        import hashlib

        return hashlib.sha256(text.encode()).hexdigest()


# Global service instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service(config: Optional[EmbeddingConfig] = None) -> EmbeddingService:
    """Get or create global embedding service instance"""
    global _embedding_service

    if _embedding_service is None:
        if config is None:
            from .config_service import get_config

            config = get_config().embedding

        _embedding_service = EmbeddingService(config)

    return _embedding_service
