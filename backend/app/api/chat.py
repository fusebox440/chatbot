"""
Chat API Endpoints

REST API for medical RAG chatbot interactions.

Endpoints:
- POST /api/chat/query - Single query
- POST /api/chat/conversation - Multi-turn conversation
- GET /api/chat/history/{session_id} - Conversation history
- GET /api/chat/health - Health check

Author: Medical RAG Team
Phase: 4 - RAG Engine
"""

import logging
from typing import Optional, List
from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Depends, Body
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_authentication, get_current_user_optional
from app.models.user import User
from app.services.query_processor import QueryProcessor, QueryType
from app.services.rag_pipeline import RAGPipeline
from app.services.llm_service import LLMService
from app.services.citation_service import CitationService
from app.services.vector_db import PineconeVectorDB
from app.services.ingestion import IngestionService
from data_ingestion.embedder import EmbeddingService
from app.core.prompt_templates import PromptStyle


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])


# Pydantic models for request/response
class ChatQueryRequest(BaseModel):
    """Single query request."""
    query: str = Field(..., min_length=3, max_length=500, description="User query")
    user_id: Optional[str] = Field(None, description="Optional user identifier")
    style: Optional[str] = Field("detailed", description="Response style: concise, detailed, educational, clinical")
    num_results: Optional[int] = Field(10, ge=1, le=50, description="Number of retrieval results")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What are the symptoms of diabetes?",
                "user_id": "user_123",
                "style": "detailed",
                "num_results": 10
            }
        }


class ConversationMessage(BaseModel):
    """Message in conversation."""
    role: str = Field(..., description="Message role: user or assistant")
    content: str = Field(..., description="Message content")
    timestamp: Optional[str] = Field(None, description="Message timestamp")


class ConversationRequest(BaseModel):
    """Conversation request with history."""
    query: str = Field(..., min_length=3, max_length=500, description="Current query")
    session_id: Optional[str] = Field(None, description="Conversation session ID")
    history: List[ConversationMessage] = Field(default=[], description="Previous messages")
    user_id: Optional[str] = Field(None, description="User identifier")
    style: Optional[str] = Field("detailed", description="Response style")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "How is it treated?",
                "session_id": "conv_abc123",
                "history": [
                    {
                        "role": "user",
                        "content": "What is diabetes?",
                        "timestamp": "2024-01-01T10:00:00Z"
                    },
                    {
                        "role": "assistant",
                        "content": "Diabetes is a chronic condition...",
                        "timestamp": "2024-01-01T10:00:05Z"
                    }
                ],
                "user_id": "user_123",
                "style": "detailed"
            }
        }


class ChatResponse(BaseModel):
    """Chat response."""
    query: str
    answer: str
    citations: List[dict]
    query_type: Optional[str] = None
    is_emergency: Optional[bool] = None
    metadata: dict
    session_id: Optional[str] = None
    timestamp: str


class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: str
    services: dict
    timestamp: str


# Initialize services (singleton pattern)
_query_processor = None
_rag_pipeline = None
_llm_service = None
_citation_service = None


def get_query_processor() -> QueryProcessor:
    """Get or create query processor instance."""
    global _query_processor
    if _query_processor is None:
        _query_processor = QueryProcessor()
    return _query_processor


