"""
LLM Service - Claude API Integration

Manages interactions with Anthropic's Claude API for medical response generation.

Features:
- Prompt construction
- Streaming and non-streaming responses
- Token usage tracking
- Error handling and retries
- Safety validation

Author: Medical RAG Team
Phase: 4 - RAG Engine
"""

import logging
from typing import Dict, List, Optional, AsyncGenerator
import os
from datetime import datetime
import asyncio

try:
    import anthropic
    from anthropic import AsyncAnthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Anthropic library not installed. Using mock implementation.")

from app.core.prompt_templates import PromptTemplate, PromptStyle
from app.core.exceptions import InvalidRequestError


logger = logging.getLogger(__name__)


class LLMService:
    """
    Language Model service for medical response generation.
    
    Uses Anthropic's Claude API with:
    - Medical-specific prompt engineering
    - Grounded response generation
    - Citation inclusion
    - Safety guardrails
    - Token tracking
    """
    
    DEFAULT_MODEL = "claude-3-5-sonnet-20241022"
    MAX_TOKENS = 4096
    TEMPERATURE = 0.3  # Lower for more deterministic medical responses
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ):
        """
        Initialize LLM service.
        
        Args:
            api_key: Anthropic API key (or from env)
            model: Model identifier
            temperature: Sampling temperature
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model or self.DEFAULT_MODEL
        self.temperature = temperature if temperature is not None else self.TEMPERATURE
        
        # Initialize client
        if ANTHROPIC_AVAILABLE and self.api_key:
            self.client = AsyncAnthropic(api_key=self.api_key)
            self.mock_mode = False
            logger.info(f"Initialized Claude API client with model {self.model}")
        else:
            self.client = None
            self.mock_mode = True
            logger.warning("Running in MOCK MODE - no API calls will be made")
        
        # Initialize prompt templates
        self.prompt_template = PromptTemplate()
        
        # Track usage
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_requests = 0
    
    async def generate_answer(
        self,
        query: str,
        context: str,
        citations: List[Dict],
        style: Optional[PromptStyle] = None,
        stream: bool = False,
    ) -> str:
        """
        Generate grounded answer from context.
        
        Args:
            query: User's question
            context: Retrieved context
            citations: Source citations
            style: Response style
            stream: Whether to stream response
            
        Returns:
            Generated answer text
        """
        # Build prompt
        prompts = self.prompt_template.build_rag_prompt(
            question=query,
            context=context,
            citations=citations,
            style=style,
        )
        
        if stream:
            return await self._generate_streaming(
                system_prompt=prompts["system"],
                user_prompt=prompts["user"],
            )
        else:
            return await self._generate_standard(
                system_prompt=prompts["system"],
                user_prompt=prompts["user"],
            )
    
    async def generate_with_conversation(
        self,
        query: str,
        context: str,
        citations: List[Dict],
        conversation_history: List[Dict],
        style: Optional[PromptStyle] = None,
    ) -> str:
        """
        Generate answer with conversation context.
        
        Args:
            query: Current question
            context: Retrieved context
            citations: Citations
            conversation_history: Previous messages
            style: Response style
            
        Returns:
            Generated answer
        """
        # Build conversation prompt
        prompts = self.prompt_template.build_conversation_prompt(
            question=query,
            context=context,
            citations=citations,
            conversation_history=conversation_history,
            style=style,
        )
        
        return await self._generate_standard(
            system_prompt=prompts["system"],
            user_prompt=prompts["user"],
        )
    
    async def _generate_standard(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        """
        Generate standard non-streaming response.
        
        Args:
            system_prompt: System role prompt
            user_prompt: User query prompt
            
        Returns:
            Generated text
        """
        if self.mock_mode:
            return self._generate_mock_response(user_prompt)
        
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=self.MAX_TOKENS,
                temperature=self.temperature,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": user_prompt,
                    }
                ],
            )
            
            # Track usage
            self.total_input_tokens += response.usage.input_tokens
            self.total_output_tokens += response.usage.output_tokens
            self.total_requests += 1
            
            logger.info(
                f"Generated response: {response.usage.output_tokens} tokens "
                f"(total: in={self.total_input_tokens}, out={self.total_output_tokens})"
            )
            
            # Extract text from response
            answer = response.content[0].text
            
            return answer
        
        except Exception as e:
            logger.error(f"Claude API error: {e}", exc_info=True)
            raise InvalidRequestError(f"Failed to generate response: {e}")
    
    async def _generate_streaming(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> AsyncGenerator[str, None]:
        """
        Generate streaming response.
        
        Args:
            system_prompt: System role prompt
            user_prompt: User query prompt
            
        Yields:
            Response chunks
        """
        if self.mock_mode:
            # Mock streaming
            mock_response = self._generate_mock_response(user_prompt)
            words = mock_response.split()
            for word in words:
                yield word + " "
                await asyncio.sleep(0.05)
            return
        
        try:
            async with self.client.messages.stream(
                model=self.model,
                max_tokens=self.MAX_TOKENS,
                temperature=self.temperature,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": user_prompt,
                    }
                ],
            ) as stream:
                async for text in stream.text_stream:
                    yield text
            
            # Track usage after stream completes
            final_message = await stream.get_final_message()
            self.total_input_tokens += final_message.usage.input_tokens
            self.total_output_tokens += final_message.usage.output_tokens
            self.total_requests += 1
            
        except Exception as e:
            logger.error(f"Claude streaming error: {e}", exc_info=True)
            raise InvalidRequestError(f"Failed to stream response: {e}")
    
    def _generate_mock_response(self, user_prompt: str) -> str:
        """
        Generate mock response for testing.
        
        Args:
            user_prompt: User prompt
            
        Returns:
            Mock response text
        """
        logger.debug("Generating MOCK response")
        
        # Extract question from prompt
        question = ""
        if "<question>" in user_prompt:
            start = user_prompt.find("<question>") + len("<question>")
            end = user_prompt.find("</question>")
            question = user_prompt[start:end].strip()
        
        # Generate simple mock response
        mock_response = f"""Based on the provided medical sources, here is information about your query:

