# FREE LOCAL TEST MODE GUIDE

## Overview

The Medical RAG Chatbot now supports a **FREE LOCAL TEST MODE** that allows you to validate the entire RAG system without spending money on API services.

### When to Use Free Mode

✅ **Perfect For:**
- Development and testing
- Proof of concept validation
- Learning how the RAG pipeline works
- Validating document ingestion
- Local experimentation before production

❌ **Not For:**
- Production deployments (responses are mock/synthetic)
- Patient-facing applications (needs real Claude)
- Critical decision making (mock LLM for testing only)

---

## Quick Start (2 Minutes)

### 1. Enable Free Mode

Edit your `.env` file:
```bash
USE_FREE_MODE=true
```

### 2. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

The installation will include:
- `chromadb` - Local vector storage (no cloud required)
- `sentence-transformers` - Free embeddings (all-MiniLM-L6-v2, 384 dimensions)
- All production dependencies (in case you switch back)

### 3. Start the Backend

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

### 4. Upload a Test Document

```bash
curl -X POST "http://localhost:8000/api/ingest/upload" \
  -F "file=@sample.pdf" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

Or use the frontend UI at `http://localhost:5173`

### 5. Ask a Question

```bash
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "query": "What does the document say about treatment?"
  }'
```

**Response will include `[FREE MODE]` tag so you know it's using mock LLM:**

```json
{
  "answer": "[FREE MODE] Based on the provided context: ...",
  "citations": [...],
  "status": "success"
}
```

---

## What Free Mode Actually Does

### Component Switching

When `USE_FREE_MODE=true`, these components automatically switch:

| Component | Production | Free Mode |
|-----------|-----------|-----------|
| **LLM** | Claude 3 Opus (Anthropic) | Mock LLM (structured responses) |
| **Embeddings** | OpenAI text-embedding-3-large (3072 dim) | sentence-transformers all-MiniLM-L6-v2 (384 dim) |
| **Vector DB** | Pinecone (cloud) | ChromaDB (local `./local_chroma`) |
| **Storage** | Cloud + PostgreSQL | Local files + PostgreSQL |
| **Cost** | $$ per query | $0 |

### Architecture Overview

```
User Query
    ↓
[Query Processing] (same in both modes)
    ↓
[Embeddings Provider] ← USE_FREE_MODE flag
    ├─ Production: OpenAI (requires API key)
    └─ Free: sentence-transformers (no API key)
    ↓
[Vector Store Provider] ← USE_FREE_MODE flag
    ├─ Production: Pinecone (cloud index)
    └─ Free: ChromaDB (local ./local_chroma)
    ↓
[RAG Pipeline]
    ├─ Retrieve relevant chunks
    ├─ Rerank by relevance
    ├─ Assemble context
    ↓
[LLM Provider] ← USE_FREE_MODE flag
    ├─ Production: Claude API (real responses)
    └─ Free: Mock LLM (synthetic responses)
    ↓
[Response] with citations and metadata
```

---

## Understanding Free Mode Responses

### Mock LLM Behavior

The Mock LLM in free mode:

1. **Returns structured responses** based on the provided context
2. **Tags answers with `[FREE MODE]`** so you know it's not real Claude
3. **Uses exact sentences** from the context (no hallucination in free mode!)
4. **Returns "I don't know"** if no relevant context was found

### Example Response

```
User: "What are the symptoms of Type 2 diabetes?"

[FREE MODE] Based on the provided context: Type 2 diabetes typically presents with 
increased thirst, frequent urination, fatigue, and blurred vision. In some cases, 
symptoms develop slowly over years and you might not notice them.

[Source 1: Diabetes_Guide.pdf, Section: Symptoms]
[Source 2: Medical_Reference.pdf, Section: Type 2 Diabetes]

Grounding Score: 95%
Retrieval Results: 12
Reranked Results: 5
```

---

## File Organization

### Free Mode Data Location

All free mode data is stored locally:

