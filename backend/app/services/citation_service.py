"""
Citation and Grounding Service

Ensures all answers are properly grounded in source documents with:
- Citation extraction and formatting
- Claim verification against sources
- Hallucination detection
- Source attribution
- Evidence scoring

Author: Medical RAG Team
Phase: 4 - RAG Engine
"""

import logging
from typing import Dict, List, Optional, Tuple
import re
from dataclasses import dataclass
from difflib import SequenceMatcher


logger = logging.getLogger(__name__)


@dataclass
class Citation:
    """Citation information."""
    index: int
    document_id: str
    document_name: str
    section: str
    page_number: Optional[int]
    text_snippet: str
    relevance_score: float
    
    def format(self) -> str:
        """Format citation for display."""
        citation_str = f"[Source {self.index}: {self.document_name}"
        if self.section:
            citation_str += f", {self.section}"
        if self.page_number:
            citation_str += f", Page {self.page_number}"
        citation_str += "]"
        return citation_str


@dataclass
class Claim:
    """Medical claim extracted from answer."""
    text: str
    start_pos: int
    end_pos: int
    is_factual: bool
    confidence: float


class CitationService:
    """
    Manages citation extraction, validation, and grounding verification.
    
    Responsibilities:
    - Extract citations from responses
    - Verify claims against sources
    - Detect hallucinations
    - Generate citation metadata
    - Score evidence strength
    """
    
    # Patterns for citation extraction
    CITATION_PATTERN = r'\[Source\s+(\d+):([^\]]+)\]'
    
    def __init__(self, similarity_threshold: float = 0.6):
        """
        Initialize citation service.
        
        Args:
            similarity_threshold: Minimum similarity for grounding validation
        """
        self.similarity_threshold = similarity_threshold
    
    def extract_citations(self, response: str) -> List[Dict]:
        """
        Extract citation references from response.
        
        Args:
            response: Generated response text
            
        Returns:
            List of citation dicts
        """
        citations = []
        
        matches = re.finditer(self.CITATION_PATTERN, response)
        for match in matches:
            index = int(match.group(1))
            content = match.group(2).strip()
            
            # Parse content (e.g., "Document Name, Section, Page 5")
            parts = [p.strip() for p in content.split(',')]
            
            citation = {
                "index": index,
                "document_name": parts[0] if len(parts) > 0 else "",
                "section": parts[1] if len(parts) > 1 else "",
                "page_number": self._extract_page_number(parts) if len(parts) > 2 else None,
                "position": match.start(),
            }
            citations.append(citation)
        
        logger.debug(f"Extracted {len(citations)} citations from response")
        return citations
    
    def _extract_page_number(self, parts: List[str]) -> Optional[int]:
        """
        Extract page number from citation parts.
        
        Args:
            parts: Citation content parts
            
        Returns:
            Page number or None
        """
        for part in parts:
            if "page" in part.lower():
                # Extract number
                numbers = re.findall(r'\d+', part)
                if numbers:
                    return int(numbers[0])
        return None
    
    def validate_grounding(
        self,
        response: str,
        context_sources: List[Dict],
        extracted_citations: List[Dict],
    ) -> Dict:
        """
        Validate that response is properly grounded in sources.
        
        Checks:
        - All citations reference valid sources
        - Key claims match source content
        - No unsupported assertions
        
        Args:
            response: Generated response
            context_sources: Original context sources
            extracted_citations: Citations extracted from response
            
        Returns:
            Validation result dict
        """
        issues = []
        warnings = []
        grounded_claims = 0
        total_claims = 0
        
        # Extract factual claims from response
        claims = self._extract_claims(response)
        total_claims = len(claims)
        
        # Check each claim against sources
        for claim in claims:
            is_grounded, best_match = self._verify_claim_grounding(
                claim.text,
                context_sources,
            )
            
            if is_grounded:
                grounded_claims += 1
            else:
                warnings.append(f"Potentially ungrounded claim: {claim.text[:60]}...")
        
        # Check citation validity
        citation_indices = {c["index"] for c in extracted_citations}
        source_indices = {i + 1 for i in range(len(context_sources))}
        
        invalid_citations = citation_indices - source_indices
        if invalid_citations:
            issues.append(f"Invalid citation indices: {invalid_citations}")
        
        # Check if response uses citations
        if total_claims > 0 and not extracted_citations:
            warnings.append("Response contains claims but no citations")
        
        # Calculate grounding score
        grounding_score = grounded_claims / total_claims if total_claims > 0 else 1.0
        
        # Determine overall status
        is_well_grounded = (
            grounding_score >= 0.7 and
            len(issues) == 0 and
            len(extracted_citations) > 0
        )
        
        return {
            "is_well_grounded": is_well_grounded,
            "grounding_score": grounding_score,
            "total_claims": total_claims,
            "grounded_claims": grounded_claims,
            "ungrounded_claims": total_claims - grounded_claims,
            "num_citations": len(extracted_citations),
            "issues": issues,
            "warnings": warnings,
        }
    
    def _extract_claims(self, response: str) -> List[Claim]:
        """
        Extract factual claims from response.
        
        Identifies sentences that make specific medical assertions.
        
        Args:
            response: Response text
            
        Returns:
            List of Claim objects
        """
        claims = []
        
        # Split into sentences
        sentences = re.split(r'[.!?]+', response)
        
        # Indicators of factual claims
        factual_indicators = [
            "is", "are", "was", "were", "causes", "leads to",
            "results in", "indicated for", "characterized by",
            "associated with", "defined as", "consists of",
        ]
        
        pos = 0
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Check if sentence is factual
            sentence_lower = sentence.lower()
            is_factual = any(indicator in sentence_lower for indicator in factual_indicators)
            
            # Skip disclaimers and questions
            if "?" in sentence or "please consult" in sentence_lower:
                is_factual = False
            
            if is_factual and len(sentence.split()) >= 5:
                claim = Claim(
                    text=sentence,
                    start_pos=pos,
                    end_pos=pos + len(sentence),
                    is_factual=True,
                    confidence=0.8,  # Default confidence
                )
                claims.append(claim)
            
            pos += len(sentence) + 1
        
        logger.debug(f"Extracted {len(claims)} factual claims")
        return claims
    
    def _verify_claim_grounding(
        self,
        claim: str,
        context_sources: List[Dict],
    ) -> Tuple[bool, Optional[Dict]]:
        """
        Verify claim is supported by context sources.
        
        Args:
            claim: Claim text
            context_sources: Context source dicts
            
        Returns:
            Tuple of (is_grounded, best_matching_source)
        """
        claim_lower = claim.lower()
        best_match = None
        best_score = 0.0
        
        # Check each source
        for source in context_sources:
            source_text = source.get("text", "").lower()
            
            # Calculate similarity
            similarity = self._calculate_text_similarity(claim_lower, source_text)
            
            if similarity > best_score:
                best_score = similarity
                best_match = source
        
        # Check if best match exceeds threshold
        is_grounded = best_score >= self.similarity_threshold
        
        return is_grounded, best_match
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two text strings.
        
        Uses token overlap and sequence matching.
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            Similarity score (0.0-1.0)
        """
        # Token overlap
        tokens1 = set(text1.split())
        tokens2 = set(text2.split())
        
        overlap = len(tokens1 & tokens2)
        total = len(tokens1 | tokens2)
        token_similarity = overlap / total if total > 0 else 0.0
        
        # Sequence matching
        sequence_similarity = SequenceMatcher(None, text1, text2).ratio()
        
        # Combined score
        similarity = 0.6 * token_similarity + 0.4 * sequence_similarity
        
        return similarity
    
    def detect_hallucinations(
        self,
        response: str,
        context_sources: List[Dict],
    ) -> Dict:
        """
        Detect potential hallucinations in response.
        
        Identifies:
        - Specific facts not in sources
        - Contradictions with sources
        - Unsupported statistics/numbers
        
        Args:
            response: Generated response
            context_sources: Context sources
            
        Returns:
            Detection result dict
        """
        potential_hallucinations = []
        
        # Extract numbers/statistics from response
        numbers = re.findall(r'\b\d+(?:\.\d+)?%?\b', response)
        
        # Check if numbers appear in sources
        for number in numbers:
            found_in_source = False
            for source in context_sources:
                if number in source.get("text", ""):
                    found_in_source = True
                    break
            
            if not found_in_source:
                potential_hallucinations.append({
                    "type": "unsupported_statistic",
                    "content": number,
                    "severity": "medium",
                })
        
        # Extract medical terms
        medical_term_pattern = r'\b(?:diagnosis|treatment|medication|syndrome|disease|condition)\b'
        medical_terms = re.findall(medical_term_pattern, response.lower())
        
        # Check for overly specific unsupported claims
        specific_patterns = [
            r'exactly \d+',
            r'precisely',
            r'always results in',
            r'never causes',
            r'100% effective',
        ]
        
        for pattern in specific_patterns:
            matches = re.findall(pattern, response, re.IGNORECASE)
            for match in matches:
                potential_hallucinations.append({
                    "type": "overspecific_claim",
                    "content": match,
                    "severity": "high",
                })
        
        hallucination_score = len(potential_hallucinations) / max(len(response.split()), 1)
        
        return {
            "has_hallucinations": len(potential_hallucinations) > 0,
            "hallucination_score": min(hallucination_score, 1.0),
            "potential_hallucinations": potential_hallucinations,
            "num_hallucinations": len(potential_hallucinations),
        }
    
    def format_citations_for_display(
        self,
        citations: List[Citation],
        style: str = "inline",
    ) -> str:
        """
        Format citations for display.
        
        Args:
            citations: List of Citation objects
            style: Format style ("inline", "footnote", "bibliography")
            
        Returns:
            Formatted citation text
        """
        if not citations:
            return ""
        
        if style == "inline":
            # Already formatted in response
            return ""
        
        elif style == "footnote":
            lines = ["", "**Sources:**"]
            for citation in citations:
                lines.append(f"{citation.index}. {citation.document_name}")
                if citation.section:
                    lines.append(f"   Section: {citation.section}")
                if citation.page_number:
                    lines.append(f"   Page: {citation.page_number}")
            return "\n".join(lines)
        
        elif style == "bibliography":
            lines = ["", "**References:**"]
            for citation in citations:
                ref = f"[{citation.index}] {citation.document_name}"
                if citation.section:
                    ref += f". {citation.section}"
                if citation.page_number:
                    ref += f", p. {citation.page_number}"
                lines.append(ref)
            return "\n".join(lines)
        
        return ""
    
    def generate_citation_metadata(
        self,
        citations: List[Citation],
        context_sources: List[Dict],
    ) -> List[Dict]:
        """
        Generate detailed metadata for citations.
        
        Args:
            citations: Citation objects
            context_sources: Original sources
            
        Returns:
            List of citation metadata dicts
        """
        metadata = []
        
        for citation in citations:
            # Find matching source
            source = None
            if citation.index <= len(context_sources):
                source = context_sources[citation.index - 1]
            
            meta = {
                "index": citation.index,
                "document_id": citation.document_id,
                "document_name": citation.document_name,
                "section": citation.section,
                "page_number": citation.page_number,
                "relevance_score": citation.relevance_score,
                "text_snippet": citation.text_snippet[:200] + "..." if citation.text_snippet else "",
                "available": source is not None,
            }
            
            if source:
                meta.update({
                    "file_type": source.get("file_type", ""),
                    "chunk_id": source.get("chunk_id", ""),
                })
            
            metadata.append(meta)
        
        return metadata
    
    def score_evidence_strength(
        self,
        citations: List[Citation],
        context_sources: List[Dict],
    ) -> Dict:
        """
        Score overall evidence strength of response.
        
        Factors:
        - Number of sources
        - Relevance scores
        - Source diversity
        - Citation distribution
        
        Args:
            citations: Citation objects
            context_sources: Original sources
            
        Returns:
            Evidence strength assessment
        """
        if not citations:
            return {
                "strength": "none",
                "score": 0.0,
                "factors": {"no_citations": True},
            }
        
        # Calculate factors
        num_sources = len(set(c.document_id for c in citations))
        avg_relevance = sum(c.relevance_score for c in citations) / len(citations)
        
        # Source diversity (unique documents)
        source_diversity = num_sources / max(len(citations), 1)
        
        # Calculate overall score
        score = (
            0.3 * min(num_sources / 3, 1.0) +  # 3+ sources ideal
            0.4 * avg_relevance +
            0.3 * source_diversity
        )
        
        # Determine strength label
        if score >= 0.8:
            strength = "strong"
        elif score >= 0.6:
            strength = "moderate"
        elif score >= 0.4:
            strength = "weak"
        else:
            strength = "insufficient"
        
        return {
            "strength": strength,
            "score": score,
            "factors": {
                "num_sources": num_sources,
                "num_citations": len(citations),
                "avg_relevance": avg_relevance,
                "source_diversity": source_diversity,
            },
        }
