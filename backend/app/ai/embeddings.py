"""
Embeddings Provider - Abstract Layer

Switches between OpenAI (production) and sentence-transformers (free mode)
"""

import logging
from typing import List
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingsProvider:
    """Base embeddings provider interface"""
    
    def embed(self, text: str) -> List[float]:
        """Embed a single text"""
        raise NotImplementedError
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts"""
        raise NotImplementedError
    
    def get_embedding_dimension(self) -> int:
        """Get embedding vector dimension"""
        raise NotImplementedError


class SentenceTransformersEmbeddings(EmbeddingsProvider):
    """Free embeddings using sentence-transformers"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """Initialize sentence-transformers model"""
        from sentence_transformers import SentenceTransformer
        
        logger.info(f"[FREE MODE] Loading SentenceTransformer model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.model_name = model_name
        self.dimension = self.model.get_sentence_embedding_dimension()
        logger.info(f"[FREE MODE] Embedding dimension: {self.dimension}")
    
    def embed(self, text: str) -> List[float]:
        """Embed a single text"""
        embedding = self.model.encode(text, convert_to_tensor=False)
        return embedding.tolist()
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts"""
        embeddings = self.model.encode(texts, convert_to_tensor=False)
        return embeddings.tolist()
    
    def get_embedding_dimension(self) -> int:
        """Get embedding vector dimension"""
        return self.dimension


class OpenAIEmbeddings(EmbeddingsProvider):
    """Production embeddings using OpenAI API"""
    
    def __init__(self, api_key: str = None):
        """Initialize OpenAI embeddings"""
        import openai
        
        api_key = api_key or settings.openai_api_key
        if not api_key:
            raise ValueError("OPENAI_API_KEY not configured")
        
        openai.api_key = api_key
        self.client = openai.OpenAI(api_key=api_key)
        self.model_name = "text-embedding-3-large"
        self.dimension = 3072  # text-embedding-3-large dimensions
        logger.info(f"[PRODUCTION] Using OpenAI embeddings: {self.model_name}")
    
    def embed(self, text: str) -> List[float]:
        """Embed a single text using OpenAI"""
        response = self.client.embeddings.create(
            input=text,
            model=self.model_name
        )
        return response.data[0].embedding
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts using OpenAI"""
        response = self.client.embeddings.create(
            input=texts,
            model=self.model_name
        )
        # Sort by index to maintain order
        embeddings = sorted(response.data, key=lambda x: x.index)
        return [item.embedding for item in embeddings]
    
    def get_embedding_dimension(self) -> int:
        """Get embedding vector dimension"""
        return self.dimension


def get_embeddings_provider() -> EmbeddingsProvider:
    """Factory function to get appropriate embeddings provider"""
    
    if settings.use_free_mode:
        logger.info("[FREE MODE] Initializing SentenceTransformers for embeddings")
        return SentenceTransformersEmbeddings(model_name="all-MiniLM-L6-v2")
    else:
        logger.info("[PRODUCTION] Initializing OpenAI embeddings")
        return OpenAIEmbeddings(api_key=settings.openai_api_key)


# Global embeddings instance (lazy loaded)
_embeddings_provider: EmbeddingsProvider = None


def get_embeddings() -> EmbeddingsProvider:
    """Get singleton embeddings provider"""
    global _embeddings_provider
    
    if _embeddings_provider is None:
        _embeddings_provider = get_embeddings_provider()
    
    return _embeddings_provider
