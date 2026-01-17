"""
Embedding Service Module

Generates dense vector embeddings for text chunks using OpenAI API.
Embeddings are used for semantic search in Pinecone vector database.

Model: text-embedding-3-large (3072 dimensions)
Medical vocabulary optimized for healthcare content
"""

from typing import List, Dict, Optional, Tuple
import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Generate embeddings using OpenAI API.
    
    Configuration:
    - Model: text-embedding-3-large (3072 dimensions)
    - Batch size: 100 chunks per API call
    - Retry logic: Exponential backoff on rate limits
    """
    
    # Model configuration
    MODEL = "text-embedding-3-large"
    EMBEDDING_DIMENSION = 3072
    MAX_RETRIES = 3
    BATCH_SIZE = 100  # OpenAI batch limit
    
    def __init__(self, api_key: str = None, model: str = MODEL):
        """
        Initialize embedding service.
        
        Args:
            api_key: OpenAI API key (from environment if not provided)
            model: Embedding model to use
        """
        self.model = model
        self.api_key = api_key
        
        # Lazy import to avoid hard dependency
        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=api_key) if api_key else OpenAI()
        except ImportError:
            logger.warning("OpenAI client not available, embeddings will be mocked")
            self.client = None
        
        logger.info(f"EmbeddingService initialized with model: {model}")
    
    def embed_chunks(self, chunks: List[str], batch_size: int = BATCH_SIZE) -> List[List[float]]:
        """
        Generate embeddings for multiple chunks.
        
        Handles batching automatically (max 100 per request).
        Implements retry logic for rate limits.
        
        Args:
            chunks: List of text chunks to embed
            batch_size: Number of chunks per API call
            
        Returns:
            List of embedding vectors (3072-dimensional)
            
        Raises:
            ValueError: If API key not configured
            RuntimeError: If API call fails after retries
        """
        if not chunks:
            logger.warning("No chunks to embed")
            return []
        
        if not self.client:
            logger.warning("OpenAI client not available, returning mock embeddings")
            return self._generate_mock_embeddings(chunks)
        
        all_embeddings = []
        
        try:
            # Process in batches
            for i in range(0, len(chunks), batch_size):
                batch = chunks[i:i + batch_size]
                logger.info(f"Embedding batch {i//batch_size + 1}: {len(batch)} chunks")
                
                embeddings = self._embed_batch(batch)
                all_embeddings.extend(embeddings)
                
                # Rate limiting: small delay between batches
                if i + batch_size < len(chunks):
                    time.sleep(0.5)
            
            logger.info(f"Successfully embedded {len(all_embeddings)} chunks")
            return all_embeddings
        
        except Exception as e:
            logger.error(f"Error embedding chunks: {e}")
            raise RuntimeError(f"Embedding failed: {str(e)}")
    
    def _embed_batch(self, chunks: List[str]) -> List[List[float]]:
        """
        Embed a single batch of chunks with retry logic.
        
        Args:
            chunks: Batch of chunks (max 100)
            
        Returns:
            List of embeddings
        """
        for attempt in range(self.MAX_RETRIES):
            try:
                # Clean chunks: remove extra whitespace
                cleaned_chunks = [
                    " ".join(chunk.split()) for chunk in chunks
                ]
                
                # Call OpenAI API
                response = self.client.embeddings.create(
                    model=self.model,
                    input=cleaned_chunks
                )
                
                # Extract embeddings
                embeddings = [item.embedding for item in response.data]
                
                logger.debug(f"Batch embedded successfully: {len(embeddings)} vectors")
                return embeddings
            
            except Exception as e:
                if attempt < self.MAX_RETRIES - 1:
                    wait_time = 2 ** attempt
                    logger.warning(
                        f"Embedding attempt {attempt + 1} failed, "
                        f"retrying in {wait_time}s: {e}"
                    )
                    time.sleep(wait_time)
                else:
                    logger.error(f"Embedding failed after {self.MAX_RETRIES} attempts: {e}")
                    raise
    
    def embed_query(self, query: str) -> List[float]:
        """
        Generate embedding for a single query.
        
        Uses the same model for consistency with chunk embeddings.
        
        Args:
            query: Query text to embed
            
        Returns:
            Query embedding vector (3072-dimensional)
            
        Raises:
            ValueError: If query is empty
            RuntimeError: If API call fails
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        
        if not self.client:
            logger.warning("OpenAI client not available, returning mock embedding")
            return self._generate_mock_embedding(query)
        
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=query
            )
            
            embedding = response.data[0].embedding
            logger.debug(f"Query embedded successfully: {len(embedding)} dimensions")
            return embedding
        
        except Exception as e:
            logger.error(f"Error embedding query: {e}")
            raise RuntimeError(f"Query embedding failed: {str(e)}")
    
    def embed_batch_with_metadata(
        self,
        chunks_with_metadata: List[Dict]
    ) -> List[Dict]:
        """
        Embed chunks while preserving metadata.
        
        Args:
            chunks_with_metadata: List of {text, metadata, ...}
            
        Returns:
            List of {text, embedding, metadata, ...}
        """
        texts = [item["text"] for item in chunks_with_metadata]
        embeddings = self.embed_chunks(texts)
        
        result = []
        for item, embedding in zip(chunks_with_metadata, embeddings):
            item_copy = item.copy()
            item_copy["embedding"] = embedding
            result.append(item_copy)
        
        return result
    
    def _generate_mock_embeddings(self, chunks: List[str]) -> List[List[float]]:
        """
        Generate mock embeddings for testing (when OpenAI not available).
        
        Returns:
            Mock embeddings (pseudo-random, deterministic)
        """
        import hashlib
        
        embeddings = []
        for chunk in chunks:
            # Use deterministic hash-based mock embedding
            hash_val = int(
                hashlib.md5(chunk.encode()).hexdigest(), 16
            )
            # Create 3072-dimensional vector using hash
            embedding = [
                float(((hash_val + i) % 10000) / 10000)
                for i in range(self.EMBEDDING_DIMENSION)
            ]
            embeddings.append(embedding)
        
        logger.debug(f"Generated {len(embeddings)} mock embeddings")
        return embeddings
    
    def _generate_mock_embedding(self, text: str) -> List[float]:
        """Generate single mock embedding."""
        import hashlib
        
        hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
        embedding = [
            float(((hash_val + i) % 10000) / 10000)
            for i in range(self.EMBEDDING_DIMENSION)
        ]
        return embedding
    
    def get_embedding_dimension(self) -> int:
        """Return embedding dimension for this model."""
        return self.EMBEDDING_DIMENSION
