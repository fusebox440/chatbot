"""
Document Ingestion Service

Orchestrates document ingestion:
- Parse documents
- Validate quality
- Chunk content
- Generate embeddings
- Store to vector DB and PostgreSQL
"""

import logging
from typing import Optional, Dict, List, Tuple
from pathlib import Path
from datetime import datetime
import asyncio

logger = logging.getLogger(__name__)


class IngestionService:
    """
    Document ingestion service.
    
    Workflow:
    1. Receive document file
    2. Parse based on type
    3. Validate content quality
    4. Chunk into segments
    5. Generate embeddings
    6. Store chunks to PostgreSQL
    7. Store vectors to Pinecone
    8. Update document status
    """
    
    def __init__(self, db_session=None, vector_db=None, embedder=None):
        """
        Initialize ingestion service.
        
        Args:
            db_session: SQLAlchemy database session
            vector_db: Pinecone vector database client
            embedder: Embedding service (OpenAI)
        """
        self.db = db_session
        self.vector_db = vector_db
        self.embedder = embedder
        
        logger.info("IngestionService initialized")
    
    async def ingest_document(
        self,
        file_path: str,
        user_id: str,
        metadata: Dict = None
    ) -> Dict:
        """
        Ingest a single document through complete pipeline.
        
        Args:
            file_path: Path to document file
            user_id: ID of uploading user
            metadata: Additional metadata
            
        Returns:
            Ingestion result: {
                document_id, status, num_chunks, embeddings_created,
                errors, warnings
            }
        """
        from app.models.document import Document, DocumentChunk, ChunkEmbedding
        from app.core.exceptions import DocumentIngestionError
        
        result = {
            "document_id": None,
            "status": "failed",
            "num_chunks": 0,
            "embeddings_created": 0,
            "errors": [],
            "warnings": []
        }
        
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            logger.info(f"Starting ingestion for: {file_path.name}")
            
            # 1. Create document record
            document = Document(
                filename=file_path.name,
                file_path=str(file_path),
                file_type=file_path.suffix.lower(),
                file_size=file_path.stat().st_size,
                upload_user_id=user_id,
                status="processing"
            )
            
            self.db.add(document)
            self.db.commit()
            result["document_id"] = str(document.id)
            
            logger.info(f"Created document record: {document.id}")
            
            # 2. Parse document
            parsed = await self._parse_document(file_path)
            document.original_text = parsed["text"]
            document.title = parsed.get("metadata", {}).get("title")
            
            # 3. Validate
            is_valid, validation_flags = await self._validate_document(parsed)
            
            if not is_valid:
                document.status = "failed"
                document.error_message = "Validation failed"
                result["status"] = "validation_failed"
                result["errors"] = validation_flags.get("errors", [])
                self.db.commit()
                return result
            
            document.quality_score = validation_flags.get("quality_score", 0.0)
            document.medical_content_score = validation_flags.get("medical_content", 0.0)
            document.has_sensitive_data = validation_flags.get("sensitive_data", False)
            
            # 4. Chunk document
            chunks = await self._chunk_document(parsed)
            document.num_chunks = len(chunks)
            
            logger.info(f"Document chunked into {len(chunks)} segments")
            
            # 5. Generate embeddings
            embedded_chunks = await self._embed_chunks(chunks)
            
            # 6. Store to databases
            await self._store_chunks(document, embedded_chunks)
            
            result["num_chunks"] = len(chunks)
            result["embeddings_created"] = len([c for c in embedded_chunks if "embedding" in c])
            result["status"] = "completed"
            
            # Update document status
            document.status = "completed"
            document.processed_at = datetime.utcnow()
            self.db.commit()
            
            logger.info(f"Document ingestion completed: {result}")
            
        except Exception as e:
            logger.error(f"Ingestion failed: {e}")
            if result["document_id"]:
                document = self.db.query(Document).filter_by(id=result["document_id"]).first()
                if document:
                    document.status = "failed"
                    document.error_message = str(e)
                    self.db.commit()
            
            result["errors"].append(str(e))
            result["status"] = "failed"
        
        return result
    
    async def _parse_document(self, file_path: Path) -> Dict:
        """Parse document based on file type."""
        from data_ingestion.parsers.pdf_parser import PDFParser
        from data_ingestion.parsers.word_parser import WordParser
        from data_ingestion.parsers.markdown_parser import MarkdownParser
        
        suffix = file_path.suffix.lower()
        
        try:
            if suffix == ".pdf":
                parser = PDFParser()
                return parser.parse(str(file_path))
            elif suffix in [".docx", ".doc"]:
                parser = WordParser()
                return parser.parse(str(file_path))
            elif suffix in [".md", ".txt"]:
                parser = MarkdownParser()
                return parser.parse(str(file_path))
            else:
                raise ValueError(f"Unsupported file type: {suffix}")
        
        except Exception as e:
            logger.error(f"Parse error: {e}")
            raise
    
    async def _validate_document(self, parsed: Dict) -> Tuple[bool, Dict]:
        """Validate document quality."""
        from data_ingestion.validator import DocumentValidator
        
        validator = DocumentValidator(strict_mode=False)
        is_valid, message, flags = validator.validate(
            parsed.get("text", ""),
            parsed.get("metadata", {})
        )
        
        return is_valid, flags
    
    async def _chunk_document(self, parsed: Dict) -> List[Dict]:
        """Chunk document into segments."""
        from data_ingestion.chunker import DocumentChunker
        
        chunker = DocumentChunker(chunk_size=512, overlap=50)
        chunks = chunker.chunk(parsed.get("text", ""), parsed.get("metadata", {}))
        
        return chunks
    
    async def _embed_chunks(self, chunks: List[Dict]) -> List[Dict]:
        """Generate embeddings for chunks."""
        if not self.embedder:
            logger.warning("Embedder not available, skipping embeddings")
            return chunks
        
        texts = [chunk["text"] for chunk in chunks]
        embeddings = self.embedder.embed_chunks(texts)
        
        for chunk, embedding in zip(chunks, embeddings):
            chunk["embedding"] = embedding
        
        return chunks
    
    async def _store_chunks(self, document, chunks: List[Dict]) -> None:
        """Store chunks to PostgreSQL and vectors to Pinecone."""
        from app.models.document import DocumentChunk, ChunkEmbedding
        
        try:
            for chunk_data in chunks:
                # Create chunk record
                chunk = DocumentChunk(
                    document_id=document.id,
                    chunk_index=chunk_data.get("chunk_index", 0),
                    total_chunks=chunk_data.get("total_chunks", 0),
                    text=chunk_data.get("text", ""),
                    section_title=chunk_data.get("section", None),
                    page_number=chunk_data.get("page_number", None),
                    confidence_score=chunk_data.get("confidence", 0.95)
                )
                
                self.db.add(chunk)
                self.db.flush()  # Get chunk ID
                
                # Store embedding if available
                if "embedding" in chunk_data and self.vector_db:
                    vector_id = f"{document.id}:chunk_{chunk.chunk_index}"
                    
                    # Store to Pinecone
                    metadata = {
                        "document_id": str(document.id),
                        "chunk_index": chunk.chunk_index,
                        "section": chunk_data.get("section", ""),
                        "file_name": document.filename,
                        "file_type": document.file_type
                    }
                    
                    self.vector_db.upsert_vectors([
                        (vector_id, chunk_data["embedding"], metadata)
                    ])
                    
                    # Create embedding record
                    embedding = ChunkEmbedding(
                        chunk_id=chunk.id,
                        pinecone_vector_id=vector_id
                    )
                    self.db.add(embedding)
            
            self.db.commit()
            logger.info(f"Stored {len(chunks)} chunks to databases")
        
        except Exception as e:
            logger.error(f"Error storing chunks: {e}")
            self.db.rollback()
            raise
    
    async def delete_document(self, document_id: str) -> bool:
        """
        Delete document and all its data.
        
        Removes:
        - Document record from PostgreSQL
        - Chunks from PostgreSQL
        - Vectors from Pinecone
        """
        from app.models.document import Document, DocumentChunk, ChunkEmbedding
        
        try:
            document = self.db.query(Document).filter_by(id=document_id).first()
            
            if not document:
                logger.warning(f"Document not found: {document_id}")
                return False
            
            # Get all vector IDs to delete from Pinecone
            chunks = self.db.query(DocumentChunk).filter_by(document_id=document_id).all()
            vector_ids = [
                f"{document_id}:chunk_{chunk.chunk_index}"
                for chunk in chunks
            ]
            
            # Delete from Pinecone
            if self.vector_db and vector_ids:
                self.vector_db.delete_vectors(vector_ids)
            
            # Delete from PostgreSQL
            self.db.query(ChunkEmbedding).filter(
                ChunkEmbedding.chunk_id.in_([c.id for c in chunks])
            ).delete()
            
            self.db.query(DocumentChunk).filter_by(document_id=document_id).delete()
            self.db.query(Document).filter_by(id=document_id).delete()
            
            self.db.commit()
            
            logger.info(f"Deleted document: {document_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            self.db.rollback()
            return False
