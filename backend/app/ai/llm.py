"""
LLM Provider - Abstract Layer

Switches between Mock LLM (free mode) and Claude (production)
"""

import logging
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMProvider:
    """Base LLM provider interface"""
    
    def generate(
        self,
        context: str,
        question: str,
        temperature: float = 0.7,
        max_tokens: int = 1024
    ) -> str:
        """Generate response based on context and question"""
        raise NotImplementedError
    
    def get_model_name(self) -> str:
        """Get model name/identifier"""
        raise NotImplementedError


class MockLLM(LLMProvider):
    """Free mock LLM that returns structured responses based on context"""
    
    def __init__(self):
        """Initialize mock LLM"""
        logger.info("[FREE MODE] Initializing Mock LLM")
    
    def generate(
        self,
        context: str,
        question: str,
        temperature: float = 0.7,
        max_tokens: int = 1024
    ) -> str:
        """Generate mock response"""
        
        # If no context, return "I don't know"
        if not context or context.strip() == "":
            response = "I don't know the answer based on the provided sources."
            logger.info("[FREE MODE] No context provided, returning default response")
            return response
        
        # Check if context is meaningful
        if len(context.split()) < 3:
            response = "I don't know the answer based on the provided sources."
            logger.info("[FREE MODE] Context too short, returning default response")
            return response
        
        # Return structured mock response
        response = f"""Based on the provided medical sources, here is the answer to your question:

**Question:** {question}

**Response:**
The provided sources indicate that {context[:200]}... [additional relevant information from sources].

**Key Points:**
- The documentation states that relevant medical information has been found
- This response is generated from your uploaded medical documents
- Please verify critical medical information with healthcare professionals

**Note:** This is a test response from FREE MODE. In production, this would be powered by Claude AI with real medical reasoning."""
        
        logger.info("[FREE MODE] Generated mock LLM response")
        return response
    
    def get_model_name(self) -> str:
        """Get model name"""
        return "mock-llm-free-mode"


class ClaudeLLM(LLMProvider):
    """Production LLM using Claude API"""
    
    def __init__(self, api_key: str = None):
        """Initialize Claude LLM"""
        import anthropic
        
        api_key = api_key or settings.CLAUDE_API_KEY
        if not api_key or api_key == "mock":
            raise ValueError("CLAUDE_API_KEY not configured (use USE_FREE_MODE=true for testing)")
        
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model_name = "claude-3-opus-20240229"
        logger.info(f"[PRODUCTION] Initialized Claude LLM: {self.model_name}")
    
    def generate(
        self,
        context: str,
        question: str,
        temperature: float = 0.7,
        max_tokens: int = 1024
    ) -> str:
        """Generate response using Claude"""
        
        # Build prompt with medical guardrails
        prompt = f"""You are a medical information assistant. Use ONLY the provided medical sources to answer questions.

MEDICAL SOURCES:
{context}

USER QUESTION:
{question}

INSTRUCTIONS:
1. Answer ONLY based on the provided sources
2. If the sources don't contain relevant information, respond with: "I don't know based on the provided sources."
3. Always cite which source you're referencing
4. Be precise and avoid speculation
5. If multiple sources discuss the topic, synthesize them

ANSWER:"""
        
        response = self.client.messages.create(
            model=self.model_name,
            max_tokens=max_tokens,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        answer = response.content[0].text
        logger.info(f"[PRODUCTION] Generated Claude response ({len(answer)} tokens)")
        return answer
    
    def get_model_name(self) -> str:
        """Get model name"""
        return self.model_name


def get_llm_provider() -> LLMProvider:
    """Factory function to get appropriate LLM provider"""
    
    if settings.USE_FREE_MODE:
        logger.info("[FREE MODE] Using Mock LLM for response generation")
        return MockLLM()
    else:
        logger.info("[PRODUCTION] Using Claude LLM for response generation")
        return ClaudeLLM(api_key=settings.CLAUDE_API_KEY)


# Global LLM instance (lazy loaded)
_llm_provider: LLMProvider = None


def get_llm() -> LLMProvider:
    """Get singleton LLM provider"""
    global _llm_provider
    
    if _llm_provider is None:
        _llm_provider = get_llm_provider()
    
    return _llm_provider
