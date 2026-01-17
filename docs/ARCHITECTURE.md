# ARCHITECTURE DOCUMENTATION

**Medical RAG Chatbot - Production-Grade System Architecture**

---

## TABLE OF CONTENTS

1. [System Overview](#system-overview)
2. [Architecture Diagram](#architecture-diagram)
3. [Component Details](#component-details)
4. [Data Flow](#data-flow)
5. [Security Architecture](#security-architecture)
6. [Compliance & Audit](#compliance--audit)

---

## SYSTEM OVERVIEW

### Purpose
A production-grade, domain-specific RAG (Retrieval-Augmented Generation) chatbot that answers clinical questions strictly from authorized medical documents with full source traceability and HIPAA compliance.

### Key Characteristics
- **Domain-Specific**: Medical/clinical focus only
- **Source-Aware**: All answers cite documents
- **Secure**: HIPAA-ready, encrypted, audited
- **Scalable**: Async processing, load-balanced
- **Real-Time**: <3 second response latency
- **Enterprise**: Multi-user, role-based access

---

## ARCHITECTURE DIAGRAM

```
┌─────────────────────────────────────────────────────────────────┐
│                      FRONTEND LAYER                              │
│                    React + TypeScript                             │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ • Chat Interface                                         │   │
│  │ • Document Management                                   │   │
│  │ • Source Citation Viewer                                │   │
│  │ • User Dashboard                                        │   │
│  │ • Admin Panel                                           │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────────┬──────────────────────────────────────┘
                             │ HTTPS/WSS
                             │ JWT Bearer Token
        ┌────────────────────▼─────────────────────┐
        │    API GATEWAY / MIDDLEWARE              │
        │  ├─ TLS 1.3 Encryption                   │
        │  ├─ JWT Validation                       │
        │  ├─ CORS Enforcement                     │
        │  ├─ Rate Limiting                        │
        │  ├─ Request Logging                      │
        │  └─ Error Handling                       │
        └────────────────────┬─────────────────────┘
                             │
        ┌────────────────────▼────────────────────────────────────┐
        │            BACKEND APPLICATION LAYER                    │
        │              FastAPI + Python 3.11                      │
        │  ┌──────────────────────────────────────────────────┐  │
        │  │ REST API Endpoints                               │  │
        │  │ ├─ POST   /api/chat (query submission)           │  │
        │  │ ├─ GET    /api/chat/history/{session_id}         │  │
        │  │ ├─ POST   /api/documents/upload                  │  │
        │  │ ├─ GET    /api/documents                         │  │
        │  │ ├─ DELETE /api/documents/{id}                    │  │
        │  │ ├─ POST   /api/auth/login                        │  │
        │  │ ├─ POST   /api/auth/logout                       │  │
        │  │ └─ GET    /api/admin/audit-logs (admin only)     │  │
        │  └──────────────────────────────────────────────────┘  │
        │                                                         │
        │  ┌──────────────────────────────────────────────────┐  │
        │  │ RAG PIPELINE ORCHESTRATION                       │  │
        │  │                                                  │  │
        │  │  1. Query Encoding                               │  │
        │  │     └─> Convert text → embedding vector          │  │
        │  │                                                  │  │
        │  │  2. Semantic Search                              │  │
        │  │     └─> Search vector DB for similar chunks      │  │
        │  │                                                  │  │
        │  │  3. Ranking & Reranking                          │  │
        │  │     └─> Score relevance (medical-specific)       │  │
        │  │                                                  │  │
        │  │  4. Context Assembly                             │  │
        │  │     └─> Build prompt with top chunks             │  │
        │  │                                                  │  │
        │  │  5. LLM Generation                               │  │
        │  │     └─> Claude generates answer + citations      │  │
        │  │                                                  │  │
        │  │  6. Citation Validation                          │  │
        │  │     └─> Verify citations exist in chunks         │  │
        │  │                                                  │  │
        │  │  7. Audit Logging                                │  │
        │  │     └─> Log query, response, sources, user       │  │
        │  │                                                  │  │
        │  └──────────────────────────────────────────────────┘  │
        │                                                         │
        │  ┌──────────────────────────────────────────────────┐  │
        │  │ SERVICE LAYER                                    │  │
        │  │ ├─ LLM Service (Claude API)                      │  │
        │  │ ├─ Embedding Service (OpenAI)                    │  │
        │  │ ├─ Vector DB Service (Pinecone)                  │  │
        │  │ ├─ Document Processor (parsers/chunking)         │  │
        │  │ ├─ Auth Service (JWT/OAuth2)                     │  │
        │  │ └─ Audit Logger                                  │  │
        │  └──────────────────────────────────────────────────┘  │
        └──────────────┬────────────────┬───────────┬─────────────┘
                       │                │           │
         ┌─────────────▼─┐ ┌─────────────▼─┐ ┌──────▼──────┐
         │ VECTOR DB     │ │ DATABASE      │ │ LLM SERVICE │
         │ (Pinecone)    │ │ (PostgreSQL)  │ │ (Claude API)│
         │               │ │               │ │             │
         │ • Embeddings  │ │ • Users       │ │ • Generation│
         │ • Chunks      │ │ • Documents   │ │ • Temperature│
         │ • Metadata    │ │ • Sessions    │ │ • Tokens    │
         │ • Search      │ │ • Audit Logs  │ │ • Safety    │
         │               │ │ • Citations   │ │             │
         └───────────────┘ └───────────────┘ └─────────────┘

        ┌─────────────────────────────────────────────────────┐
        │   DATA INGESTION PIPELINE (Async/Batch)             │
        │                                                     │
        │  Document Upload                                    │
        │  ├─> Parse (PDF, Word, Markdown, Web, DB)          │
        │  ├─> Chunk (overlap-aware, medical-specific)       │
        │  ├─> Validate (quality checks)                     │
        │  ├─> Embed (batch OpenAI API calls)                │
        │  ├─> Index (Pinecone upsert)                       │
        │  └─> Store Metadata (PostgreSQL)                   │
        └─────────────────────────────────────────────────────┘

        ┌──────────┐ ┌─────────────┐ ┌──────────────┐
        │ Redis    │ │ CloudWatch  │ │ Sentry       │
        │ Cache    │ │ Logs        │ │ Error Track  │
        └──────────┘ └─────────────┘ └──────────────┘
```

---

## COMPONENT DETAILS

### 1. Frontend Layer (React + TypeScript)

**Responsibilities:**
- User interface for chatting
- Document upload & management
- Source citation display
- User dashboard & profile
- Admin panel (for admins)

**Key Files:**
- `src/components/ChatInterface.tsx` - Main chat UI
- `src/components/SourceCitations.tsx` - Citation viewer
- `src/services/api.ts` - HTTP client
- `src/auth/AuthContext.tsx` - Auth state management
- `src/types/index.ts` - TypeScript interfaces

**Features:**
- Real-time chat with streaming responses
- Clickable citations linking to sources
- Document upload with progress
- User authentication with MFA support
- Responsive design (desktop/mobile)

### 2. API Gateway & Middleware Layer

**Responsibilities:**
- HTTPS/TLS termination
- JWT token validation
- CORS policy enforcement
- Rate limiting
- Request/response logging
- Error handling & formatting

**Middleware Stack:**
- TrustedHostMiddleware (CORS)
- AuthenticationMiddleware (JWT)
- RateLimitMiddleware (per user)
- LoggingMiddleware (structured logs)
- ErrorHandlingMiddleware (standardized errors)

### 3. Backend Application Layer (FastAPI)

**API Endpoints Structure:**

```
POST /api/chat
├─ Request: { query: string, sessionId?: string }
├─ Validation: JWT token, rate limit check
├─ Processing: RAG pipeline execution
└─ Response: { answer, citations, confidence, sources }

POST /api/documents/upload
├─ Request: FormData with file + metadata
├─ Validation: File type, size, user permissions
├─ Processing: Document ingestion pipeline (async)
└─ Response: { documentId, status, processingTime }

GET /api/documents
├─ Validation: JWT token
├─ Processing: Query document list with user permissions
└─ Response: [{ id, name, type, status, uploadedAt }]

GET /api/sources/{id}
├─ Validation: JWT token, user access rights
├─ Processing: Retrieve full document + metadata
└─ Response: { document, metadata, citations }

POST /api/auth/login
├─ Request: { email, password }
├─ Validation: Credentials check
├─ Processing: JWT token generation
└─ Response: { token, user, expiresIn }

GET /api/admin/audit-logs
├─ Validation: JWT token, admin role required
├─ Processing: Query audit logs with filters
└─ Response: [{ userId, action, query, timestamp }]
```

### 4. RAG Pipeline Orchestration

**Step-by-Step Flow:**

```
USER QUERY: "What are protocols for pediatric pneumonia?"

1. EMBEDDING STAGE
   Input: Query string
   Process: Query → text-embedding-3-large → vector (3072-dim)
   Output: Query embedding

2. RETRIEVAL STAGE
   Input: Query embedding
   Process:
     a) Pinecone similarity search (top K=10)
     b) Filter by user permissions
     c) Filter by document type/date
   Output: Top 10 similar chunks with metadata

3. RANKING STAGE
   Input: Top 10 chunks
   Process:
     a) Cross-encoder reranking (medical-specific scoring)
     b) Medical relevance validation
     c) Confidence score calculation
   Output: Top K=3 ranked chunks

4. CONTEXT ASSEMBLY
   Input: Top 3 ranked chunks
   Process:
     a) Extract chunk text + metadata
     b) Build system prompt (medical constraints)
     c) Include user context + conversation history
     d) Add instructions for citations
   Output: LLM prompt with context window

5. LLM GENERATION
   Input: System prompt + user query + context
   Process:
     a) Call Claude API (claude-3-5-sonnet)
     b) Temperature=0.3 (consistency)
     c) Max tokens=2000 (safety limit)
     d) Extract citations from response
   Output: Generated answer + citation markers

6. CITATION VALIDATION
   Input: Answer + cited chunks
   Process:
     a) Parse citation markers [Source: ID, Page X]
     b) Verify citations exist in retrieved chunks
     c) Calculate citation confidence
     d) Link to full documents
   Output: Validated citations with links

7. AUDIT LOGGING
   Input: Query, response, citations, user
   Process:
     a) Serialize all data
     b) Calculate response time
     c) Store in PostgreSQL audit table
     d) Update user query history
   Output: Audit log entry
```

### 5. Service Layer

#### LLM Service
- Claude API integration
- Prompt engineering (medical domain)
- Token counting & limit enforcement
- Retry logic with exponential backoff
- Temperature & parameter tuning

#### Embedding Service
- OpenAI text-embedding-3-large
- Batch embedding for efficiency
- Caching for repeated embeddings
- Dimension management (3072)

#### Vector DB Service (Pinecone)
- Index management
- Similarity search
- Metadata filtering
- Batch upsert operations
- Deletion handling

#### Document Processor
- Multi-format parsing (PDF, Word, Markdown, Web, DB)
- Text cleaning & normalization
- Medical-specific tokenization
- Chunk size optimization (512 tokens, 50% overlap)

#### Auth Service
- JWT token generation/validation
- OAuth2 integration (optional)
- MFA support
- Role-based access control (RBAC)
- Permission checking

#### Audit Logger
- Query logging
- Response logging
- Citation tracking
- User action logging
- HIPAA-compliant retention (7 years)

### 6. Data Layer

#### PostgreSQL Database
- **Users Table**: id, email, password_hash, role, permissions
- **Documents Table**: id, name, type, size, uploadedAt, uploadedBy, status
- **Chunks Table**: id, documentId, text, embeddingId, metadata
- **Sessions Table**: id, userId, createdAt, lastActivity
- **Audit_Logs Table**: id, userId, action, query, response, timestamp
- **Citations Table**: id, chunkId, confidence, usageCount

#### Redis Cache
- Chat session data
- User authentication tokens
- Embedding cache (for repeated queries)
- Rate limit counters
- Document processing status

#### Pinecone Vector Index
- Chunk embeddings (3072 dimensions)
- Metadata: document_id, chunk_num, page, confidence
- Similarity search: O(1) retrieval time
- Metadata filtering: document-level & user-level

### 7. Data Ingestion Pipeline

**Workflow:**

```
Raw Document
  ↓
PARSE
  ├─ PDF: PyPDF2 extraction
  ├─ Word: python-docx parsing
  ├─ Markdown: regex parsing
  ├─ Web: BeautifulSoup scraping
  └─ DB: SQL query results
  ↓
CHUNK
  ├─ Split by token count (512 tokens)
  ├─ Overlap handling (50 tokens)
  ├─ Section-aware (medical headers)
  └─ Preserve context
  ↓
VALIDATE
  ├─ Content quality checks
  ├─ Medical relevance scoring
  ├─ Duplicate detection
  └─ Metadata verification
  ↓
EMBED (Batch)
  ├─ OpenAI API batch calls
  ├─ Token counting
  ├─ Cost tracking
  └─ Error handling
  ↓
INDEX
  ├─ Pinecone upsert
  ├─ Metadata storage
  ├─ Document linking
  └─ Audit trail
  ↓
STORE METADATA
  ├─ PostgreSQL insert
  ├─ Audit logging
  ├─ User notification
  └─ Status update
```

---

## DATA FLOW

### Complete Request-Response Cycle

```
USER (Frontend)
   │
   ├─ [1] Submits query via chat UI
   │   Data: { query: "...", sessionId: "..." }
   │
   └─> FRONTEND SERVICES
       ├─ [2] Validate input
       ├─ [3] Attach JWT token
       └─> API Client (Axios)
           │
           └─> HTTP POST /api/chat (HTTPS)

BACKEND API GATEWAY
   │
   ├─ [4] TLS decryption
   ├─ [5] JWT validation
   ├─ [6] CORS check
   ├─ [7] Rate limit check
   │
   └─> FastAPI Endpoint
       │
       └─> RAG PIPELINE SERVICE
           │
           ├─ [8] Parse query
           │
           ├─ [9] EMBEDDING STAGE
           │   ├─ Check Redis cache
           │   └─ OpenAI API: text → vector (3072)
           │
           ├─ [10] RETRIEVAL STAGE
           │   ├─ Pinecone search (top K=10)
           │   ├─ Apply user permission filters
           │   └─ Retrieve chunk + metadata
           │
           ├─ [11] RANKING STAGE
           │   ├─ Cross-encoder scoring
           │   └─ Select top K=3
           │
           ├─ [12] CONTEXT ASSEMBLY
           │   ├─ System prompt (medical constraints)
           │   ├─ User context
           │   └─ Conversation history
           │
           ├─ [13] LLM GENERATION
           │   ├─ Claude API call
           │   ├─ Generate answer
           │   └─ Extract citations
           │
           ├─ [14] CITATION VALIDATION
           │   ├─ Verify citations in chunks
           │   └─ Link to documents
           │
           └─ [15] AUDIT LOGGING
               ├─ PostgreSQL insert
               └─ Construct response
                   │
                   Response: {
                     answer: "...",
                     citations: [...],
                     confidence: 0.92,
                     responseTimeMs: 1240
                   }

BACKEND → FRONTEND (HTTPS)
   │
   ├─ [16] Receive response
   ├─ [17] Parse citations
   │
   └─> FRONTEND RENDERING
       │
       ├─ [18] Display answer
       ├─ [19] Render citation links
       ├─ [20] Cache session
       │
       └─> USER (Updated Chat UI)
           Displays: "Pediatric pneumonia protocols include..."
           With: Clickable [Clinical Protocol.pdf, Page 45]
                 and   [WHO Guidelines.pdf, Page 12]
```

---

## SECURITY ARCHITECTURE

### Authentication & Authorization

```
LOGIN FLOW:
User Email + Password
   ↓
FastAPI /auth/login endpoint
   ├─ Validate email format
   ├─ Query PostgreSQL for user
   ├─ Compare password hash (bcrypt)
   ├─ Check 2FA if enabled
   └─> Generate JWT token
       ├─ Header: { "alg": "HS256", "typ": "JWT" }
       ├─ Payload: { "sub": userId, "role": "user", "exp": ... }
       └─ Signature: HMAC-SHA256(SECRET_KEY)

JWT VALIDATION:
Every API request
   ├─ Extract token from Authorization header
   ├─ Verify signature with SECRET_KEY
   ├─ Check expiration timestamp
   ├─ Extract user ID & role
   └─> Allow/Deny request

RBAC (Role-Based Access Control):
User Roles:
   ├─ user: Can query, upload documents, view own audit logs
   ├─ researcher: user + can view others' documents
   └─ admin: Full access + manage users + view all audit logs

Permission Enforcement:
   ├─ POST /api/chat → Requires "user" role
   ├─ POST /api/documents/upload → Requires "user" role
   ├─ GET /api/documents/{id} → Requires ownership or "researcher" role
   └─ GET /api/admin/* → Requires "admin" role
```

### Encryption

```
AT REST:
PostgreSQL Data
   ├─ Passwords: bcrypt (salt + hash)
   ├─ API Keys: AES-256-GCM encrypted
   ├─ Audit Logs: Encrypted by PG extension
   └─ Backups: Encrypted snapshots

VECTOR DB (Pinecone):
   ├─ Data encrypted in transit (TLS)
   ├─ Data encrypted at rest
   └─ Namespace-level isolation

IN TRANSIT:
All API Communication
   ├─ TLS 1.3
   ├─ Certificate validation
   ├─ Forward secrecy
   └─ Perfect forward secrecy (PFS)
```

### Input Validation & Sanitization

```
Query Validation:
   ├─ Max length: 1000 characters
   ├─ Allowed characters: alphanumeric, spaces, punctuation
   ├─ No HTML/JavaScript injection
   └─ No SQL injection (parameterized queries)

File Upload Validation:
   ├─ File type whitelist: .pdf, .docx, .doc, .md, .txt
   ├─ Max file size: 100 MB
   ├─ Scan for malware
   └─ Validate document structure
```

### Rate Limiting

```
Anonymous Users:
   ├─ 5 requests/minute
   └─ 30 requests/hour

Authenticated Users:
   ├─ 30 requests/minute
   └─ 300 requests/hour

Premium Users:
   ├─ 100 requests/minute
   └─ 1000 requests/hour

Enforcement:
   ├─ Redis key: user:{userId}:requests:{minute}
   ├─ TTL: 60 seconds
   ├─ Response: 429 Too Many Requests
   └─ Header: Retry-After
```

---

## COMPLIANCE & AUDIT

### HIPAA Compliance

```
REQUIRED MEASURES:
✓ User authentication (JWT + MFA)
✓ Access control (RBAC)
✓ Audit logging (all queries/responses)
✓ Encryption (TLS 1.3 + AES-256)
✓ Data retention (7 years)
✓ Business Associate Agreement (BAA with Anthropic)
✓ Minimum necessary principle
✓ User termination procedures
```

### Audit Logging

```
WHAT IS LOGGED:
├─ User Authentication
│  └─ login, logout, failed attempts, MFA events
│
├─ Query Operations
│  ├─ Query text (hashed if PII)
│  ├─ Response text (stored encrypted)
│  ├─ Retrieved sources
│  ├─ Confidence scores
│  └─ Response time
│
├─ Document Operations
│  ├─ Document upload
│  ├─ Document access
│  ├─ Document deletion
│  └─ User who performed action
│
├─ Admin Actions
│  ├─ User creation/modification
│  ├─ Role changes
│  ├─ Permissions changes
│  └─ System configuration changes
│
└─ System Events
   ├─ API errors
   ├─ LLM errors
   ├─ Database errors
   └─ Rate limit violations

HOW IS IT LOGGED:
PostgreSQL audit_logs table
   ├─ id (UUID primary key)
   ├─ userId (who performed action)
   ├─ action (action type)
   ├─ query (if applicable)
   ├─ response (if applicable)
   ├─ ipAddress (source)
   ├─ userAgent (browser/client info)
   ├─ timestamp (exact moment)
   ├─ status (success/failure)
   └─ errorMessage (if failure)

RETENTION POLICY:
   ├─ Default: 7 years (HIPAA requirement)
   ├─ Immutable: Cannot be modified after creation
   ├─ Indexed: Fast queries on userId, timestamp, action
   └─ Backed up: Daily snapshots encrypted

QUERY EXAMPLE:
SELECT *
FROM audit_logs
WHERE userId = :user_id
  AND action = 'QUERY_SUBMITTED'
  AND timestamp >= NOW() - INTERVAL '7 days'
ORDER BY timestamp DESC
LIMIT 100
```

---

## PERFORMANCE CHARACTERISTICS

### Latency Goals (P99)

```
Component Latency Breakdown:
├─ TLS Handshake: ~50ms
├─ Request Parsing: ~5ms
├─ Auth Validation: ~10ms
├─ Query Embedding: ~800ms (OpenAI API)
├─ Vector DB Search: ~100ms (Pinecone)
├─ Reranking: ~200ms
├─ LLM Generation: ~1500ms (Claude)
├─ Citation Validation: ~50ms
├─ Audit Logging: ~20ms
└─ Response Serialization: ~5ms
   ________________________________
   TOTAL: ~2740ms (2.7 seconds) ✓

TARGET: <3000ms P99 ✓
```

### Throughput

```
Backend Concurrency:
├─ Uvicorn workers: 4 (CPU cores)
├─ Async connections: 100 (FastAPI default)
├─ Database pool: 10
└─ Max throughput: ~40 concurrent requests

Vector DB (Pinecone):
├─ Queries/second: 1000+ (managed service)
├─ Index size: up to 100M vectors
├─ Update latency: <1 second

PostgreSQL:
├─ Queries/second: 1000+
├─ Connection pool: 10
└─ Max throughput: ~500 writes/sec
```

---

## DEPLOYMENT ARCHITECTURE

### Development (docker-compose)
```
Local Machine
├─ PostgreSQL container (port 5432)
├─ Redis container (port 6379)
├─ Backend container (port 8000, code mounted)
└─ Frontend container (port 3000, code mounted)
```

### Production (AWS/Azure)
```
Cloud Region (us-east-1)
├─ RDS PostgreSQL (Multi-AZ, backups)
├─ ElastiCache Redis (Multi-AZ)
├─ ECS Fargate Backend (load-balanced, auto-scale)
├─ S3 CloudFront Frontend (CDN)
├─ Application Load Balancer (TLS termination)
├─ CloudWatch Logs (structured logging)
├─ Secrets Manager (credentials)
└─ VPC (security isolation)
```

---

## ERROR HANDLING

```
API Error Response Format:
{
  "success": false,
  "code": "RATE_LIMIT_EXCEEDED",
  "message": "Too many requests. Please try again later.",
  "status": 429,
  "details": {
    "retryAfter": 60,
    "limit": 30,
    "window": "minute"
  }
}

Error Codes:
├─ 400 INVALID_REQUEST
├─ 401 AUTHENTICATION_FAILED
├─ 403 AUTHORIZATION_FAILED
├─ 404 DOCUMENT_NOT_FOUND
├─ 429 RATE_LIMIT_EXCEEDED
├─ 500 INTERNAL_ERROR
├─ 503 SERVICE_UNAVAILABLE
└─ (See app/core/exceptions.py for full list)
```

---

**Document Status**: Complete  
**Last Updated**: January 13, 2026  
**Next Review**: Phase 3 (Database Models)
