/**
 * Chat Service - API Integration
 */

import { apiClient } from './api'
import { ChatMessage, Citation } from '@/types/index'

export interface ChatQueryRequest {
  query: string
  session_id?: string
  max_sources?: number
}

export interface ChatQueryResponse {
  answer: string
  citations: Citation[]
  confidence: number
  session_id: string
  response_time_ms: number
  sources_used: number
}

export interface Conversation {
  id: string
  title: string
  created_at: string
  updated_at: string
  message_count: number
}

export interface ConversationStats {
  total_conversations: number
  total_messages: number
  avg_confidence: number
  avg_response_time_ms: number
}

class ChatService {
  async sendMessage(query: string, sessionId?: string): Promise<ChatQueryResponse> {
    const response = await apiClient.post<ChatQueryResponse>('/chat/query', {
      query,
      session_id: sessionId,
      max_sources: 5,
    })
    return response.data
  }

  async getConversations(): Promise<Conversation[]> {
    const response = await apiClient.get<{ conversations: Conversation[] }>('/chat/conversations')
    return response.data.conversations || []
  }

  async getConversationMessages(conversationId: string): Promise<ChatMessage[]> {
    const response = await apiClient.get<{ messages: ChatMessage[] }>(
      `/chat/conversations/${conversationId}/messages`
    )
    return response.data.messages || []
  }

  async deleteConversation(conversationId: string): Promise<void> {
    await apiClient.delete(`/chat/conversations/${conversationId}`)
  }

  async getStats(): Promise<ConversationStats> {
    const response = await apiClient.get<ConversationStats>('/chat/stats')
    return response.data
  }

  async healthCheck(): Promise<{ status: string }> {
    const response = await apiClient.get<{ status: string }>('/chat/health')
    return response.data
  }
}

export const chatService = new ChatService()
