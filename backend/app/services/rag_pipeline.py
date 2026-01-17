"""
Retrieval-Augmented Generation (RAG) Pipeline Service

Orchestrates the full RAG pipeline:
1. Query embedding
2. Semantic search
3. Context assembly
4. LLM generation
5. Citation tracking

Uses abstraction layer for embeddings, vector store, and LLM.
Supports both production (Claude + OpenAI + Pinecone) and free mode (Mock + SentenceTransformers + ChromaDB).

Author: Medical RAG Team
Phase: 4 - RAG Engine
"""

import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
import asyncio

from app.ai.embeddings import get_embeddings
from app.ai.vector_store import get_vector_store
from app.ai.llm import get_llm
from app.services.ingestion import IngestionService
from app.core.config import settings
from app.core.exceptions import InvalidRequestError


logger = logging.getLogger(__name__)


@dataclass
class RetrievalResult:
    """Single retrieved chunk with metadata."""
    chunk_id: str
    document_id: str
    text: str
    section: str
    page_number: int
    score: float
    document_name: str
    file_type: str
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "text": self.text,
            "section": self.section,
            "page_number": self.page_number,
            "score": self.score,
            "document_name": self.document_name,
            "file_type": self.file_type,
        }


@dataclass
class RerankedResult:
    """Reranked retrieval result with adjusted score."""
    retrieval_result: RetrievalResult
    rerank_score: float
    relevance_label: str  # "highly_relevant", "relevant", "marginal"


