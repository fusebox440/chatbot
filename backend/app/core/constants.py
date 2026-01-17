"""
Application Constants
Medical domain-specific constants and configurations
"""

# Medical Context Constraints
MEDICAL_DOMAIN_RULES = {
    "max_response_length": 2000,
    "require_citations": True,
    "min_citation_confidence": 0.75,
    "allow_general_knowledge": False,  # Strict: only from documents
}

# Medical Document Types
DOCUMENT_TYPES = {
    "clinical_protocol": "Clinical Protocol",
    "research_paper": "Research Paper",
    "clinical_guideline": "Clinical Guideline",
    "case_study": "Case Study",
    "policy": "Medical Policy",
    "procedure": "Medical Procedure",
}

# Medical Topics (for validation)
MEDICAL_TOPICS = [
    "diagnosis",
    "treatment",
    "medication",
    "surgical_procedure",
    "clinical_protocol",
    "patient_care",
    "epidemiology",
    "pathophysiology",
    "laboratory_test",
    "imaging",
    "nursing_care",
    "rehabilitation",
    "pediatric",
    "geriatric",
    "emergency",
]

# Response Templates
RESPONSE_TEMPLATES = {
    "not_found": "I could not find information about '{query}' in the available medical documents.",
    "low_confidence": "The information I found about '{query}' has low confidence. Please consult with a medical professional.",
    "requires_human_review": "This query requires human medical professional review before providing an answer.",
    "not_in_scope": "This query appears to be outside the scope of available medical documents.",
}

# Audit Log Actions
AUDIT_ACTIONS = {
    "QUERY_SUBMITTED": "User submitted query to RAG pipeline",
    "DOCUMENT_UPLOADED": "Document uploaded by user",
    "DOCUMENT_DELETED": "Document deleted from system",
    "USER_ACCESSED_SOURCE": "User accessed full source document",
    "CITATION_GENERATED": "Citation generated for response",
    "USER_LOGIN": "User logged in",
    "USER_LOGOUT": "User logged out",
    "ADMIN_ACTION": "Admin performed action",
}

# Confidence Score Thresholds
CONFIDENCE_THRESHOLDS = {
    "high": 0.85,
    "medium": 0.70,
    "low": 0.50,
    "very_low": 0.0,
}

# Rate Limits (requests per time window)
RATE_LIMITS = {
    "anonymous": {"per_minute": 5, "per_hour": 30},
    "authenticated": {"per_minute": 30, "per_hour": 300},
    "premium": {"per_minute": 100, "per_hour": 1000},
}

# Error Codes
ERROR_CODES = {
    "INVALID_REQUEST": "INVALID_REQUEST",
    "AUTHENTICATION_FAILED": "AUTH_FAILED",
    "AUTHORIZATION_FAILED": "AUTHZ_FAILED",
    "DOCUMENT_NOT_FOUND": "DOC_NOT_FOUND",
    "INVALID_DOCUMENT": "INVALID_DOC",
    "VECTOR_DB_ERROR": "VECTOR_DB_ERROR",
    "LLM_ERROR": "LLM_ERROR",
    "RATE_LIMIT_EXCEEDED": "RATE_LIMIT",
    "INTERNAL_ERROR": "INTERNAL_ERROR",
}
