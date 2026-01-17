"""
Web Parser Module

Handles parsing of web pages and HTML content.
Extracts text, metadata, links, and structured data.
"""

from typing import Dict, List, Optional
import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)


class WebParser:
    """Parse web pages and HTML content"""
    
    def __init__(self, timeout: int = 10):
        """
        Initialize Web parser.
        
        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        logger.info("Web Parser initialized")
    
    def parse(self, url: str) -> Dict:
        """
        Parse web page and extract content.
        
        Args:
            url: URL to web page
            
        Returns:
            {
                text: Extracted text content,
                metadata: Page metadata,
                links: External and internal links,
                tables: Extracted tables,
                images: Image URLs
            }
        """
        try:
            response = self._fetch_url(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            return {
                "text": self.extract_text(soup),
                "metadata": self.extract_metadata(soup, url),
                "links": self.extract_links(soup, url),
                "tables": self.extract_tables(soup),
                "images": self.extract_images(soup, url),
                "confidence": 0.85,
                "url": url,
                "status_code": response.status_code
            }
        except Exception as e:
            logger.error(f"Error parsing web page {url}: {e}")
            raise ValueError(f"Failed to parse web page: {str(e)}")
    
    def _fetch_url(self, url: str) -> requests.Response:
        """
        Fetch URL content with error handling.
        
        Returns:
            Response object
        """
        try:
            response = requests.get(
                url,
                headers=self.headers,
                timeout=self.timeout,
                allow_redirects=True
            )
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"HTTP Error fetching {url}: {e}")
            raise
    
    def extract_text(self, soup: BeautifulSoup) -> str:
        """
        Extract main text content from page.
        
        Returns:
            Cleaned text content
        """
        try:
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text
        except Exception as e:
            logger.warning(f"Error extracting text: {e}")
            return ""
    
    def extract_metadata(self, soup: BeautifulSoup, url: str) -> Dict:
        """
        Extract page metadata.
        
        Returns:
            {
                title, description, keywords, author, language
            }
        """
        try:
            meta_tags = soup.find_all('meta')
            metadata = {
                "title": "",
                "description": "",
                "keywords": "",
                "author": "",
                "language": "en",
                "url": url
            }
            
            # Extract title
            title_tag = soup.find('title')
            if title_tag:
                metadata["title"] = title_tag.get_text()
            
            # Extract meta tags
            for tag in meta_tags:
                name = tag.get('name', '').lower()
                content = tag.get('content', '')
                
                if name == 'description':
                    metadata["description"] = content
                elif name == 'keywords':
                    metadata["keywords"] = content
                elif name == 'author':
                    metadata["author"] = content
                elif name == 'language':
                    metadata["language"] = content
            
            return metadata
        except Exception as e:
            logger.warning(f"Error extracting metadata: {e}")
            return {"title": "", "description": "", "keywords": ""}
    
    def extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """
        Extract all links from page.
        
        Returns:
            List of {text, url, type}
        """
        links = []
        
        try:
            for link in soup.find_all('a', href=True):
                href = link['href']
                text = link.get_text().strip()
                
                # Convert relative URLs to absolute
                absolute_url = urljoin(base_url, href)
                
                # Determine link type
                link_type = "external"
                if urlparse(absolute_url).netloc == urlparse(base_url).netloc:
                    link_type = "internal"
                
                if text:  # Only include links with text
                    links.append({
                        "text": text,
                        "url": absolute_url,
                        "type": link_type
                    })
        except Exception as e:
            logger.warning(f"Error extracting links: {e}")
        
        return links
    
    def extract_tables(self, soup: BeautifulSoup) -> List[List[Dict]]:
        """
        Extract tables from page.
        
        Returns:
            List of tables
        """
        tables = []
        
        try:
            for table_idx, table in enumerate(soup.find_all('table')):
                rows = []
                for row in table.find_all('tr'):
                    cells = []
                    for cell in row.find_all(['td', 'th']):
                        cells.append(cell.get_text().strip())
                    if cells:
                        rows.append(cells)
                
                if rows:
                    tables.append({
                        "table_number": table_idx + 1,
                        "data": rows,
                        "rows": len(rows)
                    })
        except Exception as e:
            logger.warning(f"Error extracting tables: {e}")
        
        return tables
    
    def extract_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """
        Extract image URLs from page.
        
        Returns:
            List of {src, alt, type}
        """
        images = []
        
        try:
            for img in soup.find_all('img'):
                src = img.get('src', '')
                alt = img.get('alt', '')
                
                if src:
                    absolute_url = urljoin(base_url, src)
                    images.append({
                        "src": absolute_url,
                        "alt": alt,
                        "type": "image"
                    })
        except Exception as e:
            logger.warning(f"Error extracting images: {e}")
        
        return images
    
    @staticmethod
    def extract_text(url: str) -> str:
        """Extract text from web page"""
        # TODO: Phase 3 implementation
        pass
