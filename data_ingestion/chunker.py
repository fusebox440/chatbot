"""
Document Chunker Module

Medical-aware text chunking with overlap for RAG pipeline.
Chunks preserve medical context and section boundaries.
"""

from typing import List, Dict, Any, Tuple
import logging
import re

logger = logging.getLogger(__name__)


class DocumentChunker:
    """
    Chunk documents for embedding and RAG retrieval.
    
    Strategy:
    - Medical-aware: Respects section boundaries
    - Overlapping: 50% overlap for context preservation
    - Token-based: ~512 tokens per chunk (approx 1000-1500 chars)
    - Semantic: Groups related content together
    """
    
    # Medical section markers
    MEDICAL_SECTIONS = [
        'Chief Complaint', 'History of Present Illness', 'Past Medical History',
        'Medications', 'Allergies', 'Family History', 'Social History',
        'Review of Systems', 'Physical Examination', 'Assessment', 'Plan',
        'Diagnosis', 'Treatment', 'Prognosis', 'Follow-up', 'Recommendations'
    ]
    
    def __init__(self, chunk_size: int = 512, overlap: int = 50, language: str = "en"):
        """
        Initialize document chunker.
        
        Args:
            chunk_size: Target tokens per chunk (approximate)
            overlap: Percentage overlap between chunks (0-100)
            language: Document language for processing
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.language = language
        
        # Approximate tokens to characters ratio (English, ~4 chars per token)
        self.chars_per_token = 4
        self.target_chars = int(chunk_size * self.chars_per_token)
        self.overlap_chars = int(self.target_chars * overlap / 100)
        
        logger.info(
            f"Chunker initialized: chunk_size={chunk_size} tokens, "
            f"overlap={overlap}%, target={self.target_chars} chars"
        )
    
    def chunk(self, text: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Chunk text into overlapping segments preserving medical context.
        
        Args:
            text: Full document text
            metadata: Document metadata
            
        Returns:
            List of chunks: {
                text: chunk content,
                chunk_index: position,
                total_chunks: total number,
                metadata: source metadata,
                page_number: if available,
                confidence: confidence score
            }
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for chunking")
            return []
        
        try:
            # Try to chunk by medical sections first
            chunks = self._chunk_by_sections(text, metadata)
            
            # If no sections found, use generic chunking
            if not chunks:
                chunks = self._chunk_by_size(text, metadata)
            
            # Add metadata to each chunk
            for idx, chunk in enumerate(chunks):
                chunk["chunk_index"] = idx
                chunk["total_chunks"] = len(chunks)
                chunk["confidence"] = 0.95
                chunk.setdefault("metadata", metadata)
            
            logger.info(f"Text chunked into {len(chunks)} segments")
            return chunks
        
        except Exception as e:
            logger.error(f"Error chunking text: {e}")
            raise
    
    def _chunk_by_sections(self, text: str, metadata: Dict) -> List[Dict]:
        """
        Chunk by medical sections (more semantically accurate).
        
        Returns:
            List of section-based chunks
        """
        chunks = []
        current_section = None
        current_content = ""
        
        lines = text.split('\n')
        
        for line in lines:
            # Check if line is a section header
            is_section = any(
                re.match(rf'.*\b{section}\b.*', line, re.IGNORECASE)
                for section in self.MEDICAL_SECTIONS
            )
            
            if is_section and current_content.strip():
                # Save previous section
                chunks.append({
                    "text": current_content.strip(),
                    "section": current_section,
                    "type": "medical_section"
                })
                current_section = line.strip()
                current_content = ""
            else:
                current_content += line + "\n"
        
        # Add final section
        if current_content.strip():
            chunks.append({
                "text": current_content.strip(),
                "section": current_section,
                "type": "medical_section"
            })
        
        return chunks if len(chunks) > 1 else []
    
    def _chunk_by_size(self, text: str, metadata: Dict) -> List[Dict]:
        """
        Chunk by size with overlap (generic fallback).
        
        Returns:
            List of overlapping size-based chunks
        """
        chunks = []
        sentences = self._split_into_sentences(text)
        
        if not sentences:
            return [{
                "text": text,
                "section": "Full Document",
                "type": "full_document"
            }]
        
        current_chunk = ""
        
        for sentence in sentences:
            # Check if adding this sentence exceeds chunk size
            test_chunk = current_chunk + " " + sentence
            
            if len(test_chunk) > self.target_chars and current_chunk:
                # Save current chunk
                chunks.append({
                    "text": current_chunk.strip(),
                    "section": "Content",
                    "type": "size_based"
                })
                
                # Start new chunk with overlap from previous
                current_chunk = self._get_overlap(current_chunk) + " " + sentence
            else:
                current_chunk += " " + sentence
        
        # Add final chunk
        if current_chunk.strip():
            chunks.append({
                "text": current_chunk.strip(),
                "section": "Content",
                "type": "size_based"
            })
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences while preserving context.
        
        Returns:
            List of sentences
        """
        # Split on common sentence endings
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _get_overlap(self, text: str) -> str:
        """
        Get overlap portion from text for next chunk.
        
        Returns:
            Last portion of text for overlap
        """
        if len(text) <= self.overlap_chars:
            return text
        
        # Find last sentence within overlap range
        sentences = self._split_into_sentences(text[-self.overlap_chars*2:])
        if sentences:
            return ' '.join(sentences[-2:]) if len(sentences) > 1 else sentences[-1]
        
        return text[-self.overlap_chars:]
    
    def chunk_by_sections(self, text: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Chunk document by medical sections (explicit method for section-aware processing).
        
        Returns:
            List of section-based chunks
        """
        return self._chunk_by_sections(text, metadata)
    
    def chunk_by_tokens(self, text: str, tokens: List[int], metadata: Dict) -> List[Dict]:
        """
        Chunk using pre-tokenized content (advanced method).
        
        Args:
            text: Original text
            tokens: Token list (indices)
            metadata: Document metadata
            
        Returns:
            List of token-aware chunks
        """
        chunks = []
        token_buffer = []
        current_chunk_start = 0
        
        for idx, token in enumerate(tokens):
            token_buffer.append(token)
            
            if len(token_buffer) >= self.chunk_size:
                # Extract text for this chunk
                chunk_text = text[tokens[current_chunk_start]:tokens[idx]]
                
                chunks.append({
                    "text": chunk_text,
                    "tokens": len(token_buffer),
                    "start_token": current_chunk_start,
                    "end_token": idx,
                    "type": "token_based"
                })
                
                # Move with overlap
                overlap_count = int(self.chunk_size * self.overlap / 100)
                current_chunk_start = idx - overlap_count
                token_buffer = tokens[current_chunk_start:idx+1]
        
        return chunks
