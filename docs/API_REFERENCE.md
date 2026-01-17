# API Reference

**Medical RAG Chatbot - Backend API**  
**Version**: 1.0.0  
**Base URL**: `http://localhost:8000`

---

## Authentication

All chat and document endpoints require authentication via JWT token or API key.

### Authentication Methods

#### 1. JWT Bearer Token
```http
Authorization: Bearer <access_token>
```

#### 2. API Key
```http
X-API-Key: <api_key>
```

---

## Endpoints

### Authentication

#### POST `/api/auth/register`
Register a new user account.

**Request Body**:
```json
{
  "email": "doctor@hospital.com",
  "username": "dr_smith",
  "password": "SecurePass123!",
  "full_name": "Dr. John Smith"
}
```

**Response** (201 Created):
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "email": "doctor@hospital.com",
  "username": "dr_smith",
  "full_name": "Dr. John Smith",
  "role": "user",
  "is_active": true,
  "created_at": "2026-01-13T10:00:00Z"
}
```

**Errors**:
- `400` - Email or username already registered
- `422` - Validation error (weak password, invalid email)

---

#### POST `/api/auth/login`
Login and receive JWT tokens.

**Request** (OAuth2 form data):
```
username: doctor@hospital.com
password: SecurePass123!
```

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

**Errors**:
- `401` - Invalid credentials
- `403` - Account disabled

---

#### POST `/api/auth/refresh`
Refresh access token.

**Request Body**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

**Errors**:
- `401` - Invalid refresh token

---

#### GET `/api/auth/me`
Get current user information.

**Authentication**: Required

**Response** (200 OK):
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "email": "doctor@hospital.com",
  "username": "dr_smith",
  "full_name": "Dr. John Smith",
  "role": "user",
  "is_active": true,
  "created_at": "2026-01-13T10:00:00Z"
}
```

**Errors**:
- `401` - Not authenticated

---

#### POST `/api/auth/api-key`
Generate API key for programmatic access.

**Authentication**: Required

**Response** (200 OK):
```json
{
  "api_key": "pk_a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0",
  "message": "API key generated successfully. Store it securely - it won't be shown again."
}
```

**Errors**:
- `401` - Not authenticated

---

#### DELETE `/api/auth/api-key`
Revoke current API key.

**Authentication**: Required

**Response** (200 OK):
```json
{
  "message": "API key revoked successfully"
}
```

---

#### POST `/api/auth/logout`
Logout current user.

**Authentication**: Required

**Response** (200 OK):
```json
{
  "message": "Logged out successfully"
}
```

---

### Chat

#### POST `/api/chat/query`
Query the RAG system with a medical question.

**Authentication**: Required (JWT or API Key)

**Request Body**:
```json
{
  "query": "What are the symptoms of diabetes?",
  "user_id": "user_123",
  "style": "detailed",
  "num_results": 10
}
```

**Parameters**:
- `query` (required): Medical question
- `user_id` (optional): User identifier for tracking
- `style` (optional): Response style - `concise`, `detailed`, `educational`, `clinical`
- `num_results` (optional): Number of retrieval results (1-50, default: 10)

**Response** (200 OK):
```json
{
  "query": "What are the symptoms of diabetes?",
  "answer": "Diabetes symptoms include frequent urination, increased thirst, unexplained weight loss, and fatigue [Source 1: Mayo Clinic - Diabetes Overview]. Additional signs may include blurred vision, slow-healing sores, and frequent infections [Source 2: ADA Guidelines]...",
  "citations": [
    {
      "index": 1,
      "document_name": "Mayo Clinic - Diabetes Overview",
      "section": "Symptoms",
      "page_number": 1,
      "relevance_score": 0.92
    }
  ],
  "query_type": "symptom_inquiry",
  "is_emergency": false,
  "metadata": {
    "processing_time_ms": 3240,
    "retrieval_results": 10,
    "reranked_results": 7,
    "grounding_validation": {
      "grounding_score": 0.87,
      "is_well_grounded": true
    }
  },
  "timestamp": "2026-01-13T10:30:00Z"
}
```

**Errors**:
- `401` - Not authenticated
- `400` - Invalid query
- `429` - Rate limit exceeded
- `500` - Server error

---

#### POST `/api/chat/conversation`
Multi-turn conversation with context.

