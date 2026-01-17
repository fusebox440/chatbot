# PHASE 6 — FRONTEND OVERVIEW

Quick reference guide for the React frontend chat application.

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
cd frontend
npm install

# 2. Configure environment
copy .env.example .env
# Edit .env with your API URL

# 3. Start development server
npm run dev

# 4. Open browser
# Navigate to http://localhost:3000
```

---

## 📁 Project Structure

```
frontend/src/
├── App.tsx                    # Main routing
├── main.tsx                   # Entry point
├── auth/AuthContext.tsx       # Auth state (Zustand)
├── pages/
│   ├── LoginPage.tsx          # Login form
│   ├── SignupPage.tsx         # Registration
│   └── ChatPage.tsx           # Chat interface
├── components/
│   ├── ChatSidebar.tsx        # Conversation list
│   ├── ChatWindow.tsx         # Message display
│   ├── ChatInput.tsx          # Input field
│   ├── MessageBubble.tsx      # Message rendering
│   └── ProtectedRoute.tsx     # Route guard
├── services/
│   ├── api.ts                 # Base HTTP client
│   ├── authService.ts         # Auth API
│   └── chatService.ts         # Chat API
└── types/index.ts             # TypeScript types
```

---

## 🔑 Key Features

### 1. Authentication
- **Login:** Email/password authentication with JWT
- **Signup:** User registration with validation
- **Protected Routes:** Auto-redirect to login
- **Session Persistence:** Token stored in localStorage

### 2. Chat Interface
- **Real-time Messaging:** Send and receive messages
- **Citation Display:** Source references with relevance scores
- **Markdown Rendering:** Code blocks with syntax highlighting
- **Confidence Scores:** AI response confidence percentage

### 3. Conversation Management
- **History Sidebar:** List of all conversations
- **New Chat:** Start fresh conversation
- **Select Conversation:** Load previous messages
- **Delete Conversation:** Remove from history

---

## 🛠️ Technology Stack

| Component | Technology |
|-----------|-----------|
| Framework | React 18.2 |
| Language | TypeScript 5.3 |
| Build Tool | Vite 5.0 |
| Styling | TailwindCSS 3.4 |
| Routing | React Router 6.20 |
| State | Zustand 4.4 |
| HTTP | Axios 1.6 |
| Markdown | React Markdown 9.0 |

---

## 📡 API Integration

### Authentication Flow

```typescript
// Login
const response = await authService.login(email, password)
localStorage.setItem('token', response.access_token)

// Get User Profile
const user = await authService.getCurrentUser()

// Logout
await authService.logout()
```

### Chat Flow

```typescript
// Send Message
const response = await chatService.sendMessage(query, sessionId)
// Returns: { answer, citations, confidence, session_id }

// Load Conversations
const conversations = await chatService.getConversations()

// Load Messages
const messages = await chatService.getConversationMessages(conversationId)
```

---

## 🎨 Component Guide

### ChatPage
**Main container:** Manages state, coordinates sidebar and chat window

**State:**
- conversations: All user conversations
- currentConversationId: Active conversation
- messages: Current conversation messages
- isLoading: Message send status

### ChatSidebar
**Conversation navigation:** List, create, delete conversations

**Features:**
- Collapsible (80px / 320px)
- Active conversation highlight
- Delete on hover
- User profile footer

### ChatWindow
**Message display:** Renders all messages in conversation

**Features:**
- Auto-scroll to bottom
- Empty state welcome
- Loading indicator
- Citation display

### MessageBubble
**Individual message:** Renders user/assistant messages

**Features:**
- Role-based styling (blue/gray)
- Markdown with code highlighting
- Citation cards
- Timestamp and confidence

### ChatInput
**Message composition:** Auto-expanding textarea

**Features:**
- Enter to send
- Shift+Enter for newline
- Send button with disabled state
- Max height with scroll

---

## ⚙️ Configuration

### Environment Variables (.env)

```env
VITE_API_BASE_URL=http://localhost:8000/api
VITE_APP_NAME=Medical RAG Chatbot
VITE_APP_VERSION=1.0.0
```

### Path Aliases

```typescript
import Component from '@/components/Component'
import { useAuth } from '@/auth/AuthContext'
import { chatService } from '@/services/chatService'
import { ChatMessage } from '@/types/index'
```

---

## 🧪 Development Commands

```bash
# Development server (hot reload)
npm run dev

