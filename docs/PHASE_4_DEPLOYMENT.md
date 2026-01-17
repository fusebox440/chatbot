# PHASE 4 DEPLOYMENT GUIDE

## Quick Start (Development)

### Prerequisites
- Python 3.11+
- PostgreSQL 14+
- Pinecone account
- OpenAI API key
- Anthropic API key

### 1. Environment Setup

```bash
# Clone repository
cd medical-rag-chatbot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
cd backend
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` file in `backend/` directory:

```bash
# Database
DATABASE_URL=postgresql://medical_user:medical_pass@localhost:5432/medical_rag

# API Keys
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=pc-...

# Pinecone Configuration
PINECONE_ENVIRONMENT=us-east-1-aws
PINECONE_INDEX_NAME=medical-rag-production

# RAG Configuration
RAG_TOP_K=10
RAG_RERANK_THRESHOLD=0.3
RAG_MAX_CONTEXT_LENGTH=4000
RAG_TEMPERATURE=0.3

# Application
ENVIRONMENT=development
DEBUG=true
ALLOWED_HOSTS=["localhost", "127.0.0.1"]
CORS_ORIGINS=["http://localhost:3000"]
```

### 3. Initialize Database

```bash
# Start PostgreSQL
# Create database
createdb medical_rag

# Run migrations
cd backend/app
alembic upgrade head
```

### 4. Initialize Vector Database

```bash
# Run initialization script
cd scripts
python init_vector_db.py
```

### 5. Start Backend Server

```bash
cd backend
python -m app.main

# Server runs at: http://localhost:8000
# API docs: http://localhost:8000/api/docs
```

### 6. Test RAG Engine

```bash
# Health check
curl http://localhost:8000/api/chat/health

# Test query
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is diabetes?",
    "user_id": "test_user"
  }'
```

---

## Production Deployment

### Docker Deployment

```bash
# Build images
cd docker
docker-compose build

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f backend
```

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  backend:
    build:
      context: ..
      dockerfile: docker/Dockerfile.backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@postgres:5432/medical_rag
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - PINECONE_API_KEY=${PINECONE_API_KEY}
    depends_on:
      - postgres
  
  postgres:
    image: postgres:14
    environment:
      - POSTGRES_DB=medical_rag
      - POSTGRES_USER=medical_user
      - POSTGRES_PASSWORD=medical_pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: medical-rag-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: medical-rag-backend
  template:
    metadata:
      labels:
        app: medical-rag-backend
    spec:
      containers:
      - name: backend
        image: medical-rag-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: medical-rag-secrets
              key: database-url
        - name: ANTHROPIC_API_KEY
          valueFrom:
            secretKeyRef:
              name: medical-rag-secrets
              key: anthropic-api-key
```

---

## Testing

### Unit Tests

```bash
cd backend
pytest tests/unit/
```

### Integration Tests

```bash
pytest tests/integration/
```

### E2E Tests

```bash
pytest tests/e2e/
```

### Manual Test Cases

#### Test 1: Basic Query
```bash
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the symptoms of diabetes?"}'
```

**Expected**:
- Status: 200
- Answer contains symptoms
- Citations present (3-5)
- Grounding score > 0.8
- Response time < 5s

#### Test 2: Emergency Detection
```bash
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "Severe chest pain, cannot breathe"}'
```

**Expected**:
- Status: 200
- is_emergency: true
- Answer: "Call 911 immediately"
- No RAG pipeline execution

#### Test 3: Multi-Turn Conversation
```bash
# Turn 1
curl -X POST "http://localhost:8000/api/chat/conversation" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is diabetes?",
    "history": []
  }'

# Turn 2 (use session_id from Turn 1)
curl -X POST "http://localhost:8000/api/chat/conversation" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How is it treated?",
    "session_id": "conv_abc123",
    "history": [...]
  }'
```

**Expected**:
- Context maintained
- Follow-up answer references previous
- Citations consistent

---

## Monitoring

### Health Checks

```bash
# Overall health
curl http://localhost:8000/health

# RAG services health
curl http://localhost:8000/api/chat/health
```

### Usage Statistics

```bash
# LLM usage
curl http://localhost:8000/api/chat/stats
```

**Response**:
```json
{
  "llm_usage": {
    "total_requests": 142,
    "input_tokens": 89342,
    "output_tokens": 45123,
    "estimated_cost_usd": 0.9456
  }
}
```

### Logs

```bash
# View logs
tail -f backend/logs/app.log

# Search logs
grep "ERROR" backend/logs/app.log
```

---

## Performance Tuning

### For Higher Quality

```python
# config.py
RAG_TOP_K = 20
RAG_RERANK_THRESHOLD = 0.5
RAG_MAX_CONTEXT_LENGTH = 5000
RAG_TEMPERATURE = 0.2
```

**Trade-offs**:
- ✅ Better grounding (0.90+)
- ✅ More citations (5-8)
- ❌ Slower (4-6s)
- ❌ Higher cost ($0.02/query)

### For Faster Responses

```python
# config.py
RAG_TOP_K = 5
RAG_RERANK_THRESHOLD = 0.2
RAG_MAX_CONTEXT_LENGTH = 3000
RAG_TEMPERATURE = 0.4
```

**Trade-offs**:
- ✅ Faster (2-3s)
- ✅ Lower cost ($0.01/query)
- ❌ Lower grounding (0.75)
- ❌ Fewer citations (2-3)

### Balanced (Recommended)

```python
# config.py (defaults)
RAG_TOP_K = 10
RAG_RERANK_THRESHOLD = 0.3
RAG_MAX_CONTEXT_LENGTH = 4000
RAG_TEMPERATURE = 0.3
```

**Balance**:
- Response time: 3-4s
- Grounding: 0.85-0.90
- Citations: 3-5
- Cost: $0.014/query

---

## Troubleshooting

### Issue: "Anthropic API key not set"

**Solution**:
```bash
export ANTHROPIC_API_KEY=sk-ant-...
# OR add to .env file
```

### Issue: "Failed to connect to database"

**Solution**:
```bash
# Check PostgreSQL is running
pg_isready