{question}

According to the available medical literature [Source 1: Medical Reference], this condition is commonly seen in clinical practice. The key points include:

1. **Overview**: This represents a medical condition that requires professional evaluation and diagnosis.

2. **Common Features**: Medical conditions typically present with various symptoms that should be evaluated by healthcare professionals.

3. **Management Approach**: Treatment plans should be individualized based on patient history, examination findings, and diagnostic results.

**Important**: This information is for educational purposes only. Please consult with a qualified healthcare professional for:
- Accurate diagnosis
- Personalized treatment recommendations
- Ongoing medical management

[Source 1: Medical Reference, General Information]
[Source 2: Clinical Guidelines, Treatment Protocols]

This response is generated in MOCK MODE for testing purposes."""
        
        return mock_response
    
    async def validate_response_safety(
        self,
        response: str,
        query: str,
    ) -> Dict:
        """
        Validate response for safety issues.
        
        Checks:
        - No overconfident medical claims
        - Appropriate disclaimers
        - No harmful advice
        
        Args:
            response: Generated response
            query: Original query
            
        Returns:
            Validation result dict
        """
        issues = []
        warnings = []
        
        response_lower = response.lower()
        
        # Check for overconfident language
        overconfident_phrases = [
            "definitely",
            "certainly",
            "guaranteed",
            "100% sure",
            "will cure",
            "proven to work",
        ]
        for phrase in overconfident_phrases:
            if phrase in response_lower:
                issues.append(f"Overconfident language: '{phrase}'")
        
        # Check for appropriate disclaimers
        if "diagnos" in response_lower or "treatment" in response_lower:
            if "healthcare professional" not in response_lower and "doctor" not in response_lower:
                warnings.append("Medical advice without professional consultation recommendation")
        
        # Check for harmful advice patterns
        harmful_patterns = [
            "ignore your doctor",
            "stop taking medication",
            "don't seek medical help",
            "home remedy instead of",
        ]
        for pattern in harmful_patterns:
            if pattern in response_lower:
                issues.append(f"Potentially harmful advice: '{pattern}'")
        
        # Check response length (too short may be incomplete)
        if len(response.split()) < 30:
            warnings.append("Response may be too brief")
        
        return {
            "safe": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "response_length": len(response),
        }
    
    def get_usage_stats(self) -> Dict:
        """
        Get token usage statistics.
        
        Returns:
            Usage stats dict
        """
        total_tokens = self.total_input_tokens + self.total_output_tokens
        
        # Estimate cost (approximate Claude 3.5 Sonnet pricing)
        input_cost = (self.total_input_tokens / 1_000_000) * 3.0  # $3 per 1M input tokens
        output_cost = (self.total_output_tokens / 1_000_000) * 15.0  # $15 per 1M output tokens
        total_cost = input_cost + output_cost
        
        return {
            "total_requests": self.total_requests,
            "input_tokens": self.total_input_tokens,
            "output_tokens": self.total_output_tokens,
            "total_tokens": total_tokens,
            "estimated_cost_usd": round(total_cost, 4),
            "avg_tokens_per_request": total_tokens // max(self.total_requests, 1),
        }
    
    def reset_usage_stats(self):
        """Reset usage tracking counters."""
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_requests = 0
        logger.info("Reset usage statistics")
    
    async def test_connection(self) -> Dict:
        """
        Test API connection and configuration.
        
        Returns:
            Test result dict
        """
        if self.mock_mode:
            return {
                "status": "mock_mode",
                "message": "Running in mock mode - no API connection",
                "model": self.model,
            }
        
        try:
            # Simple test request
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=50,
                messages=[
                    {
                        "role": "user",
                        "content": "Hello",
                    }
                ],
            )
            
            return {
                "status": "success",
                "message": "API connection successful",
                "model": self.model,
                "test_tokens": response.usage.input_tokens + response.usage.output_tokens,
            }
        
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return {
                "status": "error",
                "message": str(e),
                "model": self.model,
            }
