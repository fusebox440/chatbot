"""
Prompt Templates and Construction

Manages prompt templates for medical RAG with:
- System role definition
- Context formatting
- Citation inclusion
- Safety guardrails
- Query handling

Author: Medical RAG Team
Phase: 4 - RAG Engine
"""

from typing import Dict, List, Optional
from enum import Enum
import json


class PromptStyle(Enum):
    """Prompt style options."""
    CONCISE = "concise"        # Short, direct answers
    DETAILED = "detailed"      # Comprehensive explanations
    EDUCATIONAL = "educational"  # Teaching-oriented
    CLINICAL = "clinical"      # Medical professional tone


class PromptTemplate:
    """
    Manages prompt templates for medical RAG.
    
    Handles:
    - System role prompts
    - Context formatting
    - Safety instructions
    - Citation requirements
    - Response guidelines
    """
    
    # System role template
    SYSTEM_ROLE = """You are an expert medical AI assistant with deep knowledge of healthcare, diseases, treatments, and medical procedures.

Your responsibilities:
1. Provide accurate, evidence-based medical information
2. Ground all answers in the provided context
3. Include citations for sources
4. Clearly state limitations and uncertainties
5. Never recommend specific diagnoses without proper context
6. Recommend consulting healthcare professionals for diagnosis/treatment
7. Flag emergencies appropriately

Tone: Professional, empathetic, medically accurate
Audience: General public and healthcare professionals
Response length: Balanced (not too short, not excessive)"""
    
    # Base RAG prompt template
    RAG_PROMPT_TEMPLATE = """<context>
{context}
</context>

<question>
{question}
</question>

<instructions>
- Base your answer ONLY on the provided context
- If the answer is not in the context, say "I don’t know…"
- Include citations in the format: [Source N: Document Name, Section]
- Be specific and evidence-based
- For medical conditions: explain what it is, symptoms, causes, treatment options
- For treatments: explain how it works, effectiveness, side effects, alternatives
- For medications: explain purpose, dosage considerations, interactions, side effects
- Always recommend consulting healthcare professionals for personal medical decisions
- If multiple sources provide different information, reconcile or note the differences
- Mark any information as preliminary or controversial if applicable
</instructions>

<sources>
{sources_list}
</sources>

Provide a comprehensive, well-structured answer:"""
    
    # Emergency response template
    EMERGENCY_TEMPLATE = """⚠️ EMERGENCY ALERT

Your query suggests a potential medical emergency. {emergency_description}

**IMMEDIATE ACTIONS:**
1. Call emergency services (911 in US) or go to nearest emergency room
2. Do not wait for additional information
3. Describe your symptoms to emergency personnel

**While waiting for emergency services:**
{emergency_steps}

The information below is for general understanding only. It is NOT a substitute for emergency medical care.

---

{response}"""
    
    # Safety guardrails
    SAFETY_GUARDRAILS = """
SAFETY CONSTRAINTS:
1. DO NOT provide diagnosis for specific symptoms without context
2. DO NOT recommend specific medications or dosages
3. DO NOT suggest stopping/changing medications
4. DO NOT promise cures or guaranteed outcomes
5. DO NOT provide information that contradicts established medical guidelines
6. DO recommend consulting with healthcare professionals
7. DO include relevant disclaimers for serious conditions
8. DO prioritize user safety over comprehensive information"""
    
    # Citation format examples
    CITATION_EXAMPLES = """
CITATION EXAMPLES:
- [Source 1: Mayo Clinic - Diabetes Overview]
- [Source 2: JAMA - Hypertension Management, Page 15]
- [Source 3: Patient Guide - Treatment Options]
- [Source 4: NIH - COVID-19 Prevention]

Format: [Source N: Document Name, Section/Topic, Optional Page]
Place citations after the relevant claim."""
    
    def __init__(self):
        """Initialize prompt templates."""
        self.style = PromptStyle.DETAILED
    
    def build_rag_prompt(
        self,
        question: str,
        context: str,
        citations: List[Dict],
        style: Optional[PromptStyle] = None,
    ) -> Dict[str, str]:
        """
        Build complete RAG prompt with system and user messages.
        
        Args:
            question: User's question
            context: Retrieved context
            citations: List of source citations
            style: Optional style override
            
        Returns:
            Dict with system_prompt and user_prompt
        """
        style = style or self.style
        
        # Format sources list
        sources_list = self._format_sources(citations)
        
        # Build user prompt
        user_prompt = self.RAG_PROMPT_TEMPLATE.format(
            context=context,
            question=question,
            sources_list=sources_list,
        )
        
        # Adjust system prompt based on style
        system_prompt = self._style_system_prompt(style)
        
        return {
            "system": system_prompt,
            "user": user_prompt,
        }
    
    def build_emergency_prompt(
        self,
        question: str,
        context: str,
        emergency_type: str,
    ) -> Dict[str, str]:
        """
        Build emergency response prompt.
        
        Args:
            question: User's question
            context: Retrieved context
            emergency_type: Type of emergency
            
        Returns:
            Dict with system and user prompts
        """
        # Emergency-specific instructions
        emergency_description, emergency_steps = self._get_emergency_guidance(emergency_type)
        
        # Build RAG response
        rag_prompt_content = self.RAG_PROMPT_TEMPLATE.format(
            context=context,
            question=question,
            sources_list="",
        )
        
        # Wrap in emergency template
        user_prompt = self.EMERGENCY_TEMPLATE.format(
            emergency_description=emergency_description,
            emergency_steps=emergency_steps,
            response=rag_prompt_content,
        )
        
        return {
            "system": self.SYSTEM_ROLE,
            "user": user_prompt,
        }
    
    def build_conversation_prompt(
        self,
        question: str,
        context: str,
        citations: List[Dict],
        conversation_history: List[Dict],
        style: Optional[PromptStyle] = None,
    ) -> Dict[str, str]:
        """
        Build prompt for ongoing conversation.
        
        Includes conversation history for context.
        
        Args:
            question: Current question
            context: Retrieved context
            citations: Source citations
            conversation_history: List of previous messages
            style: Optional style override
            
        Returns:
            Dict with system and user prompts
        """
        # Build conversation context
        conv_context = self._format_conversation_history(conversation_history)
        
        style = style or self.style
        system_prompt = self._style_system_prompt(style)
        
        # Format sources
        sources_list = self._format_sources(citations)
        
        # Build user prompt with conversation context
        user_prompt = f"""Previous conversation:
{conv_context}

Current question:
{question}

<context>
{context}
</context>

<instructions>
- Reference previous conversation if relevant
- Maintain consistency with earlier statements
- Ground answer in provided context
- Include citations
- For follow-up questions, provide progressive detail
</instructions>

<sources>
{sources_list}
</sources>

Response:"""
        
        return {
            "system": system_prompt,
            "user": user_prompt,
        }
    
    def build_clarification_prompt(
        self,
        question: str,
        context: str,
        citations: List[Dict],
        ambiguities: List[str],
    ) -> Dict[str, str]:
        """
        Build prompt for asking clarifying questions.
        
        Used when query is ambiguous or needs specificity.
        
        Args:
            question: Unclear question
            context: Retrieved context
            citations: Source citations
            ambiguities: List of ambiguous elements
            
        Returns:
            Dict with system and user prompts
        """
        ambiguity_text = "\n".join(f"- {a}" for a in ambiguities)
        
        system_prompt = self.SYSTEM_ROLE
        
        user_prompt = f"""The following question has some ambiguities:
{question}

Potential ambiguities:
{ambiguity_text}

Based on the provided context, offer the most helpful interpretation and provide your best answer:

<context>
{context}
</context>

Response format:
1. State your interpretation of the question
2. Provide answer based on that interpretation
3. Note alternative interpretations if relevant"""
        
        return {
            "system": system_prompt,
            "user": user_prompt,
        }
    
    def _format_sources(self, citations: List[Dict]) -> str:
        """
        Format citations for inclusion in prompt.
        
        Args:
            citations: List of citation dicts
            
        Returns:
            Formatted sources text
        """
        if not citations:
            return "No sources provided"
        
        sources = []
        for i, citation in enumerate(citations, 1):
            source = f"[Source {i}]: {citation.get('document_name', 'Unknown')}"
            if citation.get('section'):
                source += f", {citation['section']}"
            if citation.get('page_number'):
                source += f", Page {citation['page_number']}"
            source += f" (Relevance: {citation.get('relevance_score', 0):.2f})"
            sources.append(source)
        
        return "\n".join(sources)
    
    def _format_conversation_history(self, history: List[Dict]) -> str:
        """
        Format conversation history for context.
        
        Args:
            history: List of message dicts with 'role' and 'content'
            
        Returns:
            Formatted conversation
        """
        if not history:
            return "No previous conversation"
        
        lines = []
        for msg in history[-5:]:  # Last 5 messages for context
            role = msg.get("role", "unknown").upper()
            content = msg.get("content", "")
            lines.append(f"{role}: {content}")
        
        return "\n".join(lines)
    
    def _style_system_prompt(self, style: PromptStyle) -> str:
        """
        Customize system prompt based on style.
        
        Args:
            style: Prompt style
            
        Returns:
            Customized system prompt
        """
        base_prompt = self.SYSTEM_ROLE
        
        style_additions = {
            PromptStyle.CONCISE: "\n\nPreference: Keep responses concise and direct. Avoid unnecessary details.",
            PromptStyle.DETAILED: "\n\nPreference: Provide comprehensive, detailed explanations with full context.",
            PromptStyle.EDUCATIONAL: "\n\nPreference: Structure answers for learning. Explain concepts clearly. Provide background when needed.",
            PromptStyle.CLINICAL: "\n\nPreference: Use medical terminology. Structure like clinical notes. Target healthcare professionals.",
        }
        
        return base_prompt + style_additions.get(style, "")
    
    def _get_emergency_guidance(self, emergency_type: str) -> tuple:
        """
        Get emergency-specific guidance.
        
        Args:
            emergency_type: Type of emergency
            
        Returns:
            Tuple of (description, action_steps)
        """
        guidance = {
            "chest_pain": (
                "Chest pain can indicate serious cardiac conditions.",
                "1. Stop current activity\n2. Chew aspirin if available\n3. Call emergency services immediately\n4. Monitor breathing"
            ),
            "difficulty_breathing": (
                "Respiratory distress is a medical emergency.",
                "1. Sit upright\n2. Try to breathe slowly and deeply\n3. Call emergency services\n4. Use rescue inhaler if available"
            ),
            "severe_bleeding": (
                "Uncontrolled bleeding requires immediate medical attention.",
                "1. Apply direct pressure with clean cloth\n2. Elevate injured area\n3. Call emergency services\n4. Do not remove embedded objects"
            ),
            "unconsciousness": (
                "Loss of consciousness is a medical emergency.",
                "1. Call emergency services\n2. Check for responsiveness\n3. Position on side if breathing\n4. Do not move neck/spine"
            ),
            "allergic_reaction": (
                "Severe allergic reactions can rapidly worsen.",
                "1. Use epinephrine auto-injector if available\n2. Call emergency services\n3. Monitor breathing\n4. Lie down with legs elevated"
            ),
        }
        
        return guidance.get(
            emergency_type,
            ("This appears to be a medical emergency.", "1. Call emergency services\n2. Stay calm\n3. Follow operator instructions")
        )
    
    def validate_response(
        self,
        response: str,
        citations: List[Dict],
        style: PromptStyle = PromptStyle.DETAILED,
    ) -> Dict:
        """
        Validate response meets quality standards.
        
        Checks:
        - Contains citations
        - Appropriate length for style
        - No prohibited language
        - Properly grounded
        
        Args:
            response: Generated response
            citations: Associated citations
            style: Expected style
            
        Returns:
            Validation result dict
        """
        issues = []
        warnings = []
        
        # Check for citations
        if not citations:
            issues.append("No citations provided")
        elif "[Source" not in response:
            warnings.append("Response mentions no sources")
        
        # Check length appropriateness
        word_count = len(response.split())
        if style == PromptStyle.CONCISE and word_count > 300:
            warnings.append("Response longer than expected for concise style")
        elif style == PromptStyle.DETAILED and word_count < 150:
            warnings.append("Response shorter than expected for detailed style")
        
        # Check for prohibited language
        prohibited_phrases = [
            "i'm 100% sure",
            "guaranteed cure",
            "will definitely",
            "without a doubt",
        ]
        for phrase in prohibited_phrases:
            if phrase.lower() in response.lower():
                issues.append(f"Contains overconfident language: '{phrase}'")
        
        # Check for required disclaimers for serious conditions
        serious_conditions = ["cancer", "heart disease", "stroke", "diabetes"]
        response_lower = response.lower()
        if any(cond in response_lower for cond in serious_conditions):
            if "healthcare professional" not in response_lower and "doctor" not in response_lower:
                warnings.append("Serious condition mentioned without professional consultation recommendation")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "word_count": word_count,
            "has_citations": "[Source" in response and len(citations) > 0,
        }
