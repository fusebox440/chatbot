/**
 * TypeScript Types and Interfaces
 */

export interface User {
  id: string
  email: string
  username: string
  full_name: string
  role: 'user' | 'clinician' | 'admin' | 'superuser'
  is_active: boolean
  is_verified: boolean
  created_at: string
}

export interface Document {
  id: string
  name: string
  type: string
  size: number
  uploadedAt: string
  uploadedBy: string
  status: 'processing' | 'indexed' | 'failed'
  metadata: Record<string, any>
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations?: Citation[]
  timestamp: string
  confidence?: number
}

export interface Citation {
  id: string
  document_id: string
  document_name: string
  page?: number
  text: string
  relevance: number
}

export interface Conversation {
  id: string
  title: string
  created_at: string
  updated_at: string
  message_count: number
}

export interface ChatRequest {
  query: string
  session_id?: string
  max_sources?: number
}

export interface ChatResponse {
  answer: string
  citations: Citation[]
  confidence: number
  session_id: string
  response_time_ms: number
  sources_used: number
}

export interface AuditLog {
  id: string
  userId: string
  action: string
  query?: string
  response?: string
  timestamp: string
  ipAddress: string
}

export interface ApiResponse<T> {
  success: boolean
  data: T
  message?: string
  code?: string
}

export interface ApiError {
  code: string
  message: string
  status: number
  details?: Record<string, any>
}
