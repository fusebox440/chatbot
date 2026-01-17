# RAG PIPELINE DETAILED WORKFLOW

**Medical RAG Chatbot - Retrieval-Augmented Generation Pipeline**

---

## TABLE OF CONTENTS

1. [Pipeline Overview](#pipeline-overview)
2. [Detailed Flow](#detailed-flow)
3. [Component Specifications](#component-specifications)
4. [Performance Optimization](#performance-optimization)
5. [Error Handling](#error-handling)

---

## PIPELINE OVERVIEW

### What is RAG?

RAG (Retrieval-Augmented Generation) is a technique that combines:
1. **Retrieval**: Finding relevant documents/chunks from a database
2. **Augmentation**: Using those documents to enhance the prompt
3. **Generation**: Creating an answer using an LLM with the augmented context

### Why RAG for Medical?

- **Accuracy**: Answers grounded in medical documents, not hallucinations
- **Traceability**: Every answer includes source citations
- **Compliance**: Audit trail for HIPAA compliance
- **Domain Control**: Only uses your authorized medical documents
- **Freshness**: Easily update with new clinical guidelines

### Medical Constraints

Unlike general Q&A, medical RAG has strict requirements:
- **Citation Required**: Every statement must be sourced
- **Conservative**: Err on side of caution for patient safety
- **Specialized Vocabulary**: Medical terminology requires domain awareness
- **Up-to-date**: Clinical protocols change frequently
- **Regulatory**: Must comply with healthcare regulations

---

## DETAILED FLOW

### User Query Arrives

```
INPUT:
User: "What are the clinical protocols for treating pediatric pneumonia in 3-5 year olds?"
SessionID: "sess_abc123"
UserID: "user_123"
Timestamp: 2024-01-13T10:30:00Z

METADATA:
User Role: clinician
User Department: pediatrics
User Permissions: [documents_upload, query, view_own_citations]
```

### Stage 1: Query Preprocessing

**Responsible**: Backend API endpoint (`POST /api/chat`)

```python
def preprocess_query(query: str) -> ProcessedQuery:
    """
    1. Validate input
    2. Normalize text
    3. Extract medical entities
    4. Check user permissions
    """
    
    # STEP 1: Input Validation
    if len(query) > 1000:
        raise InvalidRequestError("Query too long")
    
    # STEP 2: Text Normalization
    normalized = query.lower().strip()
    # "PNEUMONIA" → "pneumonia"
    # Extra spaces removed
    
    # STEP 3: Entity Extraction (optional)
    # Entities: {"disease": "pneumonia", "age_group": "3-5 years"}
    entities = extract_medical_entities(query)
    
    # STEP 4: Permission Check
    if not user.has_permission("query"):
        raise AuthorizationError("Cannot submit queries")
    
    return ProcessedQuery(
        text=normalized,
        entities=entities,
        user_id=user.id,
        original_query=query
    )

# OUTPUT:
# ProcessedQuery(
#   text="what are the clinical protocols for treating pediatric pneumonia in 3-5 year olds?",
#   entities={"disease": "pneumonia", "age_group": "3-5", "patient_type": "pediatric"},
#   user_id="user_123"
# )
```

### Stage 2: Query Embedding

**Responsible**: Embedding Service

```python
def embed_query(query: str, embedding_service: EmbeddingService) -> Embedding:
    """
    Convert query text → 3072-dimensional vector
    Using: OpenAI text-embedding-3-large
    """
    
    # STEP 1: Check cache (Redis)
    cache_key = f"embedding:{hash(query)}"
    cached = redis.get(cache_key)
    if cached:
        logging.info(f"Cache hit for query embedding")
        return cached
    
    # STEP 2: Call OpenAI API
    response = openai.embeddings.create(
        input=query,
        model="text-embedding-3-large",  # 3072 dimensions
        encoding_format="float"
    )
    
    # STEP 3: Extract embedding vector
    embedding_vector = response.data[0].embedding
    # Shape: (3072,) - list of floats from -1.0 to 1.0
    
    # STEP 4: Cache result (TTL: 24 hours)
    redis.setex(
        cache_key,
        86400,
        json.dumps(embedding_vector)
    )
    
    return embedding_vector

# OUTPUT:
# [
#   0.0234, -0.1523, 0.4532, ..., 0.0892
#   (3072 dimensions total)
# ]

# COST:
# $0.00002 per 1K tokens
# Average query: ~20 tokens = $0.0000004
```

### Stage 3: Semantic Search (Vector DB)

**Responsible**: Vector DB Service (Pinecone)

```python
def semantic_search(
    query_embedding: List[float],
    user_id: str,
    top_k: int = 10
) -> List[RetrievedChunk]:
    """
    Find similar chunks in Pinecone vector database
    Using: Approximate Nearest Neighbor (ANN) search
    """
    
    # STEP 1: Build search request with filters
    search_request = {
        "vector": query_embedding,
        "top_k": top_k,  # Retrieve top 10
        "namespace": f"user_{user_id}",  # User-specific namespace
        "filter": {
            "document_status": {"$eq": "indexed"},
            "access_level": {"$in": ["public", "user"]},
            "created_at": {"$gte": (now - 365*24*3600)}  # Last year
        },
        "include_metadata": True,
        "include_values": False
    }
    
    # STEP 2: Query Pinecone (milliseconds latency)
    results = pinecone_index.query(**search_request)
    
    # STEP 3: Process results
    retrieved_chunks = []
    for match in results["matches"]:  # Top K matches
        chunk = RetrievedChunk(
            id=match["id"],
            document_id=match["metadata"]["document_id"],
            document_name=match["metadata"]["document_name"],
            page=match["metadata"]["page"],
            text=match["metadata"]["text"],
            similarity_score=match["score"],  # 0.0 to 1.0
            chunk_index=match["metadata"]["chunk_index"],
            created_at=match["metadata"]["created_at"]
        )
        retrieved_chunks.append(chunk)
    
    # STEP 4: Sort by similarity (should be sorted already)
    retrieved_chunks.sort(
        key=lambda x: x.similarity_score,
        reverse=True
    )
    
    return retrieved_chunks

# OUTPUT:
# [
#   RetrievedChunk(
#     id="chunk_001",
#     document_id="doc_pediatric_protocols",
#     document_name="Clinical Protocols 2024.pdf",
#     page=45,
#     text="Pediatric pneumonia protocols: For children 3-5 years...",
#     similarity_score=0.92
#   ),
#   RetrievedChunk(
#     id="chunk_002",
#     document_id="doc_who_guidelines",
#     document_name="WHO Pediatric Guidelines.pdf",
#     page=12,
#     text="WHO recommendations for pneumonia management...",
#     similarity_score=0.87
#   ),
#   ...  # 8 more chunks
# ]

# PERFORMANCE:
# Latency: ~100ms (P99)
# Throughput: 1000+ queries/second
# Index size: 100M+ vectors supported
```

### Stage 4: Ranking & Reranking

**Responsible**: Reranker Service

```python
def rerank_chunks(
    query: str,
    chunks: List[RetrievedChunk],
    top_k: int = 3
) -> List[RankedChunk]:
    """
    Use cross-encoder to rerank chunks
    More accurate than vector similarity alone
    Medical-specific scoring
    """
    
    # STEP 1: Prepare inputs for cross-encoder
    pairs = [
        (query, chunk.text)
        for chunk in chunks
    ]
    
    # STEP 2: Score all pairs with cross-encoder
    # Using a medical domain-optimized model
    scores = cross_encoder.predict(pairs)
    
    # STEP 3: Add medical relevance scoring
    for i, chunk in enumerate(chunks):
        medical_score = calculate_medical_relevance(
            query=query,
            text=chunk.text,
            entities=extract_entities(query)
        )
        # Combine cross-encoder + medical score
        final_score = (scores[i] * 0.7) + (medical_score * 0.3)
        
        chunk.reranking_score = final_score
    
    # STEP 4: Sort and select top K
    ranked_chunks = sorted(
        chunks,
        key=lambda x: x.reranking_score,
        reverse=True
    )[:top_k]
    
    return ranked_chunks

# OUTPUT (Top 3):
# [
#   RankedChunk(
#     chunk_id="chunk_001",
#     document_name="Clinical Protocols 2024.pdf",
#     page=45,
#     reranking_score=0.89,
#     reason="Direct match on pediatric pneumonia protocols"
#   ),
#   RankedChunk(
#     chunk_id="chunk_004",
#     document_name="Treatment Guidelines.pdf",
#     page=23,
#     reranking_score=0.82,
#     reason="Covers antibiotic protocols for age group"
#   ),
#   RankedChunk(
#     chunk_id="chunk_007",
#     document_name="Clinical Cases.pdf",
#     page=89,
#     reranking_score=0.76,
#     reason="Case studies for similar patient demographics"
#   )
# ]
```

### Stage 5: Context Assembly

**Responsible**: Context Builder

```python
def assemble_context(
    query: str,
    ranked_chunks: List[RankedChunk],
    session_history: List[ChatMessage]
) -> LLMPrompt:
    """
    Build the prompt for Claude LLM
    Includes: system instructions + context + query
    """
    
    # STEP 1: Build System Prompt (Medical Constraints)
    system_prompt = """
    You are a medical clinical decision support AI assistant.
    
    CRITICAL RULES:
    1. Answer ONLY using the provided medical documents
    2. NEVER use general knowledge or hallucinated information
    3. ALWAYS cite your sources with [Source: Document, Page]
    4. If information is not in documents, say "I cannot find..."
    5. For critical information, recommend human physician review
    6. Use conservative language: "may indicate", "suggests", not "definitely"
    7. Include confidence level in citation: [Source: ..., Confidence: HIGH]
    8. For pediatric patients, emphasize safety and age-appropriate care
    
    Response format:
    - Answer first (concise, professional)
    - Citations with page numbers
    - Confidence levels
    - Recommendations for physician review if appropriate
    """
    
    # STEP 2: Format retrieved chunks as context
    context_text = "RELEVANT MEDICAL DOCUMENTS:\n\n"
    for i, chunk in enumerate(ranked_chunks):
        context_text += f"""
    Document {i+1}: {chunk.document_name} (Page {chunk.page})
    Confidence: {chunk.reranking_score:.0%}
    ---
    {chunk.text}
    ---
    """
    
    # STEP 3: Include conversation history (recent messages)
    history_text = ""
    if session_history:
        history_text = "CONVERSATION HISTORY:\n"
        for msg in session_history[-3:]:  # Last 3 messages
            role = "Clinician" if msg.role == "user" else "Assistant"
            history_text += f"{role}: {msg.content}\n"
    
    # STEP 4: Format user query
    user_query = f"""CURRENT QUESTION:
    {query}
    
    Please provide a thorough answer citing the relevant medical documents.
    """
    
    # STEP 5: Build complete prompt
    complete_prompt = {
        "system": system_prompt,
        "context": context_text,
        "history": history_text,
        "query": user_query
    }
    
    return complete_prompt

# OUTPUT:
# {
#   "system": "You are a medical clinical decision support AI...",
#   "context": """RELEVANT MEDICAL DOCUMENTS:
#   
#   Document 1: Clinical Protocols 2024.pdf (Page 45)
#   Confidence: 89%
#   ---
#   Pediatric pneumonia protocols for 3-5 year old children include:
#   - Assessment: Consider CXR for suspected cases
#   - Treatment: Age-appropriate antibiotics...
#   ---""",
#   "history": "Clinician: What antibiotics are recommended?\n...",
#   "query": "What are the clinical protocols for treating pediatric pneumonia..."
# }

# TOKEN COUNT:
# System: ~150 tokens
# Context: ~800 tokens
# History: ~200 tokens
# Query: ~30 tokens
# TOTAL: ~1180 tokens (will fit in Claude's context window)
```

### Stage 6: LLM Generation

**Responsible**: LLM Service

```python
def generate_answer(prompt: LLMPrompt, llm_params: Dict) -> LLMResponse:
    """
    Call Claude API to generate answer
    With strict medical domain constraints
    """
    
    # STEP 1: Build Claude API request
    request = {
        "model": "claude-3-5-sonnet-20241022",
        "max_tokens": 2000,  # Safety limit
        "temperature": 0.3,  # Low = consistent, deterministic
        "top_p": 0.9,
        "system": prompt["system"],
        "messages": [
            {
                "role": "user",
                "content": prompt["context"] + "\n\n" + prompt["query"]
            }
        ]
    }
    
    # STEP 2: Call Anthropic Claude API
    import anthropic
    client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)
    
    try:
        response = client.messages.create(
            model=request["model"],
            max_tokens=request["max_tokens"],
            temperature=request["temperature"],
            system=request["system"],
            messages=request["messages"]
        )
    except anthropic.APIError as e:
        logging.error(f"Claude API error: {e}")
        raise LLMError(f"Failed to generate answer: {e}")
    
    # STEP 3: Extract generated text
    generated_text = response.content[0].text
    
    # STEP 4: Parse citations from response
    # Expects format: [Source: Document Name, Page XX]
    citations = extract_citations(generated_text)
    
    # STEP 5: Build response object
    llm_response = LLMResponse(
        answer=generated_text,
        citations=citations,
        model_used="claude-3-5-sonnet",
        temperature=request["temperature"],
        tokens_used={
            "input": response.usage.input_tokens,
            "output": response.usage.output_tokens,
            "total": response.usage.input_tokens + response.usage.output_tokens
        },
        finish_reason=response.stop_reason
    )
    
    return llm_response

# OUTPUT:
# LLMResponse(
#   answer="""
#   Pediatric pneumonia in 3-5 year olds requires careful clinical assessment and age-appropriate 
#   management [Source: Clinical Protocols 2024, Page 45, Confidence: HIGH].
#   
#   Key protocols include:
#   - Clinical Assessment: Physical examination and chest X-ray if suspected [Source: ..., Page 45]
#   - Antibiotic Selection: For community-acquired pneumonia, amoxicillin is first-line for 
#     outpatient treatment in this age group [Source: Treatment Guidelines, Page 23, Confidence: HIGH]
#   - Hospitalization: Consider for hypoxia, severe respiratory distress, or failed outpatient therapy
#   
#   Note: Treatment should be individualized based on clinical presentation and local resistance patterns.
#   Recommend consultation with pediatric specialist for complex cases.
#   """,
#   citations=[
#     Citation(doc="Clinical Protocols 2024", page=45, confidence=0.89),
#     Citation(doc="Treatment Guidelines", page=23, confidence=0.85)
#   ],
#   tokens_used={"input": 1180, "output": 420, "total": 1600}
# )

# COST:
# Input: $0.003 per 1M tokens = $1180/1M = $0.0035
# Output: $0.015 per 1M tokens = $420/1M = $0.0063
# TOTAL COST: ~$0.01 per query
```

### Stage 7: Citation Validation

**Responsible**: Citation Validator

```python
def validate_citations(
    generated_answer: str,
    ranked_chunks: List[RankedChunk],
    original_query: str
) -> ValidatedCitations:
    """
    Verify that citations actually exist in retrieved chunks
    Calculate citation confidence
    Prepare links to source documents
    """
    
    # STEP 1: Extract citations from generated answer
    citation_patterns = re.findall(
        r'\[Source:\s*(.+?),\s*Page\s*(\d+)',
        generated_answer
    )
    
    # STEP 2: Verify each citation
    validated = []
    for doc_name, page in citation_patterns:
        # Find matching chunk
        matching_chunk = None
        for chunk in ranked_chunks:
            if chunk.document_name == doc_name and chunk.page == int(page):
                matching_chunk = chunk
                break
        
        if matching_chunk:
            validated_citation = {
                "document_name": doc_name,
                "page": int(page),
                "chunk_id": matching_chunk.chunk_id,
                "document_id": matching_chunk.document_id,
                "text": matching_chunk.text,
                "confidence": matching_chunk.reranking_score,
                "is_valid": True,
                "relevance_to_query": calculate_relevance(
                    query=original_query,
                    text=matching_chunk.text
                )
            }
            validated.append(validated_citation)
        else:
            # Citation mentions document not in retrieved chunks
            # RED FLAG: Potential hallucination
            logging.warning(f"Unverified citation: {doc_name}, Page {page}")
            validated_citation = {
                "document_name": doc_name,
                "page": int(page),
                "is_valid": False,
                "error": "Citation not found in source documents"
            }
            validated.append(validated_citation)
    
    # STEP 3: Return validated citations
    return {
        "citations": validated,
        "all_valid": all(c["is_valid"] for c in validated),
        "validation_score": sum(c.get("confidence", 0) for c in validated if c["is_valid"]) / len(validated) if validated else 0
    }

# OUTPUT:
# {
#   "citations": [
#     {
#       "document_name": "Clinical Protocols 2024.pdf",
#       "page": 45,
#       "chunk_id": "chunk_001",
#       "text": "Pediatric pneumonia protocols...",
#       "confidence": 0.89,
#       "is_valid": True,
#       "relevance_to_query": 0.94
#     },
#     ...
#   ],
#   "all_valid": True,
#   "validation_score": 0.87
# }
```

### Stage 8: Audit Logging

**Responsible**: Audit Logger

```python
def audit_log_query(
    user_id: str,
    query: str,
    answer: str,
    citations: List[Citation],
    metadata: Dict
) -> None:
    """
    Log query for HIPAA compliance
    Enable audit trail and analytics
    """
    
    # STEP 1: Prepare audit record
    audit_record = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": user_id,
        "action": "QUERY_SUBMITTED",
        "query": query,  # Store full query
        "response": answer,  # Store full response (encrypted)
        "sources_used": [
            {
                "document_id": c["document_id"],
                "document_name": c["document_name"],
                "page": c["page"],
                "confidence": c["confidence"]
            }
            for c in citations
        ],
        "response_time_ms": metadata["response_time_ms"],
        "ip_address": metadata["ip_address"],
        "user_agent": metadata["user_agent"],
        "session_id": metadata["session_id"]
    }
    
    # STEP 2: Encrypt sensitive data
    audit_record["response"] = encrypt_aes256(
        answer,
        ENCRYPTION_KEY
    )
    audit_record["query"] = encrypt_aes256(
        query,
        ENCRYPTION_KEY
    )
    
    # STEP 3: Store in PostgreSQL
    db.execute("""
        INSERT INTO audit_logs
        (id, timestamp, user_id, action, query, response, sources_used, 
         response_time_ms, ip_address, user_agent, session_id)
        VALUES (:id, :timestamp, :user_id, :action, :query, :response, 
                :sources_used, :response_time_ms, :ip_address, :user_agent, :session_id)
    """, audit_record)
    
    # STEP 4: Log to monitoring system
    logging.info(
        f"Query processed",
        extra={
            "user_id": user_id,
            "query_length": len(query),
            "response_time_ms": metadata["response_time_ms"],
            "sources_count": len(citations),
            "session_id": metadata["session_id"]
        }
    )

# AUDIT TRAIL (7-year retention per HIPAA):
# All queries retrievable by user, time, document, action
# Immutable (cannot be modified)
# Encrypted at rest
# Indexed for fast lookup
```

---

## COMPONENT SPECIFICATIONS

### Embedding Service Specs

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Model | text-embedding-3-large | SOTA for semantic search |
| Dimensions | 3072 | Balance accuracy vs. compute |
| Input Limit | 8,191 tokens | OpenAI limit |
| Cost | $0.02/1M tokens | Cost-effective at scale |
| Cache TTL | 24 hours | Balance freshness & hits |

### Vector DB Specs

| Parameter | Value |
|-----------|-------|
| Backend | Pinecone (managed) |
| Similarity Metric | Cosine similarity |
| Index Type | Approximate Nearest Neighbor (ANN) |
| Top-K Retrieved | 10 |
| Latency (P99) | <100ms |
| Throughput | 1000+ QPS |

### LLM Specs

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Model | Claude 3.5 Sonnet | Best medical reasoning |
| Temperature | 0.3 | Low = consistent, factual |
| Max Tokens | 2000 | Balance depth vs. cost |
| Timeout | 30 seconds | Prevent hanging |
| Cost | ~$0.01/query | 1180 input + 420 output tokens |

### Chunking Specs

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Chunk Size | 512 tokens | Balance context + search granularity |
| Overlap | 50 tokens | Prevent context loss at boundaries |
| Medical Aware | Yes | Split on section headers |
| Strategy | Sliding window | Smooth transitions |

---

## PERFORMANCE OPTIMIZATION

### Latency Breakdown (Target: <3 seconds)

```
Query Processing Timeline:
├─ API Parsing: 5ms
├─ Auth Check: 10ms
├─ Query Embedding: 800ms (OpenAI API)
├─ Vector Search: 100ms (Pinecone)
├─ Reranking: 200ms
├─ Context Assembly: 50ms
├─ LLM Generation: 1500ms (Claude API)
├─ Citation Validation: 50ms
├─ Audit Logging: 20ms
└─ Response Formatting: 5ms
   ________________________
   TOTAL: 2740ms ✓ (< 3 second target)
```

### Optimization Techniques

1. **Embedding Caching**: Cache repeated queries (Redis, 24hr TTL)
2. **Batch Processing**: Batch embeddings for documents during ingestion
3. **Vector DB Optimization**: Tuned index settings for medical vocabulary
4. **Parallel Processing**: Reranking runs in parallel with LLM
5. **Connection Pooling**: Database connections reused

### Scaling

- **Horizontal**: Load balancers distribute requests across backend instances
- **Vertical**: Increase CPU/RAM for faster LLM calls
- **Pinecone**: Managed service scales automatically
- **PostgreSQL**: Read replicas for audit log queries

---

## ERROR HANDLING

### Query Embedding Errors

```python
try:
    embedding = embed_query(query)
except openai.APIError as e:
    logging.error(f"OpenAI API error: {e}")
    raise LLMError("Failed to process query")
```

### Vector DB Errors

```python
try:
    chunks = semantic_search(embedding)
except PineconeError as e:
    logging.error(f"Pinecone error: {e}")
    # Fall back to recent documents
    chunks = get_recent_documents()
```

### LLM Errors

```python
try:
    response = generate_answer(prompt)
except anthropic.ContextWindowExceeded:
    # Reduce context, retry with fewer chunks
    chunks = chunks[:2]  # Top 2 instead of 3
    response = generate_answer(prompt)
```

---

**Document Status**: Complete  
**Last Updated**: January 13, 2026  
**Next Phase**: Phase 3 - Database Implementation
