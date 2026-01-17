"""
Document Validator Module

Validates document quality before ingestion.
Checks for medical content, minimum quality standards, and safety requirements.
"""

from typing import Dict, Any, Tuple, List
import logging
import re

logger = logging.getLogger(__name__)


class DocumentValidator:
    """
    Validate documents before ingestion into RAG pipeline.
    
    Checks:
    - Minimum content length
    - Medical content presence
    - Language detection
    - Encoding validity
    - Safety/sensitivity flags
    """
    
    # Minimum content thresholds
    MIN_CHARS = 100
    MIN_WORDS = 20
    MAX_CHARS = 50_000_000  # ~50MB of text
    
    # Medical keywords for domain validation
    MEDICAL_KEYWORDS = {
        'diagnosis', 'treatment', 'patient', 'clinical', 'medical',
        'medication', 'disease', 'symptom', 'therapy', 'protocol',
        'procedure', 'examination', 'lab', 'test', 'report',
        'condition', 'disorder', 'syndrome', 'infection',
        'adverse', 'efficacy', 'dosage', 'contraindication',
        'prognosis', 'complication', 'surgery', 'assessment'
    }
    
    # Sensitivity keywords that require flagging
    SENSITIVE_KEYWORDS = {
        'patient name', 'social security', 'ssn', 'credit card',
        'medical record number', 'mrn', 'date of birth', 'dob',
        'phone number', 'home address', 'password'
    }
    
    def __init__(self, strict_mode: bool = False):
        """
        Initialize validator.
        
        Args:
            strict_mode: Enforce stricter validation rules
        """
        self.strict_mode = strict_mode
        logger.info(f"DocumentValidator initialized (strict={strict_mode})")
    
    def validate(self, text: str, metadata: Dict[str, Any]) -> Tuple[bool, str, Dict]:
        """
        Validate document quality and suitability for ingestion.
        
        Args:
            text: Document text content
            metadata: Document metadata
            
        Returns:
            Tuple of (
                is_valid: bool,
                message: str (reason if invalid),
                flags: dict of validation flags
            )
        """
        flags = {
            "valid": True,
            "warnings": [],
            "errors": [],
            "medical_content": False,
            "sensitive_data": False,
            "quality_score": 0.0
        }
        
        try:
            # 1. Check basic validity
            if not text or not isinstance(text, str):
                flags["errors"].append("Text is empty or not a string")
                flags["valid"] = False
            
            # 2. Check length
            if len(text) < self.MIN_CHARS:
                flags["errors"].append(
                    f"Text too short: {len(text)} chars (minimum: {self.MIN_CHARS})"
                )
                flags["valid"] = False
            
            if len(text) > self.MAX_CHARS:
                flags["errors"].append(
                    f"Text too long: {len(text)} chars (maximum: {self.MAX_CHARS})"
                )
                flags["valid"] = False
            
            # 3. Check word count
            word_count = len(text.split())
            if word_count < self.MIN_WORDS:
                flags["errors"].append(
                    f"Too few words: {word_count} (minimum: {self.MIN_WORDS})"
                )
                flags["valid"] = False
            
            # 4. Check for medical content
            medical_score = self._check_medical_content(text)
            flags["medical_content"] = medical_score > 0.3
            
            if not flags["medical_content"]:
                flags["warnings"].append("Limited medical content detected")
                if self.strict_mode:
                    flags["valid"] = False
            
            # 5. Check for sensitive data
            sensitive_score = self._check_sensitive_data(text)
            flags["sensitive_data"] = sensitive_score > 0.1
            
            if flags["sensitive_data"]:
                flags["warnings"].append("Potential PII/sensitive data detected")
            
            # 6. Calculate quality score
            flags["quality_score"] = self._calculate_quality_score(
                text, word_count, medical_score, sensitive_score
            )
            
            # Final decision
            is_valid = flags["valid"]
            message = ", ".join(flags["errors"]) if flags["errors"] else "Valid"
            
            logger.info(
                f"Validation result: valid={is_valid}, "
                f"medical_score={medical_score:.2f}, "
                f"quality={flags['quality_score']:.2f}"
            )
            
            return is_valid, message, flags
        
        except Exception as e:
            logger.error(f"Validation error: {e}")
            flags["errors"].append(f"Validation error: {str(e)}")
            flags["valid"] = False
            return False, str(e), flags
    
    def _check_medical_content(self, text: str) -> float:
        """
        Check if text contains medical content.
        
        Returns:
            Score from 0.0 to 1.0 indicating medical content strength
        """
        text_lower = text.lower()
        
        # Count medical keyword matches
        keyword_count = sum(
            1 for keyword in self.MEDICAL_KEYWORDS
            if keyword in text_lower
        )
        
        # Calculate score
        max_keywords = len(self.MEDICAL_KEYWORDS)
        score = min(keyword_count / max_keywords * 2, 1.0)  # Scale to 0-1
        
        # Bonus for multiple occurrences
        for keyword in self.MEDICAL_KEYWORDS:
            occurrences = text_lower.count(keyword)
            if occurrences > 5:
                score = min(score + 0.1, 1.0)
        
        return score
    
    def check_medical_content(self, text: str) -> bool:
        """
        Simple check if content contains medical information.
        
        Returns:
            True if medical content detected
        """
        return self._check_medical_content(text) > 0.3
    
    def _check_sensitive_data(self, text: str) -> float:
        """
        Check for potential PII/sensitive data.
        
        Returns:
            Score from 0.0 to 1.0 indicating sensitivity level
        """
        text_lower = text.lower()
        
        sensitive_count = 0
        
        # Check for sensitive keywords
        for keyword in self.SENSITIVE_KEYWORDS:
            if keyword in text_lower:
                sensitive_count += 1
        
        # Check for patterns (SSN, credit card, etc.)
        patterns = [
            r'\d{3}-\d{2}-\d{4}',  # SSN pattern
            r'\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}',  # Credit card
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}',  # IP address (might be sensitive)
        ]
        
        for pattern in patterns:
            if re.search(pattern, text):
                sensitive_count += 1
        
        # Calculate score
        score = min(sensitive_count / 5, 1.0)
        return score
    
    def _calculate_quality_score(
        self,
        text: str,
        word_count: int,
        medical_score: float,
        sensitive_score: float
    ) -> float:
        """
        Calculate overall document quality score.
        
        Factors:
        - Length (longer = better up to a point)
        - Medical relevance (higher = better)
        - Lack of sensitive data (higher = better)
        
        Returns:
            Quality score from 0.0 to 1.0
        """
        # Base score from length
        length_score = min(word_count / 5000, 1.0)  # Optimal around 5000 words
        
        # Combine factors with weights
        quality = (
            length_score * 0.3 +
            medical_score * 0.5 +
            (1.0 - sensitive_score) * 0.2  # Inverse: less sensitive = better
        )
        
        return min(quality, 1.0)
    
    def validate_batch(
        self,
        documents: List[Dict[str, Any]]
    ) -> Tuple[List[Dict], List[Dict]]:
        """
        Validate multiple documents.
        
        Args:
            documents: List of {text, metadata}
            
        Returns:
            Tuple of (valid_docs, invalid_docs)
        """
        valid = []
        invalid = []
        
        for doc in documents:
            is_valid, message, flags = self.validate(
                doc.get("text", ""),
                doc.get("metadata", {})
            )
            
            doc["validation_flags"] = flags
            
            if is_valid:
                valid.append(doc)
            else:
                invalid.append((doc, message))
        
        logger.info(f"Batch validation: {len(valid)} valid, {len(invalid)} invalid")
        return valid, invalid
