# QUICK START GUIDE

**Medical RAG Chatbot - Get Started in 5 Minutes**

---

## 1. CLONE & CONFIGURE (1 min)

```bash
cd medical-rag-chatbot
cp .env.example .env
# Edit .env with your API keys
```

## 2. START SERVICES (1 min)

```bash
docker-compose up -d
```

Wait for all services to be healthy:
```bash
docker-compose ps
```

## 3. VERIFY INSTALLATION (1 min)

```bash
# Backend health check
curl http://localhost:8000/health

# Open browser windows:
# Frontend:  http://localhost:3000
# API Docs:  http://localhost:8000/api/docs
# Health:    http://localhost:8000/health
```

## 4. EXPLORE (2 min)

- **API Documentation**: http://localhost:8000/api/docs (interactive Swagger UI)
- **Frontend**: http://localhost:3000 (React interface - under development)
- **Setup Guide**: See `docs/SETUP.md` for detailed instructions
- **Architecture**: See `docs/ARCHITECTURE.md` for system design

---

## ESSENTIAL DOCUMENTATION

| Document | Time | Purpose |
|----------|------|---------|
| [README.md](README.md) | 5 min | Project overview |
| [docs/SETUP.md](docs/SETUP.md) | 15 min | Installation & configuration |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 30 min | System design & components |
| [docs/RAG_PIPELINE.md](docs/RAG_PIPELINE.md) | 20 min | RAG workflow details |
| [docs/HIPAA_COMPLIANCE.md](docs/HIPAA_COMPLIANCE.md) | 20 min | Security & compliance |

---

## USEFUL COMMANDS

```bash
# View all service logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Stop services
docker-compose down

# Restart everything
docker-compose down && docker-compose up -d

# Run tests
pytest tests/ -v

# Generate secret key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Access PostgreSQL directly
docker-compose exec postgres psql -U rag_user -d medical_rag_db

# Access Redis CLI
docker-compose exec redis redis-cli
```

---

## FOLDER STRUCTURE AT A GLANCE

```
medical-rag-chatbot/
├── backend/              # FastAPI backend (Python)
│   ├── app/
│   │   ├── main.py       # Entry point
│   │   ├── core/         # Config, logging, constants, exceptions
│   │   ├── api/          # (Coming Phase 3: endpoints)
│   │   ├── services/     # (Coming Phase 3: business logic)
│   │   ├── models/       # (Coming Phase 3: database models)
│   │   └── db/           # (Coming Phase 3: database setup)
│   └── requirements.txt   # Python dependencies
│
├── frontend/             # React frontend (TypeScript)
│   ├── src/
│   │   ├── components/   # React components (coming)
│   │   ├── pages/        # Page components (coming)
│   │   ├── services/     # API client, auth service
│   │   ├── types/        # TypeScript interfaces
│   │   └── auth/         # Authentication
│   └── package.json      # Node dependencies
│
├── data_ingestion/       # Document pipeline (Python)
│   ├── parsers/          # PDF, Word, Markdown, Web
│   ├── chunker.py        # Document chunking
│   ├── embedder.py       # Embedding generation
│   ├── validator.py      # Quality validation
│   └── ingest.py         # Main orchestration
│
├── docker/               # Container configs
│   ├── docker-compose.yml
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── Dockerfile.ingestion
│
├── docs/                 # Documentation
│   ├── ARCHITECTURE.md   # System design
│   ├── SETUP.md         # Installation guide
│   ├── RAG_PIPELINE.md  # RAG workflow
│   ├── HIPAA_COMPLIANCE.md
│   └── CHANGE_LOG.md    # Phase tracking
│
├── tests/                # Test suites
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── e2e/              # End-to-end tests
│
├── scripts/              # Development scripts
│   ├── dev.sh
│   ├── init_vector_db.py
│   └── test_ingestion.py
│
├── .env.example          # Configuration template
├── .gitignore            # Git rules
├── README.md             # Project overview
└── PHASE_2_COMPLETE.md   # Phase 2 summary
```

---

## CONFIGURATION QUICK REFERENCE

**File**: `.env`

**Critical Keys** (must be filled):
```
CLAUDE_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=...
SECRET_KEY=<generated-key>
```

**Database** (Docker sets these automatically):
```
DATABASE_URL=postgresql://rag_user:rag_password@postgres:5432/medical_rag_db
REDIS_URL=redis://redis:6379/0
```

**API URLs** (for local dev):
```
VITE_API_BASE_URL=http://localhost:8000/api
```

---

## TROUBLESHOOTING

**Port already in use?**
```bash
# Find and kill process
lsof -i :8000  # Find PID
kill -9 <PID>  # Kill it
```

**Docker won't start?**
```bash
# Rebuild images
docker-compose build --no-cache
docker-compose up -d
```

**Can't connect to backend?**
```bash
# Check logs
docker-compose logs backend

# Verify service is running
docker-compose ps
```

**CORS errors in frontend?**
```bash
# Make sure CORS_ORIGINS in .env includes http://localhost:3000
# Restart backend after changing .env
docker-compose restart backend
```

---

## NEXT STEPS

1. **Read SETUP.md** for detailed configuration
2. **Review ARCHITECTURE.md** to understand the system
3. **Get API Keys** (OpenAI, Anthropic, Pinecone)
4. **Fill .env** with your credentials
5. **Start Docker services** with `docker-compose up -d`
6. **Explore API docs** at http://localhost:8000/api/docs

---

## KEY STATISTICS

- **Backend**: FastAPI (Python 3.11)
- **Frontend**: React 18 + TypeScript
- **Database**: PostgreSQL 15
- **Cache**: Redis 7
- **Vector DB**: Pinecone
- **LLM**: Claude 3.5 Sonnet
- **Embeddings**: OpenAI text-embedding-3-large
- **Documentation**: 250+ pages
- **Files Created**: 60+

---

**Ready to dig deeper?** → Type `NEXT` to start Phase 3!

For detailed guides, see the [docs](docs/) folder.
