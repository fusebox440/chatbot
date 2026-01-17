"""
Document Models for RAG System
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Float, Boolean,
    ForeignKey, Index, JSON, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY
import uuid

from app.core.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    filename = Column(String(255), nullable=False, index=True)
    file_path = Column(String(1000), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(Integer)

    original_text = Column(Text, nullable=False)

    title = Column(String(255))
    author = Column(String(255))
    source_url = Column(String(1000))

    upload_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    status = Column(String(50), default="pending", nullable=False, index=True)
    error_message = Column(Text)
    num_chunks = Column(Integer, default=0)

    quality_score = Column(Float, default=0.0)
    medical_content_score = Column(Float, default=0.0)
    has_sensitive_data = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    processed_at = Column(DateTime)

    # Relationships
    chunks = relationship(
        "DocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    doc_metadata = relationship(
        "DocumentMetadata",
        back_populates="document",
        uselist=False,
        cascade="all, delete-orphan"
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False, index=True)

    chunk_index = Column(Integer, nullable=False)
    total_chunks = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)

    section_title = Column(String(255))
    page_number = Column(Integer)

    confidence_score = Column(Float, default=0.95)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    document = relationship("Document", back_populates="chunks")

    embedding = relationship(
        "ChunkEmbedding",
        back_populates="chunk",
        uselist=False,
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="uq_document_chunk_index"),
        Index("ix_chunk_document_id", "document_id"),
    )


class ChunkEmbedding(Base):
    __tablename__ = "chunk_embeddings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    chunk_id = Column(
        UUID(as_uuid=True),
        ForeignKey("document_chunks.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True
    )

    model = Column(String(100), default="text-embedding-3-large", nullable=False)
    dimension = Column(Integer, default=3072, nullable=False)

    pinecone_vector_id = Column(String(255), unique=True, nullable=False, index=True)

    embedding_vector = Column(ARRAY(Float))
    embedding_confidence = Column(Float, default=1.0)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    chunk = relationship("DocumentChunk", back_populates="embedding")


class DocumentMetadata(Base):
    __tablename__ = "document_metadata"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True
    )

    keywords = Column(ARRAY(String))
    entities = Column(JSON)
    language = Column(String(10), default="en", nullable=False)

    document_type = Column(String(100))
    medical_specialties = Column(ARRAY(String))

    processing_notes = Column(Text)
    validation_notes = Column(Text)
    custom_metadata = Column(JSON)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    document = relationship("Document", back_populates="doc_metadata")