def get_llm_service() -> LLMService:
    """Get or create LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


def get_citation_service() -> CitationService:
    """Get or create citation service instance."""
    global _citation_service
    if _citation_service is None:
        _citation_service = CitationService()
    return _citation_service


def get_rag_pipeline(db: Session = Depends(get_db)) -> RAGPipeline:
    """Get or create RAG pipeline instance."""
    global _rag_pipeline
    if _rag_pipeline is None:
        vector_db = PineconeVectorDB()
        embedding_service = EmbeddingService()
        ingestion_service = IngestionService(db, vector_db, embedding_service)
        _rag_pipeline = RAGPipeline(
            vector_db=vector_db,
            embedding_service=embedding_service,
            ingestion_service=ingestion_service,
        )
    return _rag_pipeline


@router.post("/query", response_model=ChatResponse)
async def chat_query(
    request: ChatQueryRequest,
    current_user: User = Depends(require_authentication),
    db: Session = Depends(get_db),
):
    """
    Process a single medical query.
    
    Steps:
    1. Process and validate query
    2. Execute RAG pipeline (retrieve, rerank, generate)
    3. Validate grounding and citations
    4. Return structured response
    """
    try:
        # Get services
        query_processor = get_query_processor()
        rag_pipeline = get_rag_pipeline(db)
        llm_service = get_llm_service()
        citation_service = get_citation_service()
        
        logger.info(f"Processing query: {request.query[:50]}...")
        
        # Step 1: Process query
        query_result = query_processor.process_query(
            query=request.query,
            user_id=request.user_id,
        )
        
        # Check for emergency
        if query_result["is_emergency"]:
            logger.warning(f"Emergency detected: {request.query}")
            return ChatResponse(
                query=request.query,
                answer="⚠️ **EMERGENCY ALERT**: Your query suggests a potential medical emergency. Please call emergency services (911) or go to the nearest emergency room immediately. Do not wait for additional information.",
                citations=[],
                query_type=query_result["query_type"],
                is_emergency=True,
                metadata={
                    "emergency_type": "general",
                    "processing_time_ms": 0,
                },
                timestamp=datetime.now().isoformat(),
            )
        
        # Step 2: Execute RAG pipeline
        style = PromptStyle(request.style) if request.style else PromptStyle.DETAILED
        
        result = await rag_pipeline.full_rag_pipeline(
            query=query_result["normalized_query"],
            user_id=request.user_id,
            num_results=request.num_results,
        )
        
        # Step 3: Extract and validate citations
        extracted_citations = citation_service.extract_citations(result["answer"])
        
        # Step 4: Validate grounding
        grounding_result = citation_service.validate_grounding(
            response=result["answer"],
            context_sources=result.get("citations", []),
            extracted_citations=extracted_citations,
        )
        
        # Step 5: Check for hallucinations
        hallucination_check = citation_service.detect_hallucinations(
            response=result["answer"],
            context_sources=result.get("citations", []),
        )
        
        logger.info(
            f"Query processed successfully: "
            f"{result['retrieval_results']} retrieved, "
            f"{result['reranked_results']} reranked, "
            f"{len(extracted_citations)} citations"
        )
        
        return ChatResponse(
            query=request.query,
            answer=result["answer"],
            citations=result["citations"],
            query_type=query_result["query_type"],
            is_emergency=False,
            metadata={
                "processing_time_ms": result["execution_time_ms"],
                "retrieval_results": result["retrieval_results"],
                "reranked_results": result["reranked_results"],
                "context_length": result["context_length"],
                "grounding_validation": grounding_result,
                "hallucination_check": hallucination_check,
                "query_metadata": query_result["metadata"],
            },
            timestamp=result["timestamp"],
        )
    
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process query: {str(e)}"
        )


@router.post("/conversation", response_model=ChatResponse)
async def chat_conversation(
    request: ConversationRequest,
    current_user: User = Depends(require_authentication),
    db: Session = Depends(get_db),
):
    """
    Process query in conversation context.
    
    Maintains conversation history for context-aware responses.
    """
    try:
        # Get services
        query_processor = get_query_processor()
        rag_pipeline = get_rag_pipeline(db)
        llm_service = get_llm_service()
        citation_service = get_citation_service()
        
        # Generate or use session ID
        session_id = request.session_id or f"conv_{uuid4().hex[:12]}"
        
        logger.info(f"Processing conversation query (session: {session_id}): {request.query[:50]}...")
        
        # Process query
        query_result = query_processor.process_query(
            query=request.query,
            user_id=request.user_id,
        )
        
        # Check for emergency
        if query_result["is_emergency"]:
            return ChatResponse(
                query=request.query,
                answer="⚠️ **EMERGENCY ALERT**: Please call emergency services immediately.",
                citations=[],
                query_type=query_result["query_type"],
                is_emergency=True,
                session_id=session_id,
                metadata={"emergency": True},
                timestamp=datetime.now().isoformat(),
            )
        
        # Execute RAG pipeline with conversation context
        retrieval_results = await rag_pipeline.retrieve_context(
            query=query_result["normalized_query"],
            user_id=request.user_id,
        )
        
        # Rerank
        reranked_results = await rag_pipeline.rerank_results(
            query=query_result["normalized_query"],
            retrieval_results=retrieval_results,
        )
        
        # Assemble context
        context, citations = rag_pipeline.assemble_context(reranked_results)
        
        # Convert history to dict format
        history_dicts = [
            {"role": msg.role, "content": msg.content}
            for msg in request.history
        ]
        
        # Generate answer with conversation context
        style = PromptStyle(request.style) if request.style else PromptStyle.DETAILED
        answer = await llm_service.generate_with_conversation(
            query=query_result["normalized_query"],
            context=context,
            citations=citations,
            conversation_history=history_dicts,
            style=style,
        )
        
        # Validate
        extracted_citations = citation_service.extract_citations(answer)
        grounding_result = citation_service.validate_grounding(
            response=answer,
            context_sources=citations,
            extracted_citations=extracted_citations,
        )
        
        logger.info(f"Conversation query processed (session: {session_id})")
        
        return ChatResponse(
            query=request.query,
            answer=answer,
            citations=citations,
            query_type=query_result["query_type"],
            is_emergency=False,
            session_id=session_id,
            metadata={
                "retrieval_results": len(retrieval_results),
                "reranked_results": len(reranked_results),
                "grounding_validation": grounding_result,
                "conversation_length": len(request.history),
            },
            timestamp=datetime.now().isoformat(),
        )
    
    except Exception as e:
        logger.error(f"Error processing conversation: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process conversation: {str(e)}"
        )


@router.get("/health", response_model=HealthCheckResponse)
async def health_check(
    current_user: User = Depends(get_current_user_optional)
):
    """
    Check health status of all RAG services.
    
    Returns status of:
    - Query processor
    - Vector database
    - LLM service
    - Embedding service
    """
    try:
        services_status = {}
        
        # Check query processor
        try:
            query_processor = get_query_processor()
            test_result = query_processor.process_query("test query")
            services_status["query_processor"] = "operational"
        except Exception as e:
            services_status["query_processor"] = f"error: {str(e)}"
        
        # Check LLM service
        try:
            llm_service = get_llm_service()
            test_result = await llm_service.test_connection()
            services_status["llm_service"] = test_result["status"]
        except Exception as e:
            services_status["llm_service"] = f"error: {str(e)}"
        
        # Check vector DB
        try:
            vector_db = PineconeVectorDB()
            stats = vector_db.get_index_stats()
            services_status["vector_db"] = "operational" if stats else "error"
        except Exception as e:
            services_status["vector_db"] = f"error: {str(e)}"
        
        # Check embedding service
        try:
            embedding_service = EmbeddingService()
            test_embedding = embedding_service.embed_query("test")
            services_status["embedding_service"] = "operational" if len(test_embedding) > 0 else "error"
        except Exception as e:
            services_status["embedding_service"] = f"error: {str(e)}"
        
        # Overall status
        all_operational = all(
            status == "operational" or status == "mock_mode"
            for status in services_status.values()
        )
        
        overall_status = "healthy" if all_operational else "degraded"
        
        return HealthCheckResponse(
            status=overall_status,
            services=services_status,
            timestamp=datetime.now().isoformat(),
        )
    
    except Exception as e:
        logger.error(f"Health check error: {e}", exc_info=True)
        raise HTTPException(
            status_code=503,
            detail=f"Health check failed: {str(e)}"
        )


@router.get("/stats")
async def get_stats(
    current_user: User = Depends(require_authentication)
):
    """
    Get usage statistics.
    
    Returns:
    - LLM usage stats
    - Query counts
    - Performance metrics
    """
    try:
        llm_service = get_llm_service()
        usage_stats = llm_service.get_usage_stats()
        
        return {
            "llm_usage": usage_stats,
            "timestamp": datetime.now().isoformat(),
        }
    
    except Exception as e:
        logger.error(f"Stats error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get stats: {str(e)}"
        )