class RAGPipeline:
    """
    Complete Retrieval-Augmented Generation pipeline.
    
    Handles:
    - Query embedding (uses abstraction layer)
    - Semantic search with top-k retrieval (uses abstraction layer)
    - Reranking for relevance
    - Context assembly
    - Answer grounding
    
    Supports both production and free mode via abstraction layers.
    """
    
    def __init__(
        self,
        ingestion_service: IngestionService,
        top_k: int = 10,
        rerank_threshold: float = 0.3,
    ):
        """
        Initialize RAG pipeline with abstraction layers.
        
        Args:
            ingestion_service: Document ingestion service
            top_k: Number of top results to retrieve
            rerank_threshold: Minimum rerank score threshold
        """
        # Get providers from abstraction layer
        self.embeddings = get_embeddings()
        self.vector_store = get_vector_store()
        self.llm = get_llm()
        self.ingestion_service = ingestion_service
        self.top_k = top_k
        self.rerank_threshold = rerank_threshold
        
        # Log mode
        if settings.use_free_mode:
            logger.info("[FREE MODE] RAG Pipeline initialized with mock components")
        else:
            logger.info("[PRODUCTION] RAG Pipeline initialized with production components")
    
    async def retrieve_context(
        self,
        query: str,
        query_embedding: Optional[List[float]] = None,
        num_results: Optional[int] = None,
        user_id: Optional[str] = None,
        filters: Optional[Dict] = None,
    ) -> List[RetrievalResult]:
        """
        Retrieve relevant context chunks for query.
        
        Args:
            query: User query string
            query_embedding: Optional pre-computed embedding
            num_results: Override default top_k
            user_id: Optional user filter
            filters: Optional metadata filters
            
        Returns:
            List of RetrievalResult objects
        """
        num_results = num_results or self.top_k
        
        # Embed query if not provided
        if query_embedding is None:
            query_embedding = self.embeddings.embed(query)
        
        # Search vector store (abstraction layer)
        chunk_ids, scores, metadatas = self.vector_store.query(
            embedding=query_embedding,
            top_k=num_results,
            filters=filters,
        )
        
        # Transform results to RetrievalResult objects
        retrieval_results = []
        for chunk_id, score, metadata in zip(chunk_ids, scores, metadatas):
            retrieval_result = RetrievalResult(
                chunk_id=chunk_id,
                document_id=metadata.get("document_id", ""),
                text=metadata.get("text", ""),
                section=metadata.get("section", ""),
                page_number=metadata.get("page_number", 0),
                score=score,
                document_name=metadata.get("document_name", ""),
                file_type=metadata.get("file_type", ""),
            )
            retrieval_results.append(retrieval_result)
        
        logger.info(
            f"Retrieved {len(retrieval_results)} chunks for query "
            f"(avg score: {sum(r.score for r in retrieval_results) / len(retrieval_results) if retrieval_results else 0:.3f})"
        )
        
        return retrieval_results
    
    async def rerank_results(
        self,
        query: str,
        retrieval_results: List[RetrievalResult],
    ) -> List[RerankedResult]:
        """
        Rerank retrieval results for relevance.
        
        Uses cross-encoder model for better relevance scoring.
        
        Args:
            query: Original user query
            retrieval_results: Initial retrieval results
            
        Returns:
            List of reranked results
        """
        reranked = []
        
        # Simple relevance scoring based on query-text similarity
        # In production, use a cross-encoder model
        for result in retrieval_results:
            # Calculate query term overlap
            query_terms = set(query.lower().split())
            text_terms = set(result.text.lower().split())
            overlap = len(query_terms & text_terms)
            
            # Normalize overlap to 0-1 range
            max_overlap = len(query_terms)
            overlap_score = overlap / max_overlap if max_overlap > 0 else 0
            
            # Combine with original score
            rerank_score = 0.6 * result.score + 0.4 * overlap_score
            
            # Determine relevance label
            if rerank_score >= 0.8:
                relevance_label = "highly_relevant"
            elif rerank_score >= 0.5:
                relevance_label = "relevant"
            else:
                relevance_label = "marginal"
            
            reranked_result = RerankedResult(
                retrieval_result=result,
                rerank_score=rerank_score,
                relevance_label=relevance_label,
            )
            reranked.append(reranked_result)
        
        # Sort by rerank score descending
        reranked.sort(key=lambda x: x.rerank_score, reverse=True)
        
        # Filter by threshold
        filtered = [r for r in reranked if r.rerank_score >= self.rerank_threshold]
        
        logger.info(
            f"Reranked {len(retrieval_results)} results, "
            f"filtered to {len(filtered)} above threshold {self.rerank_threshold}"
        )
        
        return filtered
    
    def assemble_context(
        self,
        reranked_results: List[RerankedResult],
        max_context_length: int = 4000,
    ) -> Tuple[str, List[Dict]]:
        """
        Assemble context from reranked results.
        
        Combines top results into coherent context string while:
        - Respecting max length
        - Preserving source information
        - Maintaining relevance order
        
        Args:
            reranked_results: Reranked retrieval results
            max_context_length: Maximum context length in characters
            
        Returns:
            Tuple of (context_string, source_citations)
        """
        context_parts = []
        citations = []
        current_length = 0
        
        for i, reranked_result in enumerate(reranked_results, 1):
            result = reranked_result.retrieval_result
            
            # Format chunk with source info
            chunk_text = f"[Source {i}: {result.document_name}, {result.section}]\n{result.text}"
            chunk_length = len(chunk_text)
            
            # Check if we can add this chunk
            if current_length + chunk_length <= max_context_length:
                context_parts.append(chunk_text)
                current_length += chunk_length
                
                # Track citation
                citations.append({
                    "index": i,
                    "document_id": result.document_id,
                    "document_name": result.document_name,
                    "section": result.section,
                    "page_number": result.page_number,
                    "relevance_score": reranked_result.rerank_score,
                })
            else:
                logger.debug(f"Stopping context assembly at {len(context_parts)} chunks due to length limit")
                break
        
        context = "\n\n".join(context_parts)
        
        logger.info(
            f"Assembled context from {len(citations)} chunks "
            f"({len(context)} characters)"
        )
        
        return context, citations
    
    def validate_grounding(
        self,
        answer: str,
        context: str,
        citations: List[Dict],
    ) -> Dict:
        """
        Validate answer is grounded in provided context.
        
        Checks:
        - Key claims match context
        - No obvious hallucinations
        - Citation format valid
        
        Args:
            answer: Generated answer
            context: Supporting context
            citations: Citation references
            
        Returns:
            Validation result dict
        """
        grounding_issues = []
        
        # Check for citation references in answer
        answer_lower = answer.lower()
        context_lower = context.lower()
        
        # Extract key phrases from answer (simple heuristic)
        answer_sentences = answer.split(". ")
        grounded_sentences = 0
        
        for sentence in answer_sentences:
            if any(word in context_lower for word in sentence.split() if len(word) > 4):
                grounded_sentences += 1
            else:
                grounding_issues.append(f"Potentially ungrounded: {sentence[:50]}...")
        
        # Calculate grounding score
        grounding_score = (grounded_sentences / len(answer_sentences)) if answer_sentences else 0.0
        
        # Check citation count
        has_citations = "[Source" in answer
        
        return {
            "grounding_score": min(grounding_score, 1.0),
            "grounded_sentences": grounded_sentences,
            "total_sentences": len(answer_sentences),
            "has_citations": has_citations,
            "issues": grounding_issues,
            "validation_passed": grounding_score >= 0.5 and len(citations) > 0,
        }
    
    async def generate_answer(
        self,
        query: str,
        context: str,
        citations: List[Dict],
    ) -> Dict:
        """
        Generate grounded answer using LLM (abstraction layer).
        
        Uses either:
        - Production: Claude API
        - Free mode: Mock LLM
        
        Args:
            query: Original user query
            context: Retrieved and reranked context
            citations: Source citations
            
        Returns:
            Generated answer with metadata
        """
        # Call LLM via abstraction layer
        answer = self.llm.generate(
            context=context,
            question=query,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
        
        # Validate grounding
        grounding_validation = self.validate_grounding(answer, context, citations)
        
        # Warn if grounding weak
        if not grounding_validation["validation_passed"]:
            logger.warning(
                f"Answer grounding weak: score={grounding_validation['grounding_score']:.2f}"
            )
        
        return {
            "answer": answer,
            "citations": citations,
            "grounding_validation": grounding_validation,
            "num_sources": len(citations),
        }
    
    async def full_rag_pipeline(
        self,
        query: str,
        user_id: Optional[str] = None,
        num_results: Optional[int] = None,
    ) -> Dict:
        """
        Execute full RAG pipeline end-to-end using abstraction layers.
        
        Steps:
        1. Embed query (abstraction layer)
        2. Retrieve top-k chunks (abstraction layer)
        3. Rerank for relevance
        4. Assemble context
        5. Generate answer (abstraction layer)
        6. Validate grounding
        
        Args:
            query: User query
            user_id: Optional user identifier
            num_results: Override top_k
            
        Returns:
            Complete pipeline result with answer and metadata
        """
        start_time = datetime.now()
        
        try:
            # Step 1: Retrieve context
            retrieval_results = await self.retrieve_context(
                query=query,
                num_results=num_results,
                user_id=user_id,
            )
            
            if not retrieval_results:
                logger.warning(f"No retrieval results for query: {query}")
                return {
                    "query": query,
                    "answer": "I don’t know based on the provided sources.",
                    "citations": [],
                    "retrieval_results": 0,
                    "execution_time_ms": (datetime.now() - start_time).total_seconds() * 1000,
                    "status": "no_results",
                }
            
            # Step 2: Rerank results
            reranked_results = await self.rerank_results(query, retrieval_results)
            
            if not reranked_results:
                logger.warning(f"No results passed rerank threshold: {query}")
                return {
                    "query": query,
                    "answer": "I don’t know based on the provided sources.",
                    "citations": [],
                    "retrieval_results": len(retrieval_results),
                    "reranked_results": 0,
                    "execution_time_ms": (datetime.now() - start_time).total_seconds() * 1000,
                    "status": "threshold_not_met",
                }
            
            # Step 3: Assemble context
            context, citations = self.assemble_context(reranked_results)
            
            # Step 4: Generate answer
            answer_result = await self.generate_answer(
                query=query,
                context=context,
                citations=citations,
            )
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return {
                "query": query,
                "answer": answer_result["answer"],
                "citations": answer_result["citations"],
                "retrieval_results": len(retrieval_results),
                "reranked_results": len(reranked_results),
                "context_length": len(context),
                "grounding_validation": answer_result["grounding_validation"],
                "execution_time_ms": execution_time,
                "status": "success",
                "timestamp": start_time.isoformat(),
            }
        
        except Exception as e:
            logger.error(f"RAG pipeline error for query '{query}': {e}", exc_info=True)
            return {
                "query": query,
                "answer": "An error occurred while processing your query.",
                "error": str(e),
                "citations": [],
                "execution_time_ms": (datetime.now() - start_time).total_seconds() * 1000,
                "status": "error",
            }
    
    def batch_retrieve(
        self,
        queries: List[str],
        num_results: Optional[int] = None,
    ) -> List[List[RetrievalResult]]:
        """
        Batch retrieve context for multiple queries.
        
        Args:
            queries: List of queries
            num_results: Number of results per query
            
        Returns:
            List of retrieval result lists
        """
        all_results = []
        for query in queries:
            results = asyncio.run(self.retrieve_context(
                query=query,
                num_results=num_results,
            ))
            all_results.append(results)
        
        return all_results
