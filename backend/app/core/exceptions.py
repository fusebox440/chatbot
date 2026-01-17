"""
Custom Exceptions
Application-specific exceptions for medical RAG system
"""


class MedicalRAGException(Exception):
    """Base exception for Medical RAG application"""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status_code: int = 500):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)


class AuthenticationError(MedicalRAGException):
    """Raised when authentication fails"""
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, "AUTH_FAILED", 401)


class AuthorizationError(MedicalRAGException):
    """Raised when user lacks permissions"""
    def __init__(self, message: str = "Authorization failed"):
        super().__init__(message, "AUTHZ_FAILED", 403)


class DocumentNotFoundError(MedicalRAGException):
    """Raised when document is not found"""
    def __init__(self, document_id: str):
        message = f"Document not found: {document_id}"
        super().__init__(message, "DOC_NOT_FOUND", 404)


class InvalidDocumentError(MedicalRAGException):
    """Raised when document is invalid"""
    def __init__(self, message: str = "Invalid document"):
        super().__init__(message, "INVALID_DOC", 400)


class VectorDBError(MedicalRAGException):
    """Raised when vector database operation fails"""
    def __init__(self, message: str = "Vector database error"):
        super().__init__(message, "VECTOR_DB_ERROR", 500)


class LLMError(MedicalRAGException):
    """Raised when LLM operation fails"""
    def __init__(self, message: str = "LLM error"):
        super().__init__(message, "LLM_ERROR", 500)


class RateLimitExceededError(MedicalRAGException):
    """Raised when rate limit is exceeded"""
    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message, "RATE_LIMIT", 429)


class InvalidRequestError(MedicalRAGException):
    """Raised when request is invalid"""
    def __init__(self, message: str = "Invalid request"):
        super().__init__(message, "INVALID_REQUEST", 400)


class DocumentIngestionError(MedicalRAGException):
    """Raised when document ingestion fails"""
    def __init__(self, message: str = "Document ingestion failed"):
        super().__init__(message, "INGESTION_ERROR", 500)
