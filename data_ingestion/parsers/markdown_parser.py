"""
Markdown Parser Module

Handles extraction and parsing of Markdown (.md) files.
Preserves structure, headings, code blocks, and links.
"""

from typing import Dict, List, Optional
from pathlib import Path
import logging
import re

logger = logging.getLogger(__name__)


class MarkdownParser:
    """Parse Markdown documents"""
    
    def __init__(self):
        """Initialize Markdown parser"""
        logger.info("Markdown Parser initialized")
    
    def parse(self, file_path: str) -> Dict:
        """
        Parse Markdown file and extract text with structure.
        
        Args:
            file_path: Path to .md file
            
        Returns:
            {
                text: Full extracted text,
                metadata: Document metadata,
                sections: Parsed sections with hierarchy,
                links: Extracted links,
                code_blocks: Code snippets
            }
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Markdown file not found: {file_path}")
        
        try:
            content = file_path.read_text(encoding='utf-8')
            
            return {
                "text": content,
                "metadata": {
                    "title": file_path.stem,
                    "filename": file_path.name,
                    "size": file_path.stat().st_size,
                    "encoding": "utf-8"
                },
                "sections": self.extract_sections(content),
                "links": self.extract_links(content),
                "code_blocks": self.extract_code_blocks(content),
                "confidence": 0.98,
                "file_path": str(file_path)
            }
        except Exception as e:
            logger.error(f"Error parsing Markdown: {e}")
            raise ValueError(f"Invalid Markdown file: {str(e)}")
    
    def extract_sections(self, content: str) -> List[Dict]:
        """Extract sections and hierarchy from Markdown."""
        sections = []
        lines = content.split('\n')
        
        for idx, line in enumerate(lines):
            match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if match:
                level = len(match.group(1))
                title = match.group(2).strip()
                
                sections.append({
                    "level": level,
                    "title": title,
                    "line_number": idx + 1
                })
        
        return sections
    
    def extract_links(self, content: str) -> List[Dict]:
        """Extract all links from Markdown."""
        links = []
        pattern = r'\[([^\]]+)\]\(([^\)]+)\)'
        matches = re.finditer(pattern, content)
        
        for match in matches:
            text = match.group(1)
            url = match.group(2)
            
            links.append({
                "text": text,
                "url": url,
                "type": "link"
            })
        
        return links
    
    def extract_code_blocks(self, content: str) -> List[Dict]:
        """Extract code blocks from Markdown."""
        code_blocks = []
        pattern = r'```(\w*)\n(.*?)\n```'
        matches = re.finditer(pattern, content, re.DOTALL)
        
        for match in matches:
            language = match.group(1) or "text"
            code = match.group(2).strip()
            
            code_blocks.append({
                "language": language,
                "code": code,
                "lines": len(code.split('\n'))
            })
        
        return code_blocks
    
    def extract_text(self, file_path: str) -> str:
        """Extract plain text from Markdown (remove formatting)"""
        try:
            content = Path(file_path).read_text(encoding='utf-8')
            
            # Remove code blocks
            content = re.sub(r'```[\s\S]*?```', '', content)
            
            # Remove links, keep text
            content = re.sub(r'\[([^\]]+)\]\([^\)]*\)', r'\1', content)
            
            # Remove markdown formatting
            content = re.sub(r'#{1,6}\s+', '', content)
            content = re.sub(r'\*\*([^*]+)\*\*', r'\1', content)
            content = re.sub(r'\*([^*]+)\*', r'\1', content)
            
            return content.strip()
        except Exception as e:
            logger.error(f"Error extracting text: {e}")
            return ""
