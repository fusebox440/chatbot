# Phase 6 - Installation & Setup Guide

Step-by-step guide to run the completed Phase 6 frontend application.

---

## Prerequisites

- ✅ Node.js 18+ installed
- ✅ npm 9+ installed
- ✅ Backend API running (from Phase 5)

---

## Installation Steps

### 1. Navigate to Frontend Directory

```powershell
cd c:\Users\HP\Desktop\project_project\medical-rag-chatbot\frontend
```

### 2. Install Dependencies

```powershell
npm install
```

**Expected packages installed:**
- react, react-dom (18.2.0)
- react-router-dom (6.20.0)
- typescript (5.3.3)
- vite (5.0.8)
- tailwindcss (3.4.1)
- axios (1.6.2)
- zustand (4.4.1)
- lucide-react (0.304.0)
- react-markdown (9.0.1)
- date-fns (2.30.0)
- ...and more

**Time:** ~2-3 minutes

### 3. Configure Environment

```powershell
# Copy environment template
copy .env.example .env

# .env file should contain:
# VITE_API_BASE_URL=http://localhost:8000/api
# VITE_APP_NAME=Medical RAG Chatbot
# VITE_APP_VERSION=1.0.0
```

### 4. Verify Backend is Running

Open a new PowerShell terminal and start the backend:

```powershell
cd c:\Users\HP\Desktop\project_project\medical-rag-chatbot\backend

# Set environment variables
$env:CLAUDE_API_KEY = "your-api-key"
$env:SECRET_KEY = "your-secret-key"
$env:DATABASE_URL = "sqlite:///local.db"

# Start backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Verify backend is running:**
- Open browser: http://localhost:8000/docs
- Should see FastAPI Swagger UI

### 5. Start Frontend Development Server

Back in the frontend terminal:

```powershell
npm run dev
```

**Output should show:**
```
VITE v5.0.8  ready in XXX ms

➜  Local:   http://localhost:3000/
➜  Network: use --host to expose
➜  press h to show help
```

### 6. Open Application

- Open browser: http://localhost:3000
- You should see the login page

---

## First Time Usage

### Register a New User

1. Navigate to http://localhost:3000/signup
2. Fill in the form:
   - **Full Name:** John Doe
   - **Username:** johndoe
   - **Email:** john@example.com
   - **Password:** Password123 (must have uppercase, lowercase, number)
   - **Confirm Password:** Password123
3. Click "Create Account"
4. Auto-redirected to chat interface

### Login with Existing User

1. Navigate to http://localhost:3000/login
2. Enter credentials:
   - **Email:** john@example.com
   - **Password:** Password123
3. Click "Sign In"
4. Redirected to chat interface

### Start Chatting

1. Chat interface should load
2. Type a medical question: "What are the symptoms of diabetes?"
3. Press Enter or click Send
4. Wait for AI response with citations
5. View sources below the response

---

## Troubleshooting

### Issue: npm install fails

**Solution:**
```powershell
# Clear cache
npm cache clean --force

# Delete node_modules and package-lock.json
Remove-Item -Recurse -Force node_modules
Remove-Item package-lock.json

# Reinstall
npm install
```

### Issue: Cannot connect to backend API

**Check:**
1. Backend is running on port 8000
2. `.env` file has correct `VITE_API_BASE_URL`
3. No firewall blocking localhost connections

**Solution:**
```powershell
# Test backend directly
curl http://localhost:8000/api/chat/health
# Should return: {"status":"healthy"}
```

### Issue: TypeScript errors in editor

**Solution:**
```powershell
# Restart TypeScript server in VS Code
# Ctrl+Shift+P → "TypeScript: Restart TS Server"

# Or run type check
npm run type-check
```

### Issue: Vite port 3000 already in use

**Solution:**
```powershell
# Use different port
npm run dev -- --port 3001
```

### Issue: Login fails with 401 error

**Check:**
1. Backend is running
2. User exists in database
3. Password is correct
4. Backend `SECRET_KEY` is set

**Debug:**
```powershell
# Check backend logs for errors
# Look for authentication failures
```

---

## Development Commands

```powershell
# Start dev server with hot reload
npm run dev

# Build production bundle
npm run build

# Preview production build
npm run preview

# Run linter
npm run lint

# Type check without emitting
npm run type-check
```

---

## File Structure After Installation

```
frontend/
├── node_modules/          # Dependencies (after npm install)
├── dist/                  # Production build (after npm run build)
├── src/
│   ├── App.tsx
│   ├── main.tsx
│   ├── auth/
│   ├── components/
│   ├── pages/
│   ├── services/
│   └── types/
├── .env                   # Your environment variables
├── .env.example           # Environment template
├── package.json
├── tsconfig.json
├── vite.config.ts
└── README.md
```

---

## Next Steps

1. **Test Authentication:**
   - Register new users
   - Login/logout
   - Protected routes

2. **Test Chat Interface:**
   - Send messages
   - View citations
   - Create conversations
   - Delete conversations

3. **Customize:**
   - Change theme colors in tailwind.config.js
   - Modify UI text
   - Add new features

4. **Deploy:**
   - Build for production: `npm run build`
   - Deploy to Vercel/Netlify/AWS
   - Configure production environment variables

---

## Production Build

### Build

```powershell
npm run build
```

**Output:**
```
vite v5.0.8 building for production...
✓ XXX modules transformed.
dist/index.html                  X.XX kB
dist/assets/index-XXXXX.js      XXX.XX kB │ gzip: XX.XX kB
✓ built in XXXms
```

### Test Production Build

```powershell
npm run preview
```

Open http://localhost:4173 to test production build

### Deploy

**Option 1: Vercel**
```powershell
npm install -g vercel
vercel deploy --prod
```

**Option 2: Netlify**
```powershell
npm install -g netlify-cli
netlify deploy --prod --dir=dist
```

**Option 3: Docker**
```dockerfile
FROM node:18-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

```powershell
docker build -t medical-rag-frontend .
docker run -p 80:80 medical-rag-frontend
```

---

## Environment Variables Reference

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| VITE_API_BASE_URL | Backend API URL | http://localhost:8000/api | Yes |
| VITE_APP_NAME | Application name | Medical RAG Chatbot | No |
| VITE_APP_VERSION | Version number | 1.0.0 | No |

---

## Support

**Documentation:**
- [PHASE_6_COMPLETE.md](../PHASE_6_COMPLETE.md) - Comprehensive docs
- [PHASE_6_OVERVIEW.md](../PHASE_6_OVERVIEW.md) - Quick reference
- [API_REFERENCE.md](../docs/API_REFERENCE.md) - API docs

**Common Issues:**
- Port conflicts
- Backend connection errors
- Authentication failures
- TypeScript errors (install dependencies)

---

**Status:** ✅ Ready for Installation  
**Version:** 1.0.0  
**Date:** January 13, 2026
