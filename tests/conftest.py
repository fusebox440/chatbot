"""
Pytest Configuration
"""

import pytest
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))

# Pytest fixtures
@pytest.fixture
def sample_query():
    """Sample medical query for testing"""
    return "What are the treatment protocols for pediatric pneumonia?"

@pytest.fixture
def sample_chunk():
    """Sample document chunk"""
    return {
        "id": "chunk_001",
        "document_id": "doc_001",
        "document_name": "Clinical Protocols.pdf",
        "page": 45,
        "text": "Pediatric pneumonia treatment protocols include antibiotic therapy...",
        "similarity_score": 0.92
    }

@pytest.fixture
def sample_user():
    """Sample user for testing"""
    return {
        "id": "user_123",
        "email": "clinician@hospital.com",
        "name": "Dr. Smith",
        "role": "clinician",
        "permissions": ["query", "documents_view"]
    }