# Check connection string
echo $DATABASE_URL

# Test connection
psql $DATABASE_URL
```

### Issue: "Pinecone index not found"

**Solution**:
```bash
# Run initialization script
python scripts/init_vector_db.py

# OR create manually in Pinecone console
```

### Issue: Low grounding scores

**Solution**:
```python
# Increase retrieval
RAG_TOP_K = 20

# Lower rerank threshold
RAG_RERANK_THRESHOLD = 0.2

# Check document quality
curl http://localhost:8000/api/documents
```

### Issue: Slow responses

**Solution**:
```python
# Reduce top_k
RAG_TOP_K = 5

# Use streaming
# (frontend feature)

# Check API latency
curl -w "@curl-format.txt" http://localhost:8000/api/chat/health
```

---

## Security Considerations

### API Keys

**DO**:
- ✅ Store in environment variables
- ✅ Use secrets management (AWS Secrets Manager, HashiCorp Vault)
- ✅ Rotate regularly
- ✅ Limit scope/permissions

**DON'T**:
- ❌ Commit to Git
- ❌ Hardcode in code
- ❌ Share publicly
- ❌ Use in frontend

### Database

**DO**:
- ✅ Use SSL connections
- ✅ Encrypt sensitive data
- ✅ Regular backups
- ✅ Access controls

### API Endpoints

**DO**:
- ✅ Implement rate limiting
- ✅ Add authentication (Phase 5+)
- ✅ Validate input
- ✅ Sanitize output
- ✅ Use HTTPS in production

---

## Cost Management

### Estimated Costs (Monthly)

**10,000 queries/month**:
- OpenAI embeddings: $1.00
- Pinecone vector DB: $70.00
- Claude API: $135.00
- **Total**: ~$206/month

**100,000 queries/month**:
- OpenAI embeddings: $10.00
- Pinecone vector DB: $70.00
- Claude API: $1,350.00
- **Total**: ~$1,430/month

### Cost Optimization

1. **Cache Common Queries**
```python
# Use Redis for caching
# Reduce duplicate API calls
```

2. **Batch Processing**
```python
# Process multiple queries together
# Reduce API overhead
```

3. **Adjust Parameters**
```python
# Lower top_k = fewer embeddings
# Shorter context = fewer LLM tokens
```

4. **Monitor Usage**
```bash
# Track with /api/chat/stats endpoint
# Set up alerts for high usage
```

---

## Backup & Recovery

### Database Backup

```bash
# Backup
pg_dump medical_rag > backup.sql

# Restore
psql medical_rag < backup.sql
```

### Vector Database Backup

```python
# Export vectors
from backend.app.services.vector_db import PineconeVectorDB

vector_db = PineconeVectorDB()
vectors = vector_db.get_all_vectors()

# Save to file
import json
with open('vectors_backup.json', 'w') as f:
    json.dump(vectors, f)
```

---

## Scaling

### Horizontal Scaling

```yaml
# Increase replicas
replicas: 5

# Add load balancer
# Nginx, AWS ALB, GCP Load Balancer
```

### Vertical Scaling

```yaml
resources:
  limits:
    memory: "4Gi"
    cpu: "2"
  requests:
    memory: "2Gi"
    cpu: "1"
```

### Database Scaling

```yaml
# Read replicas
postgres-primary:
  image: postgres:14
postgres-replica:
  image: postgres:14
  environment:
    - POSTGRESQL_REPLICATION_MODE=replica
```

---

## Next Steps

1. **Verify Installation**
```bash
curl http://localhost:8000/api/chat/health
```

2. **Test Query**
```bash
curl -X POST "http://localhost:8000/api/chat/query" \
  -d '{"query": "What is diabetes?"}'
```

3. **Review Documentation**
- [PHASE_4_COMPLETE.md](../PHASE_4_COMPLETE.md)
- [PHASE_4_OVERVIEW.md](../PHASE_4_OVERVIEW.md)
- [RAG_PIPELINE.md](./RAG_PIPELINE.md)

4. **Proceed to Phase 5**
- Frontend development
- Chat interface
- User authentication

---

## Support

**Documentation**:
- API Docs: http://localhost:8000/api/docs
- Complete Guide: [PHASE_4_COMPLETE.md](../PHASE_4_COMPLETE.md)

**Health Check**:
```bash
curl http://localhost:8000/api/chat/health
```

**Logs**:
```bash
tail -f backend/logs/app.log
```

---

## Phase 4 Deployment Checklist

- [ ] Python 3.11+ installed
- [ ] PostgreSQL 14+ running
- [ ] Environment variables configured
- [ ] API keys obtained (Anthropic, OpenAI, Pinecone)
- [ ] Database initialized
- [ ] Vector DB initialized
- [ ] Dependencies installed
- [ ] Backend server running
- [ ] Health check passes
- [ ] Test query successful
- [ ] Logs monitoring configured
- [ ] Backup strategy in place

**When complete**: ✅ Phase 4 is DEPLOYED and OPERATIONAL!
