"""
Query Processor Service

Handles query preprocessing, normalization, and embedding for the RAG pipeline.
Ensures queries are properly formatted before semantic search.

Author: Medical RAG Team
Phase: 4 - RAG Engine
"""

import logging
from typing import Dict, List, Tuple, Optional
import re
from enum import Enum

from app.core.exceptions import InvalidRequestError


logger = logging.getLogger(__name__)


class QueryType(Enum):
    """Query classification types."""
    SYMPTOM_INQUIRY = "symptom_inquiry"
    DIAGNOSIS_QUESTION = "diagnosis_question"
    TREATMENT_QUERY = "treatment_query"
    MEDICATION_QUESTION = "medication_question"
    GENERAL_MEDICAL = "general_medical"
    PROCEDURE_QUESTION = "procedure_question"
    EMERGENCY_ALERT = "emergency_alert"
    CLARIFICATION = "clarification"


class QueryProcessor:
    """
    Process and normalize medical queries for RAG retrieval.
    
    Responsibilities:
    - Query validation
    - Text normalization
    - Medical entity extraction
    - Query expansion
    - Query type classification
    - Context preservation
    """
    
    # Medical keywords for query classification
    SYMPTOM_KEYWORDS = {
        "pain", "ache", "itch", "burning", "numbness", "tingling",
        "swelling", "bleeding", "discharge", "rash", "fever", "chills",
        "dizziness", "nausea", "vomiting", "cough", "shortness", "breath"
    }
    
    DIAGNOSIS_KEYWORDS = {
        "diagnose", "diagnosis", "condition", "disease", "disorder",
        "syndrome", "pathology", "what is", "what are", "identify"
    }
    
    TREATMENT_KEYWORDS = {
        "treat", "treatment", "therapy", "manage", "cure", "remedy",
        "intervention", "procedure", "surgery", "medication", "drug"
    }
    
    EMERGENCY_KEYWORDS = {
        "emergency", "urgent", "critical", "severe", "life threatening",
        "immediate", "bleeding", "unconscious", "can't breathe"
    }
    
    def __init__(self, max_query_length: int = 500):
        """
        Initialize query processor.
        
        Args:
            max_query_length: Maximum allowed query length in characters
        """
        self.max_query_length = max_query_length
    
    def process_query(
        self,
        query: str,
        user_id: Optional[str] = None,
        context: Optional[Dict] = None
    ) -> Dict:
        """
        Process and normalize a medical query.
        
        Args:
            query: Raw user query
            user_id: Optional user identifier
            context: Optional context dict with previous queries
            
        Returns:
            Processing result with normalized query, metadata
            
        Raises:
            ValidationError: If query fails validation
        """
        # Validate query
        self._validate_query(query)
        
        # Normalize text
        normalized = self._normalize_text(query)
        
        # Extract medical entities
        entities = self._extract_medical_entities(normalized)
        
        # Classify query type
        query_type = self._classify_query_type(normalized)
        
        # Generate query variations for better retrieval
        expanded_queries = self._expand_query(normalized)
        
        # Check for emergency signals
        is_emergency = self._detect_emergency(normalized)
        
        # Calculate complexity score
        complexity_score = self._calculate_complexity(normalized)
        
        return {
            "original_query": query,
            "normalized_query": normalized,
            "query_type": query_type.value,
            "medical_entities": entities,
            "expanded_queries": expanded_queries,
            "is_emergency": is_emergency,
            "complexity_score": complexity_score,
            "metadata": {
                "user_id": user_id,
                "query_length": len(query),
                "num_entities": len(entities),
                "num_variations": len(expanded_queries)
            }
        }
    
    def _validate_query(self, query: str) -> None:
        """
        Validate query meets requirements.
        
        Args:
            query: Query text to validate
            
        Raises:
            ValidationError: If validation fails
        """
        if not query:
            raise InvalidRequestError("Query cannot be empty")
        
        if len(query.strip()) < 3:
            raise InvalidRequestError("Query too short (minimum 3 characters)")
        
        if len(query) > self.max_query_length:
            raise InvalidRequestError(
                f"Query too long (maximum {self.max_query_length} characters)"
            )
        
        # Check for valid characters
        if not any(c.isalnum() for c in query):
            raise InvalidRequestError("Query must contain alphanumeric characters")
        
        logger.debug(f"Query validation passed: {len(query)} chars")
    
    def _normalize_text(self, text: str) -> str:
        """
        Normalize query text.
        
        Applies:
        - Lowercase
        - Whitespace normalization
        - Remove extra punctuation
        - Preserve medical terminology
        
        Args:
            text: Raw query text
            
        Returns:
            Normalized text
        """
        # Lowercase
        text = text.lower()
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Remove duplicate punctuation (but preserve single periods, commas)
        text = re.sub(r'([?!.]){2,}', r'\1', text)
        
        # Normalize common abbreviations
        abbreviations = {
            r'\bdr\.': 'doctor',
            r'\bpt\.': 'patient',
            r'\bsys\.': 'systolic',
            r'\bdia\.': 'diastolic',
            r'\brx': 'medication',
            r'\bfx': 'fracture',
            r'\bwith?/?o': 'without',
        }
        
        for pattern, replacement in abbreviations.items():
            text = re.sub(pattern, replacement, text)
        
        logger.debug(f"Normalized query: {text}")
        return text
    
    def _extract_medical_entities(self, query: str) -> List[Dict]:
        """
        Extract medical entities from query.
        
        Identifies:
        - Symptoms
        - Medical conditions
        - Medications
        - Body parts
        - Medical procedures
        
        Args:
            query: Normalized query
            
        Returns:
            List of extracted entities with type
        """
        entities = []
        
        # Common medical terms database
        medical_entities_map = {
            "body_parts": {
                "head", "brain", "heart", "lung", "liver", "kidney",
                "bone", "muscle", "skin", "eye", "ear", "nose", "throat",
                "chest", "abdomen", "limb", "arm", "leg", "hand", "foot"
            },
            "conditions": {
                "diabetes", "hypertension", "asthma", "arthritis",
                "depression", "anxiety", "infection", "inflammation",
                "fracture", "injury", "stroke", "heart attack"
            },
            "symptoms": {
                "pain", "fever", "cough", "nausea", "headache",
                "fatigue", "weakness", "dizziness", "shortness"
            }
        }
        
        words = query.split()
        for i, word in enumerate(words):
            # Check multi-word terms (e.g., "heart attack")
            if i < len(words) - 1:
                bigram = f"{word} {words[i+1]}"
                for entity_type, term_set in medical_entities_map.items():
                    if bigram in term_set:
                        entities.append({
                            "text": bigram,
                            "type": entity_type,
                            "position": i
                        })
            
            # Check single words
            for entity_type, term_set in medical_entities_map.items():
                if word in term_set:
                    entities.append({
                        "text": word,
                        "type": entity_type,
                        "position": i
                    })
        
        return entities
    
    def _classify_query_type(self, query: str) -> QueryType:
        """
        Classify the type of medical query.
        
        Args:
            query: Normalized query
            
        Returns:
            QueryType enum value
        """
        query_lower = query.lower()
        
        # Check for emergency signals first
        if any(kw in query_lower for kw in self.EMERGENCY_KEYWORDS):
            return QueryType.EMERGENCY_ALERT
        
        # Check for symptom inquiry
        symptom_count = sum(
            1 for kw in self.SYMPTOM_KEYWORDS if kw in query_lower
        )
        if symptom_count >= 2 or (symptom_count == 1 and "symptom" in query_lower):
            return QueryType.SYMPTOM_INQUIRY
        
        # Check for diagnosis question
        if any(kw in query_lower for kw in self.DIAGNOSIS_KEYWORDS):
            return QueryType.DIAGNOSIS_QUESTION
        
        # Check for treatment query
        if any(kw in query_lower for kw in self.TREATMENT_KEYWORDS):
            return QueryType.TREATMENT_QUERY
        
        # Check for medication
        if "medication" in query_lower or "drug" in query_lower or "pill" in query_lower:
            return QueryType.MEDICATION_QUESTION
        
        # Check for procedure
        if "procedure" in query_lower or "surgery" in query_lower or "operation" in query_lower:
            return QueryType.PROCEDURE_QUESTION
        
        # Default to general medical
        return QueryType.GENERAL_MEDICAL
    
    def _expand_query(self, query: str, num_variations: int = 3) -> List[str]:
        """
        Generate query variations for improved retrieval.
        
        Strategies:
        - Medical synonym replacement
        - Question reformulation
        - Context-specific expansions
        
        Args:
            query: Normalized query
            num_variations: Number of variations to generate
            
        Returns:
            List of query variations
        """
        variations = [query]
        
        # Medical synonyms for expansion
        synonyms = {
            "pain": ["ache", "discomfort", "soreness", "hurt"],
            "fever": ["elevated temperature", "high temperature"],
            "cough": ["persistent cough", "dry cough", "wet cough"],
            "nausea": ["queasy", "feeling sick", "vomiting"],
            "hypertension": ["high blood pressure", "elevated bp"],
            "diabetes": ["high blood sugar", "glucose disorder"],
            "heart attack": ["myocardial infarction", "acute coronary syndrome"],
            "stroke": ["cerebrovascular accident", "brain attack"],
        }
        
        # Generate synonym-based variations
        for original, synonym_list in synonyms.items():
            if original in query:
                for synonym in synonym_list[:2]:  # Use first 2 synonyms
                    variation = query.replace(original, synonym)
                    if variation not in variations:
                        variations.append(variation)
        
        # Question reformulation
        if query.endswith("?"):
            # Remove question mark version
            statement = query.rstrip("?").strip()
            if statement not in variations:
                variations.append(statement)
        else:
            # Add question version
            question = f"{query}?"
            if question not in variations:
                variations.append(question)
        
        # Add more specific version with "information about"
        info_query = f"information about {query}"
        if info_query not in variations:
            variations.append(info_query)
        
        # Return specified number of variations
        return variations[:num_variations + 1]
    
    def _detect_emergency(self, query: str) -> bool:
        """
        Detect if query signals an emergency.
        
        Args:
            query: Normalized query
            
        Returns:
            True if emergency detected
        """
        emergency_patterns = [
            r"can't breathe",
            r"unconscious",
            r"severe bleeding",
            r"chest pain",
            r"call.*ambulance",
            r"emergency",
            r"critical",
        ]
        
        for pattern in emergency_patterns:
            if re.search(pattern, query):
                logger.warning(f"Emergency signal detected: {query}")
                return True
        
        return False
    
    def _calculate_complexity(self, query: str) -> float:
        """
        Calculate query complexity score (0.0-1.0).
        
        Factors:
        - Query length
        - Number of medical terms
        - Number of conditions mentioned
        - Specificity
        
        Args:
            query: Normalized query
            
        Returns:
            Complexity score
        """
        score = 0.0
        
        # Length factor (0.2)
        length_score = min(len(query) / 100, 1.0) * 0.2
        score += length_score
        
        # Medical terms factor (0.4)
        medical_terms = len(self._extract_medical_entities(query))
        medical_score = min(medical_terms / 5, 1.0) * 0.4
        score += medical_score
        
        # Specificity factor (0.2)
        # More specific queries have more modifiers
        modifiers = ["severe", "mild", "chronic", "acute", "sudden"]
        specificity_score = sum(
            1 for m in modifiers if m in query
        ) / len(modifiers) * 0.2
        score += specificity_score
        
        # Multi-part queries (0.2)
        if " and " in query or " or " in query:
            score += 0.15
        
        return min(score, 1.0)
    
    def batch_process_queries(self, queries: List[str]) -> List[Dict]:
        """
        Process multiple queries efficiently.
        
        Args:
            queries: List of query strings
            
        Returns:
            List of processed query dicts
        """
        results = []
        for query in queries:
            try:
                result = self.process_query(query)
                results.append(result)
            except InvalidRequestError as e:
                logger.error(f"Failed to process query '{query}': {e}")
                results.append({
                    "original_query": query,
                    "error": str(e)
                })
        
        return results
