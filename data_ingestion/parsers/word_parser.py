"""
Word Document Parser Module

Handles extraction of text from Word documents (.docx, .doc).
Preserves formatting, structure, and metadata.
"""

from typing import Dict, List, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class WordParser:
    """Parse Word documents (.docx, .doc)"""
    
    def __init__(self):
        """Initialize Word parser"""
        logger.info("Word Parser initialized")
    
    def parse(self, file_path: str) -> Dict:
        """
        Parse Word file and extract text with metadata.
        
        Args:
            file_path: Path to Word file (.docx)
            
        Returns:
            {
                text: Full extracted text,
                metadata: Document metadata,
                paragraphs: List of paragraph data,
                confidence: Extraction confidence
            }
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If document is invalid
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Word file not found: {file_path}")
        
        try:
            from docx import Document
            
            doc = Document(file_path)
            metadata = self.extract_metadata(doc)
            full_text = self.extract_text(doc)
            paragraphs = self.extract_paragraphs(doc)
            
            return {
                "text": full_text,
                "metadata": metadata,
                "paragraphs": paragraphs,
                "confidence": 0.95,
                "file_path": str(file_path),
                "num_paragraphs": len(paragraphs)
            }
        except Exception as e:
            logger.error(f"Error parsing Word document: {e}")
            raise ValueError(f"Invalid Word document: {str(e)}")
    
    def extract_text(self, doc=None, file_path: str = None) -> str:
        """
        Extract full text from Word document.
        
        Returns:
            Extracted text
        """
        try:
            if doc is None and file_path:
                from docx import Document
                doc = Document(file_path)
            
            text_parts = []
            
            # Extract from paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells
                    )
                    if row_text.strip():
                        text_parts.append(row_text)
            
            return "\n".join(text_parts)
        except Exception as e:
            logger.error(f"Error extracting text: {e}")
            return ""
    
    def extract_metadata(self, doc) -> Dict:
        """
        Extract metadata from Word document.
        
        Returns:
            {
                title, author, subject, created, modified
            }
        """
        try:
            props = doc.core_properties
            
            return {
                "title": props.title or "",
                "author": props.author or "",
                "subject": props.subject or "",
                "created": str(props.created) if props.created else "",
                "modified": str(props.modified) if props.modified else "",
                "keywords": props.keywords or ""
            }
        except Exception as e:
            logger.warning(f"Error extracting metadata: {e}")
            return {"title": "", "author": "", "subject": ""}
    
    def extract_paragraphs(self, doc) -> List[Dict]:
        """
        Extract paragraphs with structure information.
        
        Returns:
            List of {text, style, level, is_heading}
        """
        paragraphs = []
        
        try:
            for idx, para in enumerate(doc.paragraphs):
                if para.text.strip():
                    paragraphs.append({
                        "index": idx,
                        "text": para.text,
                        "style": para.style.name if para.style else "Normal",
                        "level": para.paragraph_format.outline_level,
                        "is_heading": para.style.name.startswith("Heading")
                    })
        except Exception as e:
            logger.warning(f"Error extracting paragraphs: {e}")
        
        return paragraphs
    
    def extract_tables(self, doc) -> List[List[Dict]]:
        """
        Extract table data from document.
        
        Returns:
            List of tables with rows
        """
        tables = []
        
        try:
            for table_idx, table in enumerate(doc.tables):
                table_data = []
                for row in table.rows:
                    row_data = [cell.text.strip() for cell in row.cells]
                    table_data.append(row_data)
                
                tables.append({
                    "table_number": table_idx + 1,
                    "data": table_data,
                    "rows": len(table_data)
                })
        except Exception as e:
            logger.warning(f"Error extracting tables: {e}")
        
        return tables