```
medical-rag-chatbot/
  local_chroma/                 ← ChromaDB persistent storage
    ├── [collection_data]
    └── [metadata]
  
  backend/
    app/
      ai/
        embeddings.py           ← Abstraction layer (SentenceTransformers + OpenAI)
        vector_store.py         ← Abstraction layer (ChromaDB + Pinecone)
        llm.py                  ← Abstraction layer (Mock + Claude)
        __init__.py
```

**This is fully local and can be deleted anytime - no data on external servers.**

---

## Switching Between Modes

### Switch to Production

Edit `.env`:
```bash
USE_FREE_MODE=false
```

Then set your production API keys:
```bash
ANTHROPIC_API_KEY=sk-ant-xxxx...
OPENAI_API_KEY=sk-xxxx...
PINECONE_API_KEY=xxx...
```

Restart the server - it will immediately use production services!

### Switch Back to Free

Edit `.env`:
```bash
USE_FREE_MODE=true
```

Restart - no API keys needed, uses local ChromaDB and mock LLM!

**No code changes needed - purely configuration-driven.**

---

## Testing the Full RAG Pipeline

### Step 1: Prepare Test Documents

Create sample documents (PDF, DOCX, TXT, MD):
```
sample.pdf  - Medical information about a condition
test.docx   - Treatment guidelines
notes.txt   - Clinical notes
```

### Step 2: Upload Documents

**Using cURL:**
```bash
curl -X POST "http://localhost:8000/api/ingest/upload" \
  -F "file=@sample.pdf" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Or use the Frontend UI:**
- Navigate to http://localhost:5173
- Go to Documents/Ingest
- Upload files via drag-and-drop

### Step 3: Query and Verify

Test various query types:

```bash
# Simple factual query
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the main topic?"}'

# Specific information retrieval
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the key points about treatment?"}'

# Complex reasoning
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare symptoms vs treatment approaches"}'
```

### Step 4: Validate Results

Check the response for:

- ✅ `[FREE MODE]` tag in answer (confirms using free mode)
- ✅ Citations with document names and sections
- ✅ Grounding score > 70% (shows answer matches context)
- ✅ No API key errors (proves it's using local components)
- ✅ Fast response time (local ChromaDB is fast!)

---

## Embedding Dimensions Note

### Important: Different Dimensions Between Modes

| Mode | Embedding Model | Dimensions | Notes |
|------|-----------------|-----------|-------|
| **Free** | sentence-transformers all-MiniLM-L6-v2 | 384 | Smaller, faster, fine for testing |
| **Production** | OpenAI text-embedding-3-large | 3072 | Larger, more expressive, production-grade |

**What This Means:**
- Free mode documents will use 384-dimensional embeddings
- Production mode documents will use 3072-dimensional embeddings
- They're **not interchangeable** - ChromaDB and Pinecone use different dimensions
- This is intentional - free mode uses smaller model for speed
- When switching to production, re-ingest documents to get 3072-dim embeddings

---

## Performance Expectations

### Free Mode Performance

- **Embedding Speed**: ~50-100 ms (per query, local)
- **Vector Search**: ~5-20 ms (local ChromaDB, very fast)
- **LLM Response**: ~10-50 ms (mock LLM is instant)
- **Total Latency**: ~100-200 ms (very fast, local only!)
- **Memory Usage**: ~500 MB (sentence-transformers model + ChromaDB)

### Production Mode Performance (for comparison)

- **Embedding Speed**: ~500-1000 ms (API call to OpenAI)
- **Vector Search**: ~100-300 ms (cloud Pinecone, network latency)
- **LLM Response**: ~1000-3000 ms (Claude API response time)
- **Total Latency**: ~2-5 seconds (typical production)
- **Cost**: $0.002-0.01 per query

**Free mode is FASTER because everything is local!**

---

## Troubleshooting

### Issue: "chromadb module not found"

**Solution:** Install free mode dependencies
```bash
pip install chromadb==0.4.21 sentence-transformers==2.2.2
```

### Issue: "sentence_transformers model not found"

**Solution:** First query downloads the model (~100 MB)
```bash
# This is normal - just wait for first embedding to complete
```

### Issue: "local_chroma folder taking up space"

**Solution:** Delete it anytime (fully local, can recreate)
```bash
rm -rf local_chroma/
# Next upload/query will recreate it
```

### Issue: "Getting 3072-dimensional embeddings still"

**Solution:** You might be in production mode
```bash
# Check .env file
cat .env | grep USE_FREE_MODE

