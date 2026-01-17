# Medical RAG Chatbot - Frontend

React-based chat interface for the Medical RAG Chatbot system.

## Features

- 🔐 User authentication (login/signup)
- 💬 Real-time chat interface
- 📚 Conversation history
- 🔍 Citation display with sources
- 📱 Responsive design
- 🎨 Modern UI with TailwindCSS

## Quick Start

```bash
# Install dependencies
npm install

# Set up environment
cp .env.example .env
# Edit .env with your API URL

# Start development server
npm run dev

# Open http://localhost:3000
```

## Build

```bash
# Build for production
npm run build

# Preview production build
npm run preview
```

## Environment Variables

Create a `.env` file:

```env
VITE_API_BASE_URL=http://localhost:8000/api
VITE_APP_NAME=Medical RAG Chatbot
VITE_APP_VERSION=1.0.0
```

## Documentation

See [PHASE_6_COMPLETE.md](../PHASE_6_COMPLETE.md) for comprehensive documentation.

## Technology

- React 18.2 + TypeScript 5.3
- Vite 5.0 (build tool)
- TailwindCSS 3.4 (styling)
- React Router 6.20 (routing)
- Zustand 4.4 (state)
- Axios 1.6 (HTTP)