# Type checking
npm run type-check

# Linting
npm run lint

# Production build
npm run build

# Preview production build
npm run preview
```

---

## 🎯 User Flows

### Registration Flow
1. Navigate to `/signup`
2. Fill form (email, username, password, full name)
3. Submit → Auto-login
4. Redirect to `/chat`

### Login Flow
1. Navigate to `/login`
2. Enter email and password
3. Submit → Store token
4. Fetch user profile
5. Redirect to `/chat`

### Chat Flow
1. Click "New Chat" or select conversation
2. Type message in input
3. Press Enter or click Send
4. User message appears immediately
5. Loading indicator shown
6. Assistant response appears with citations
7. Conversation auto-saved

---

## 🔒 Security Features

### Authentication
- JWT tokens with 24-hour expiration
- Refresh token (7 days)
- Auto-logout on 401 errors
- Protected routes

### Data Protection
- No sensitive data in tokens
- HTTPS in production
- XSS prevention (React built-in)
- Input sanitization

---

## 📱 Responsive Design

- **Desktop:** Full sidebar, max-width chat (1024px)
- **Tablet:** Collapsible sidebar
- **Mobile:** Bottom navigation (future)

---

## 🐛 Common Issues

**API Connection Failed:**
```bash
# Check backend is running
cd backend
uvicorn app.main:app --reload

# Verify VITE_API_BASE_URL in .env
```

**Path Alias Errors:**
```bash
# Ensure tsconfig.json and vite.config.ts match
# Restart dev server after changes
```

**Token Expired:**
```bash
# Clear localStorage and re-login
localStorage.clear()
window.location.href = '/login'
```

---

## 📊 File Sizes

| Component | Lines | Size |
|-----------|-------|------|
| ChatPage.tsx | 120 | 3.5 KB |
| LoginPage.tsx | 120 | 3.8 KB |
| SignupPage.tsx | 150 | 4.5 KB |
| ChatSidebar.tsx | 140 | 4.2 KB |
| ChatWindow.tsx | 80 | 2.5 KB |
| MessageBubble.tsx | 120 | 3.8 KB |
| ChatInput.tsx | 70 | 2.0 KB |
| authService.ts | 80 | 2.2 KB |
| chatService.ts | 70 | 2.0 KB |

**Total:** ~1,500 lines of TypeScript/React code

---

## 🚢 Deployment

### Build for Production

```bash
npm run build
# Output: dist/ folder (optimized, minified)
```

### Deploy Options

**Vercel:**
```bash
vercel deploy --prod
```

**Netlify:**
```bash
netlify deploy --prod
```

**Docker:**
```bash
docker build -t medical-rag-frontend .
docker run -p 80:80 medical-rag-frontend
```

---

## 📚 Documentation

- **Full Documentation:** [PHASE_6_COMPLETE.md](PHASE_6_COMPLETE.md)
- **API Reference:** [docs/API_REFERENCE.md](docs/API_REFERENCE.md)
- **Backend Setup:** [docs/SETUP.md](docs/SETUP.md)
- **Project README:** [README.md](README.md)

---

## ✅ Phase 6 Checklist

- [x] Authentication pages (Login, Signup)
- [x] Protected routes with redirect
- [x] Chat interface with message display
- [x] Conversation sidebar with history
- [x] Message input with auto-expand
- [x] Citation display with sources
- [x] Backend API integration
- [x] JWT token management
- [x] Error handling
- [x] Responsive design
- [x] TypeScript types
- [x] Environment configuration
- [x] Production build setup
- [x] Documentation

---

**Phase 6 Status:** ✅ Complete  
**Next Phase:** Testing & Deployment  
**Version:** 1.0.0  
**Date:** January 13, 2026
