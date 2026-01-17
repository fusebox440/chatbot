"""
Document Ingestion Pipeline Main Script

Orchestrates the complete data ingestion workflow:
1. Document Discovery - Find all documents
2. Parsing - Extract text from various formats
3. Cleaning - Remove artifacts and normalize
4. Chunking - Split into semantically meaningful pieces
5. Embedding - Generate vector representations
6. Indexing - Store in Pinecone vector database
7. Metadata Storage - Store document info in PostgreSQL

Usage:
    python ingest.py [--documents /path/to/docs] [--mode batch]
"""

import logging
import json
import sys
import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from tqdm import tqdm

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parsers.pdf_parser import PDFParser
from parsers.word_parser import WordParser
from parsers.markdown_parser import MarkdownParser
from parsers.web_parser import WebParser
from chunker import DocumentChunker
from embedder import EmbeddingService
from validator import DocumentValidator

logger = logging.getLogger(__name__)


class DocumentIngestionPipeline:
    """
    Complete document ingestion pipeline for RAG system.
    
    Pipeline stages:
    1. Discovery: Find all documents in source directory
    2. Parsing: Extract text from multiple formats
    3. Validation: Check quality and medical content
    4. Chunking: Split into overlapping chunks
    5. Embedding: Generate vector representations
    6. Indexing: Store to Pinecone
    7. Metadata: Store to PostgreSQL
    """
    
    SUPPORTED_FORMATS = {
        '.pdf': PDFParser,
        '.docx': WordParser,
        '.doc': WordParser,
        '.md': MarkdownParser,
        '.txt': MarkdownParser,
        '.html': WebParser,
    }
    
    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        embedding_model: str = "text-embedding-3-large",
        strict_validation: bool = False
    ):
        """
        Initialize ingestion pipeline.
        
        Args:
            chunk_size: Tokens per chunk
            chunk_overlap: Percentage overlap
            embedding_model: Embedding model name
            strict_validation: Enforce strict quality checks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.embedding_model = embedding_model
        
        # Initialize components
        self.chunker = DocumentChunker(chunk_size, chunk_overlap)
        self.embedder = EmbeddingService(model=embedding_model)
        self.validator = DocumentValidator(strict_mode=strict_validation)
        
        # Statistics
        self.stats = {
            "total_documents": 0,
            "successfully_parsed": 0,
            "failed_parses": 0,
            "total_chunks": 0,
            "total_embeddings": 0,
            "validation_warnings": 0,
            "start_time": None,
            "end_time": None
        }
        
        logger.info("Document Ingestion Pipeline initialized")
    
    def run(
        self,
        document_directory: str,
        output_directory: str = None,
        batch_mode: bool = True
    ) -> Dict:
        """
        Run complete ingestion pipeline.
        
        Args:
            document_directory: Source directory containing documents
            output_directory: Directory to save processed data
            batch_mode: Process in batches (recommended for large datasets)
            
        Returns:
            Pipeline results and statistics
        """
        self.stats["start_time"] = datetime.now()
        
        logger.info(f"Starting ingestion from: {document_directory}")
        
        try:
            # 1. Discover documents
            documents = self.discover_documents(document_directory)
            self.stats["total_documents"] = len(documents)
            
            if not documents:
                logger.warning("No documents found")
                return self.stats
            
            logger.info(f"Discovered {len(documents)} documents")
            
            # 2. Process documents
            all_chunks = []
            
            for doc_path in tqdm(documents, desc="Parsing documents"):
                try:
                    chunks = self.process_document(doc_path)
                    all_chunks.extend(chunks)
                    self.stats["successfully_parsed"] += 1
                except Exception as e:
                    logger.error(f"Error processing {doc_path}: {e}")
                    self.stats["failed_parses"] += 1
            
            logger.info(f"Parsed {self.stats['successfully_parsed']} documents")
            self.stats["total_chunks"] = len(all_chunks)
            
            # 3. Generate embeddings
            if batch_mode:
                all_chunks = self.embed_chunks_batch(all_chunks)
            else:
                all_chunks = self.embed_chunks_sequential(all_chunks)
            
            self.stats["total_embeddings"] = len([c for c in all_chunks if "embedding" in c])
            
            # 4. Save results
            if output_directory:
                self.save_results(all_chunks, output_directory)
            
            self.stats["end_time"] = datetime.now()
            
            # Log final statistics
            self._log_statistics()
            
            return self.stats
        
        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            raise
    
    def discover_documents(self, directory: str) -> List[Path]:
        """
        Discover all supported documents in directory.
        
        Returns:
            List of document paths
        """
        doc_dir = Path(directory)
        
        if not doc_dir.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")
        
        documents = []
        
        for ext in self.SUPPORTED_FORMATS.keys():
            documents.extend(doc_dir.rglob(f"*{ext}"))
        
        logger.info(f"Found {len(documents)} supported documents")
        return sorted(documents)
    
    def process_document(self, doc_path: Path) -> List[Dict]:
        """
        Process single document through full pipeline.
        
        Returns:
            List of chunks with metadata
        """
        doc_path = Path(doc_path)
        
        # 1. Parse document
        parsed = self.parse_document(doc_path)
        
        # 2. Validate
        is_valid, message, flags = self.validator.validate(
            parsed["text"],
            parsed.get("metadata", {})
        )
        
        if not is_valid:
            logger.warning(f"Document failed validation: {message}")
            self.stats["validation_warnings"] += 1
        
        # Add validation flags
        parsed["validation_flags"] = flags
        
        # 3. Chunk
        chunks = self.chunker.chunk(
            parsed["text"],
            parsed.get("metadata", {})
        )
        
        # Add source information to each chunk
        for chunk in chunks:
            chunk["source_file"] = str(doc_path)
            chunk["file_type"] = doc_path.suffix
            chunk["parsed_at"] = datetime.now().isoformat()
        
        logger.info(f"Document processed: {doc_path.name} -> {len(chunks)} chunks")
        return chunks
    
    def parse_document(self, doc_path: Path) -> Dict:
        """
        Parse document based on file type.
        
        Returns:
            {text, metadata, pages, ...}
        """
        suffix = doc_path.suffix.lower()
        
        if suffix not in self.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported format: {suffix}")
        
        parser_class = self.SUPPORTED_FORMATS[suffix]
        parser = parser_class()
        
        # Different parsers return different structures
        if suffix == ".pdf":
            return parser.parse(str(doc_path))
        elif suffix in [".docx", ".doc"]:
            return parser.parse(str(doc_path))
        elif suffix in [".md", ".txt"]:
            return parser.parse(str(doc_path))
        else:
            # Web parser needs URL
            raise ValueError(f"Cannot parse local file as web: {suffix}")
    
    def embed_chunks_batch(self, chunks: List[Dict]) -> List[Dict]:
        """
        Embed chunks in batches (more efficient for large datasets).
        
        Returns:
            Chunks with embeddings added
        """
        texts = [chunk["text"] for chunk in chunks]
        
        logger.info(f"Generating embeddings for {len(chunks)} chunks (batch mode)")
        embeddings = self.embedder.embed_chunks(texts)
        
        # Add embeddings to chunks
        for chunk, embedding in zip(chunks, embeddings):
            chunk["embedding"] = embedding
        
        return chunks
    
    def embed_chunks_sequential(self, chunks: List[Dict]) -> List[Dict]:
        """
        Embed chunks one at a time (slower but useful for testing).
        
        Returns:
            Chunks with embeddings added
        """
        logger.info(f"Generating embeddings for {len(chunks)} chunks (sequential mode)")
        
        for chunk in tqdm(chunks, desc="Embedding chunks"):
            try:
                embedding = self.embedder.embed_query(chunk["text"])
                chunk["embedding"] = embedding
            except Exception as e:
                logger.warning(f"Failed to embed chunk: {e}")
                chunk["embedding"] = None
        
        return chunks
    
    def save_results(self, chunks: List[Dict], output_dir: str) -> None:
        """
        Save processed chunks to output directory.
        
        Creates:
        - chunks.jsonl: All chunks with embeddings
        - metadata.json: Pipeline metadata
        - statistics.json: Processing statistics
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Save chunks
        chunks_file = output_path / "chunks.jsonl"
        with open(chunks_file, 'w') as f:
            for chunk in chunks:
                # Convert embedding to list for JSON serialization
                chunk_copy = chunk.copy()
                if "embedding" in chunk_copy and hasattr(chunk_copy["embedding"], 'tolist'):
                    chunk_copy["embedding"] = chunk_copy["embedding"].tolist()
                f.write(json.dumps(chunk_copy) + "\n")
        
        logger.info(f"Saved {len(chunks)} chunks to {chunks_file}")
        
        # Save metadata
        metadata_file = output_path / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump({
                "created_at": datetime.now().isoformat(),
                "chunk_size": self.chunk_size,
                "chunk_overlap": self.chunk_overlap,
                "embedding_model": self.embedding_model,
                "total_chunks": len(chunks),
                "embedding_dimension": self.embedder.get_embedding_dimension()
            }, f, indent=2)
        
        # Save statistics
        stats_file = output_path / "statistics.json"
        stats_copy = self.stats.copy()
        # Convert datetime to string
        stats_copy["start_time"] = stats_copy["start_time"].isoformat() if stats_copy["start_time"] else None
        stats_copy["end_time"] = stats_copy["end_time"].isoformat() if stats_copy["end_time"] else None
        
        with open(stats_file, 'w') as f:
            json.dump(stats_copy, f, indent=2)
        
        logger.info(f"Saved metadata and statistics to {output_path}")
    
    def _log_statistics(self) -> None:
        """Log final pipeline statistics."""
        duration = (self.stats["end_time"] - self.stats["start_time"]).total_seconds()
        
        logger.info("=" * 60)
        logger.info("INGESTION PIPELINE STATISTICS")
        logger.info("=" * 60)
        logger.info(f"Duration: {duration:.2f}s")
        logger.info(f"Documents processed: {self.stats['successfully_parsed']}/{self.stats['total_documents']}")
        logger.info(f"Failed: {self.stats['failed_parses']}")
        logger.info(f"Total chunks: {self.stats['total_chunks']}")
        logger.info(f"Embeddings generated: {self.stats['total_embeddings']}")
        logger.info(f"Validation warnings: {self.stats['validation_warnings']}")
        logger.info("=" * 60)


def main():
    """Main entry point for ingestion pipeline."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Medical RAG Document Ingestion")
    parser.add_argument("--documents", type=str, default="./data/documents",
                        help="Document directory")
    parser.add_argument("--output", type=str, default="./data/processed",
                        help="Output directory")
    parser.add_argument("--chunk-size", type=int, default=512,
                        help="Chunk size in tokens")
    parser.add_argument("--chunk-overlap", type=int, default=50,
                        help="Chunk overlap percentage")
    parser.add_argument("--batch-mode", action="store_true", default=True,
                        help="Process in batches")
    parser.add_argument("--strict", action="store_true",
                        help="Strict validation mode")
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create pipeline
    pipeline = DocumentIngestionPipeline(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        strict_validation=args.strict
    )
    
    # Run pipeline
    try:
        results = pipeline.run(
            document_directory=args.documents,
            output_directory=args.output,
            batch_mode=args.batch_mode
        )
        
        logger.info("Ingestion pipeline completed successfully")
        
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
