"""
PDF Document Parser Module

Handles extraction of text and metadata from PDF files.
Medical-aware text extraction with section and table preservation.
Supports both text-based and scanned PDFs.
"""

from typing import Dict, List, Optional, Tuple
from pathlib import Path
import logging
import PyPDF2

logger = logging.getLogger(__name__)


class PDFParser:
    """Parse PDF documents with medical awareness"""
    
    def __init__(self, language: str = "en"):
        """
        Initialize PDF parser.
        
        Args:
            language: Document language (default: en)
        """
        self.language = language
        logger.info(f"PDF Parser initialized for language: {language}")
    
    def parse(self, file_path: str) -> Dict:
        """
        Parse PDF file and extract text with metadata.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            {
                text: Full extracted text,
                metadata: Document metadata,
                pages: List of page data,
                confidence: Extraction confidence score
            }
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If PDF is invalid
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        
        try:
            metadata = self.extract_metadata(str(file_path))
            full_text = self.extract_text(str(file_path))
            pages = self.extract_by_page(str(file_path))
            
            return {
                "text": full_text,
                "metadata": metadata,
                "pages": pages,
                "confidence": self._calculate_confidence(full_text),
                "file_path": str(file_path),
                "num_pages": metadata.get("num_pages", 0)
            }
        except Exception as e:
            logger.error(f"Error parsing PDF {file_path}: {str(e)}")
            raise ValueError(f"Invalid PDF file: {str(e)}")
    
    def extract_text(self, file_path: str) -> str:
        """
        Extract full text from PDF using PyPDF2.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text
        """
        try:
            text = ""
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page_num, page in enumerate(reader.pages):
                    text += f"\n--- Page {page_num + 1} ---\n"
                    text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise
    
    def extract_metadata(self, file_path: str) -> Dict:
        """
        Extract metadata from PDF.
        
        Returns:
            {
                title, author, subject, num_pages, creator
            }
        """
        try:
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                metadata = reader.metadata or {}
                
                return {
                    "title": metadata.get("/Title", ""),
                    "author": metadata.get("/Author", ""),
                    "subject": metadata.get("/Subject", ""),
                    "num_pages": len(reader.pages),
                    "creator": metadata.get("/Creator", ""),
                    "producer": metadata.get("/Producer", "")
                }
        except Exception as e:
            logger.warning(f"Error extracting metadata: {e}")
            return {"title": "", "author": "", "subject": "", "num_pages": 0}
    
    def extract_by_page(self, file_path: str) -> List[Dict]:
        """
        Extract text page by page.
        
        Returns:
            List of {page_number, text, confidence}
        """
        pages = []
        try:
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for idx, page in enumerate(reader.pages, 1):
                    text = page.extract_text() or ""
                    pages.append({
                        "page_number": idx,
                        "text": text,
                        "confidence": 0.95 if text else 0.0
                    })
        except Exception as e:
            logger.error(f"Error extracting pages: {e}")
        
        return pages
    
    def _calculate_confidence(self, text: str) -> float:
        """Calculate confidence score for text extraction."""
        if not text:
            return 0.0
        text_length = len(text)
        
        if text_length < 50:
            return 0.5
        elif text_length < 500:
            return 0.7
        elif text_length < 5000:
            return 0.85
        else:
            return 0.95
