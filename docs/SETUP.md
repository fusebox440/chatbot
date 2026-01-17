# SETUP & INSTALLATION GUIDE

**Medical RAG Chatbot - Getting Started**

---

## TABLE OF CONTENTS

1. [Prerequisites](#prerequisites)
2. [Local Development Setup](#local-development-setup)
3. [Configuration](#configuration)
4. [Running the Application](#running-the-application)
5. [Verification & Testing](#verification--testing)
6. [Troubleshooting](#troubleshooting)

---

## PREREQUISITES

### System Requirements

- **Operating System**: Windows, macOS, or Linux
- **Disk Space**: At least 5GB for images and dependencies
- **RAM**: 4GB minimum (8GB recommended)
- **Internet**: Required for API calls and downloads

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.11+ | Backend runtime |
| Node.js | 18+ | Frontend tooling |
| Docker | 24+ | Containerization |
| Docker Compose | 2.0+ | Stack orchestration |
| Git | 2.0+ | Version control |
| PostgreSQL | 15+ | (Alternative to Docker) |
| Redis | 7+ | (Alternative to Docker) |

### Account Requirements

- **OpenAI API**: For embeddings (text-embedding-3-large)
- **Anthropic API**: For Claude LLM
- **Pinecone**: For vector database (free tier available)
- (Optional) **OAuth2 Provider**: Okta or Auth0 for enterprise SSO

---

## LOCAL DEVELOPMENT SETUP

### Step 1: Clone Repository

```bash
# Clone the project
git clone <repository-url>
cd medical-rag-chatbot
```

### Step 2: Install Prerequisites

#### On Windows (PowerShell):
```powershell
# Install Docker Desktop from https://www.docker.com/products/docker-desktop
# Install Node.js from https://nodejs.org/
# Install Python from https://www.python.org/

# Verify installations
docker --version
node --version
npm --version
python --version
```

#### On macOS:
```bash
# Using Homebrew (install from https://brew.sh/)
brew install python@3.11 node docker
brew install --cask docker

# Verify installations
docker --version
node --version
python --version
```

#### On Linux (Ubuntu/Debian):
```bash
# Update package manager
sudo apt-get update

# Install prerequisites
sudo apt-get install -y \
  python3.11 \
  python3-pip \
  node.js \
  npm \
  docker.io \
  docker-compose

# Add user to docker group (avoid sudo)
sudo usermod -aG docker $USER

# Verify installations
docker --version
node --version
python3 --version
```

### Step 3: Create Environment File

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials (see Configuration section below)
# Important: Fill in ALL API keys and credentials
```

### Step 4: Set Up Python Virtual Environment (Optional)

For local Python development outside Docker:

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install backend dependencies
cd backend
pip install -r requirements.txt
cd ..
```

### Step 5: Install Node Dependencies

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Navigate back
cd ..
```

---

## CONFIGURATION

### Required API Keys

**1. OpenAI API Key** (for embeddings)

```bash
# Get from: https://platform.openai.com/api-keys

# Add to .env:
OPENAI_API_KEY=sk-...
VECTOR_EMBEDDING_MODEL=text-embedding-3-large
```

**2. Anthropic API Key** (for Claude LLM)

```bash
# Get from: https://console.anthropic.com/

# Add to .env:
CLAUDE_API_KEY=sk-ant-...
LLM_MODEL=claude-3-5-sonnet-20241022
```

**3. Pinecone API Key** (for vector database)

```bash
# Get from: https://app.pinecone.io/

# Add to .env:
VECTOR_DB_TYPE=pinecone
PINECONE_API_KEY=...
PINECONE_ENVIRONMENT=gcp-starter
PINECONE_INDEX_NAME=medical-rag
```

### Database Configuration

**Development (Docker):**
```bash
# Already configured in docker-compose.yml
DATABASE_URL=postgresql://rag_user:rag_password@postgres:5432/medical_rag_db
REDIS_URL=redis://redis:6379/0
```

**Production Alternative (managed RDS):**
```bash
DATABASE_URL=postgresql://user:password@medical-rag-db.c123.us-east-1.rds.amazonaws.com:5432/medical_rag_db
```

### Authentication Configuration

```bash
# Generate a secure secret key (32+ characters)
# Option 1: Python
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Option 2: OpenSSL
openssl rand -base64 32

# Add to .env:
SECRET_KEY=<your-generated-key>
ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
JWT_REFRESH_EXPIRATION_DAYS=7
```

### Medical Domain Configuration

```bash
# In .env - these are good defaults:
CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K_RETRIEVAL=10
RERANKING_TOP_K=3
MIN_DOCUMENT_CONFIDENCE=0.75
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=2000
```

### Frontend Configuration

```bash
# In .env
VITE_API_BASE_URL=http://localhost:8000/api
```

### CORS Configuration

```bash
# In .env - allow frontend to access backend
CORS_ORIGINS=["http://localhost:3000","http://localhost:8000"]
ALLOWED_HOSTS=["localhost","127.0.0.1"]
```

### Complete .env Example

```ini
# ===== ENVIRONMENT =====
ENVIRONMENT=development
DEBUG=true

# ===== API KEYS =====
CLAUDE_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=...

# ===== DATABASE =====
DATABASE_URL=postgresql://rag_user:rag_password@postgres:5432/medical_rag_db
REDIS_URL=redis://redis:6379/0

# ===== AUTHENTICATION =====
SECRET_KEY=your-32-character-secret-key
ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# ===== VECTOR DATABASE =====
VECTOR_DB_TYPE=pinecone
PINECONE_ENVIRONMENT=gcp-starter
PINECONE_INDEX_NAME=medical-rag

# ===== RAG PIPELINE =====
CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K_RETRIEVAL=10
RERANKING_TOP_K=3
LLM_MODEL=claude-3-5-sonnet-20241022
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=2000

# ===== SECURITY =====
HIPAA_MODE=true
AUDIT_LOGGING_ENABLED=true
AUDIT_LOG_RETENTION_DAYS=2555

# ===== CORS =====
CORS_ORIGINS=["http://localhost:3000","http://localhost:8000"]
ALLOWED_HOSTS=["localhost","127.0.0.1"]

# ===== FRONTEND =====
VITE_API_BASE_URL=http://localhost:8000/api
```

---

## RUNNING THE APPLICATION

### Option 1: Using Docker Compose (Recommended)

#### Start All Services

```bash
# Navigate to project root
cd medical-rag-chatbot

# Build and start all services
docker-compose up -d

# Check status
docker-compose ps

# Expected output:
# NAME                STATUS
# medical-rag-postgres    Up (healthy)
# medical-rag-redis       Up (healthy)
# medical-rag-backend     Up (healthy)
# medical-rag-frontend    Up (healthy)
```

#### View Logs

```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f postgres

# Exit: Ctrl+C
```

#### Stop All Services

```bash
# Stop services
docker-compose down

# Stop and remove volumes (clean)
docker-compose down -v
```

### Option 2: Run Locally (Development)

#### Start Backend

```bash
# Terminal 1: Backend
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Start Frontend

```bash
# Terminal 2: Frontend
cd frontend
npm install
npm run dev
```

#### Start PostgreSQL & Redis

```bash
# Terminal 3: Databases (using Docker)
docker run -d -p 5432:5432 \
  -e POSTGRES_USER=rag_user \
  -e POSTGRES_PASSWORD=rag_password \
  -e POSTGRES_DB=medical_rag_db \
  postgres:15-alpine

docker run -d -p 6379:6379 redis:7-alpine
```

### Access the Application

| Service | URL | Purpose |
|---------|-----|---------|
| Frontend | http://localhost:3000 | Chat interface |
| Backend API | http://localhost:8000 | REST API |
| API Docs | http://localhost:8000/api/docs | Swagger UI |
| API RedDoc | http://localhost:8000/api/redoc | Alternative docs |
| Health Check | http://localhost:8000/health | System status |

---

## VERIFICATION & TESTING

### 1. Health Check

```bash
# Test backend health
curl http://localhost:8000/health

# Expected response:
{
  "status": "healthy",
  "environment": "development",
  "version": "1.0.0"
}
```

### 2. Test API Documentation

```bash
# Open in browser:
http://localhost:8000/api/docs

# Interactive API testing available
# Try endpoints from Swagger UI
```

### 3. Run Tests

```bash
# Unit tests
pytest tests/unit -v

# Integration tests
pytest tests/integration -v

# All tests with coverage
pytest --cov=app tests/ -v
```

### 4. Verify Frontend

```bash
# Open in browser:
http://localhost:3000

# You should see:
# ✓ Chat interface
# ✓ Document upload area
# ✓ Navigation menu
# ✓ No console errors
```

### 5. Verify API Connection

```bash
# Frontend console (F12 → Console tab)
# Should show:
# "API initialized: http://localhost:8000/api"

# No CORS errors
# No 404 errors
```

---

## TROUBLESHOOTING

### Common Issues

#### Issue: Docker containers won't start

```bash
# Check Docker daemon status
docker --version

# Try restarting Docker Desktop
# (On Windows/macOS: quit and restart Docker Desktop app)

# If using Linux:
sudo systemctl restart docker

# Check logs
docker-compose logs

# Rebuild images
docker-compose down
docker-compose build --no-cache
docker-compose up
```

#### Issue: Port already in use

```bash
# Find process using port
# On Windows (PowerShell):
Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess

# On macOS/Linux:
lsof -i :8000

# Kill process and retry:
# On Windows:
Stop-Process -Id <PID> -Force

# On macOS/Linux:
kill -9 <PID>
```

#### Issue: PostgreSQL connection refused

```bash
# Check PostgreSQL is running
docker ps | grep postgres

# Check logs
docker logs medical-rag-postgres

# Verify connection string in .env
DATABASE_URL=postgresql://rag_user:rag_password@postgres:5432/medical_rag_db

# If using local PostgreSQL:
psql -U rag_user -d medical_rag_db -h localhost
```

#### Issue: Frontend can't connect to backend

```bash
# Check CORS configuration in .env
CORS_ORIGINS=["http://localhost:3000","http://localhost:8000"]

# Restart backend
docker-compose restart backend

# Clear browser cache and reload
Ctrl+Shift+Delete (Windows/Linux)
Cmd+Shift+Delete (macOS)

# Check browser console (F12)
# Should show no CORS errors
```

#### Issue: API key errors

```bash
# Verify keys in .env are set
cat .env | grep API_KEY

# Re-download/generate keys from:
# OpenAI: https://platform.openai.com/api-keys
# Anthropic: https://console.anthropic.com/
# Pinecone: https://app.pinecone.io/

# Restart backend to reload .env
docker-compose restart backend

# Check backend logs for auth errors
docker-compose logs backend | grep -i "api"
```

#### Issue: High latency or timeouts

```bash
# Check system resources
docker stats

# If using Docker Desktop:
# Settings → Resources → Increase CPU/Memory allocation

# Monitor network:
docker-compose logs -f | grep -i "error\|timeout"

# Test individual services:
# Backend: curl http://localhost:8000/health
# Database: docker-compose exec postgres psql -U rag_user
# Redis: docker-compose exec redis redis-cli ping
```

### Getting Help

1. **Check logs**: `docker-compose logs <service>`
2. **Review documentation**: [ARCHITECTURE.md](ARCHITECTURE.md), [RAG_PIPELINE.md](RAG_PIPELINE.md)
3. **Check error codes**: See `app/core/exceptions.py`
4. **API documentation**: http://localhost:8000/api/docs

---

## NEXT STEPS

Once setup is complete:

1. **Phase 3**: Database Models & Migrations
2. **Phase 4**: Document Ingestion Pipeline
3. **Phase 5**: RAG Pipeline Core Implementation
4. **Phase 6**: Frontend Components
5. **Phase 7**: Testing & Optimization
6. **Phase 8**: Production Deployment

---

**Last Updated**: January 13, 2026  
**Status**: Phase 2 Complete  
**Questions?**: See [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