**Authentication**: Required (JWT or API Key)

**Request Body**:
```json
{
  "query": "How is it treated?",
  "session_id": "conv_abc123",
  "history": [
    {
      "role": "user",
      "content": "What is diabetes?",
      "timestamp": "2026-01-13T10:00:00Z"
    },
    {
      "role": "assistant",
      "content": "Diabetes is a chronic condition...",
      "timestamp": "2026-01-13T10:00:05Z"
    }
  ],
  "user_id": "user_123",
  "style": "detailed"
}
```

**Response**: Same as `/api/chat/query` with `session_id` included.

**Errors**:
- `401` - Not authenticated
- `429` - Rate limit exceeded

---

#### GET `/api/chat/health`
Check health status of RAG services.

**Authentication**: Optional

**Response** (200 OK):
```json
{
  "status": "healthy",
  "services": {
    "query_processor": "operational",
    "llm_service": "mock_mode",
    "vector_db": "operational",
    "embedding_service": "operational"
  },
  "timestamp": "2026-01-13T10:30:00Z"
}
```

---

#### GET `/api/chat/stats`
Get LLM usage statistics.

**Authentication**: Required (JWT or API Key)

**Response** (200 OK):
```json
{
  "llm_usage": {
    "total_requests": 142,
    "input_tokens": 89342,
    "output_tokens": 45123,
    "estimated_cost_usd": 0.9456
  },
  "timestamp": "2026-01-13T10:30:00Z"
}
```

**Errors**:
- `401` - Not authenticated

---

### Documents

#### POST `/api/documents/upload`
Upload a medical document for ingestion.

**Authentication**: Required (JWT or API Key)

**Request** (multipart/form-data):
```
file: <file>
user_id: user_123
```

**Supported Formats**: `.pdf`, `.docx`, `.doc`, `.md`, `.txt`, `.html`

**Response** (200 OK):
```json
{
  "document_id": "doc_xyz789",
  "filename": "diabetes_guide.pdf",
  "status": "processing",
  "message": "Document uploaded successfully"
}
```

**Errors**:
- `401` - Not authenticated
- `400` - Unsupported file format
- `413` - File too large (max 50MB)

---

## Rate Limiting

**Limits**:
- **Per Minute**: 30 requests
- **Per Hour**: 300 requests

**Response Headers**:
```http
X-RateLimit-Limit-Minute: 30
X-RateLimit-Remaining-Minute: 25
X-RateLimit-Limit-Hour: 300
X-RateLimit-Remaining-Hour: 275
```

**Rate Limit Exceeded** (429):
```json
{
  "detail": "Rate limit exceeded. Please try again later."
}
```

**Headers**:
```http
Retry-After: 60
```

---

## Error Responses

### Standard Error Format

```json
{
  "detail": "Error message",
  "status_code": 400
}
```

### Common Status Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | OK | Request successful |
| 201 | Created | Resource created |
| 400 | Bad Request | Invalid request data |
| 401 | Unauthorized | Authentication required |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |

---

## Examples

### Python

```python
import requests

# Login
response = requests.post(
    "http://localhost:8000/api/auth/login",
    data={"username": "doctor@hospital.com", "password": "SecurePass123!"}
)
token = response.json()["access_token"]

# Query RAG
response = requests.post(
    "http://localhost:8000/api/chat/query",
    headers={"Authorization": f"Bearer {token}"},
    json={"query": "What is diabetes?"}
)
print(response.json()["answer"])
```

### cURL

```bash
# Login
TOKEN=$(curl -s -X POST "http://localhost:8000/api/auth/login" \
  -d "username=doctor@hospital.com&password=SecurePass123!" \
  | jq -r '.access_token')

# Query
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is diabetes?"}'
```

### JavaScript/TypeScript

```typescript
// Login
const loginResponse = await fetch('http://localhost:8000/api/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  body: 'username=doctor@hospital.com&password=SecurePass123!'
});
const { access_token } = await loginResponse.json();

// Query
const queryResponse = await fetch('http://localhost:8000/api/chat/query', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${access_token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({ query: 'What is diabetes?' })
});
const answer = await queryResponse.json();
```

---

## Interactive Documentation

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

---

## Support

For issues or questions:
- Check health endpoint: `/health`
- Review logs: `backend/logs/app.log`
- Consult documentation: `docs/`
