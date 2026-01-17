"""
Backend Application Configuration
Settings and environment variables management
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings from environment variables"""
    
    # ===== ENVIRONMENT =====
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # ===== FREE MODE (for testing without paid APIs) =====
    USE_FREE_MODE: bool = False  # Set to True to use ChromaDB + SentenceTransformers + Mock LLM
    CHROMA_PERSIST_DIRECTORY: str = "./local_chroma"
    
    # ===== API KEYS =====
    CLAUDE_API_KEY: str = "mock"  # Can be "mock" if USE_FREE_MODE=True
    OPENAI_API_KEY: str = "mock"  # Can be "mock" if USE_FREE_MODE=True
    
    # ===== DATABASE =====
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/medical_rag_db"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # ===== AUTHENTICATION =====
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    JWT_REFRESH_EXPIRATION_DAYS: int = 7
    
    # ===== VECTOR DATABASE =====
    VECTOR_DB_TYPE: str = "pinecone"  # pinecone or weaviate
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: str = "gcp-starter"
    PINECONE_INDEX_NAME: str = "medical-rag"
    
    WEAVIATE_URL: Optional[str] = None
    WEAVIATE_API_KEY: Optional[str] = None
    
    VECTOR_EMBEDDING_MODEL: str = "text-embedding-3-large"
    EMBEDDING_DIMENSION: int = 3072
    
    # ===== RAG PIPELINE =====
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RETRIEVAL: int = 10
    RERANKING_TOP_K: int = 3
    
    # LLM Parameters
    LLM_MODEL: str = "claude-3-5-sonnet-20241022"
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 2000
    LLM_TIMEOUT_SECONDS: int = 30
    
    # ===== MEDICAL DOMAIN =====
    MIN_DOCUMENT_CONFIDENCE: float = 0.75
    HALLUCINATION_CHECK: bool = True
    CITATION_REQUIRED: bool = True
    
    # ===== SECURITY & COMPLIANCE =====
    HIPAA_MODE: bool = True
    AUDIT_LOGGING_ENABLED: bool = True
    AUDIT_LOG_RETENTION_DAYS: int = 2555  # 7 years
    
    # ===== LOGGING =====
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # json or text
    
    # ===== CORS & SECURITY =====
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1"]
    
    # ===== RATE LIMITING =====
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 30
    RATE_LIMIT_PER_HOUR: int = 300
    
    # ===== DOCUMENT INGESTION =====
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_DOCUMENT_TYPES: List[str] = ["pdf", "docx", "doc", "md", "txt"]
    INGESTION_BATCH_SIZE: int = 10
    UPLOAD_DIRECTORY: str = "./uploads"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get settings instance (cached)"""
    return Settings()


settings = get_settings()