# Ensure it says:
USE_FREE_MODE=true
```

### Issue: "Production mode but using mock LLM"

**Solution:** Check API keys in .env
```bash
# Free mode doesn't need valid keys, but production does
ANTHROPIC_API_KEY=sk-ant-xxxx...  # Required for production
OPENAI_API_KEY=sk-xxxx...          # Required for production
```

---

## Development Workflow

### Recommended Workflow

1. **Start in Free Mode** (for initial development)
   - Get the RAG pipeline working
   - Test document ingestion
   - Validate retrieval logic
   - No API costs while developing

2. **Test Production Components** (add by add)
   - Switch to production embeddings: `USE_FREE_MODE=false` + set `OPENAI_API_KEY`
   - Verify 3072-dim embeddings work with Pinecone
   - Then add Claude: set `ANTHROPIC_API_KEY`
   - Validate full production flow

3. **Deploy to Production**
   - Ensure `USE_FREE_MODE=false`
   - Verify all API keys are set
   - Monitor costs and performance
   - Switch back to free mode anytime to debug

---

## Comparison: Free Mode vs Production

### Data Privacy

| Aspect | Free Mode | Production |
|--------|-----------|-----------|
| Data Storage | Local `./local_chroma` | Local PostgreSQL + Pinecone Cloud |
| API Calls | None | OpenAI + Anthropic + Pinecone |
| External Logs | None | External (logs may be retained) |
| HIPAA Compliance | Local only | Requires HIPAA agreements |

### Accuracy & Quality

| Aspect | Free Mode | Production |
|--------|-----------|-----------|
| Embeddings | Good (384-dim) | Excellent (3072-dim) |
| Retrieval | Good (local ChromaDB) | Excellent (cloud Pinecone) |
| LLM Answers | Mock/Structured | Real Claude (state-of-the-art) |
| Citations | Accurate (source tracking) | Accurate (source tracking) |
| Hallucination Risk | None (mock LLM is literal) | Low (Claude is careful) |

### Scalability

| Aspect | Free Mode | Production |
|--------|-----------|-----------|
| Documents | Up to 1000s (local) | Millions (cloud Pinecone) |
| Users | Single/small team | Enterprise |
| Queries/second | <10 (single machine) | 1000+ (cloud infrastructure) |
| Availability | Local only | 99.9% SLA (Pinecone) |

---

## Next Steps

1. ✅ Enable `USE_FREE_MODE=true` in `.env`
2. ✅ Upload your first test document
3. ✅ Ask a question and see the full RAG pipeline in action
4. ✅ When ready, switch `USE_FREE_MODE=false` and add production API keys
5. ✅ Monitor costs and performance metrics

---

## FAQ

**Q: Will my free mode documents transfer to production?**
A: No. Free mode uses 384-dim embeddings (sentence-transformers), production uses 3072-dim (OpenAI). You'll need to re-ingest documents for production to get correct embeddings.

**Q: Is free mode suitable for demos?**
A: Yes! Perfect for demos - fast, no API costs, and clear `[FREE MODE]` tags so viewers know it's not production.

**Q: Can I run both modes simultaneously?**
A: Not recommended - they use different embeddings dimensions. Switch via `USE_FREE_MODE` flag.

**Q: What if I don't have API keys?**
A: Just use free mode! It requires no API keys, no credits, no setup.

**Q: Is the mock LLM realistic?**
A: It returns real sentences from your documents, so it looks realistic. But it's not Claude - it's for testing the retrieval pipeline, not for actual medical advice.

**Q: How much does free mode cost?**
A: **Completely free.** ChromaDB is local, sentence-transformers is open source, mock LLM uses no API calls.

---

## Support & Questions

For issues or questions:
1. Check troubleshooting section above
2. Review log files in `backend/logs/`
3. Check ChromaDB status: `ls -la local_chroma/`
4. Verify embedding dimensions match mode (384 = free, 3072 = production)

---

**Happy testing! 🚀**
