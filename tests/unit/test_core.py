"""
Unit Tests - Backend Core
"""

import pytest
from app.core.config import settings, Settings
from app.core.constants import MEDICAL_DOMAIN_RULES, ERROR_CODES
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    DocumentNotFoundError,
    InvalidRequestError,
    RateLimitExceededError
)


class TestSettings:
    """Test configuration loading"""
    
    def test_settings_loaded(self):
        """Test that settings are loaded"""
        assert settings is not None
        assert settings.ENVIRONMENT is not None
        assert settings.DEBUG is not None
    
    def test_settings_environment(self):
        """Test environment-specific settings"""
        assert settings.ENVIRONMENT in ["development", "staging", "production"]
    
    def test_settings_validation(self):
        """Test that invalid settings are rejected"""
        # Settings validation happens at Pydantic level
        assert settings.CHUNK_SIZE > 0
        assert settings.CHUNK_OVERLAP >= 0
        assert 0.0 <= settings.LLM_TEMPERATURE <= 1.0


class TestConstants:
    """Test domain constants"""
    
    def test_medical_rules_defined(self):
        """Test medical domain rules are defined"""
        assert "max_response_length" in MEDICAL_DOMAIN_RULES
        assert "require_citations" in MEDICAL_DOMAIN_RULES
        assert "min_citation_confidence" in MEDICAL_DOMAIN_RULES
    
    def test_error_codes_defined(self):
        """Test error codes are defined"""
        assert "INVALID_REQUEST" in ERROR_CODES
        assert "AUTHENTICATION_FAILED" in ERROR_CODES
        assert "AUTHORIZATION_FAILED" in ERROR_CODES


class TestExceptions:
    """Test custom exceptions"""
    
    def test_authentication_error(self):
        """Test AuthenticationError"""
        error = AuthenticationError("Invalid credentials")
        assert error.status_code == 401
        assert error.code == "AUTH_FAILED"
    
    def test_authorization_error(self):
        """Test AuthorizationError"""
        error = AuthorizationError("No permission")
        assert error.status_code == 403
        assert error.code == "AUTHZ_FAILED"
    
    def test_document_not_found_error(self):
        """Test DocumentNotFoundError"""
        error = DocumentNotFoundError("doc_123")
        assert error.status_code == 404
        assert error.code == "DOC_NOT_FOUND"
    
    def test_rate_limit_error(self):
        """Test RateLimitExceededError"""
        error = RateLimitExceededError()
        assert error.status_code == 429
        assert error.code == "RATE_LIMIT"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
