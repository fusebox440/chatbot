/**
 * Chat Window Component - Message Display
 */

import { useEffect, useRef } from 'react'
import { ChatMessage } from '@/types/index'
import MessageBubble from './MessageBubble'
import { Loader2 } from 'lucide-react'

interface ChatWindowProps {
  messages: ChatMessage[]
  isLoading: boolean
}

export default function ChatWindow({ messages, isLoading }: ChatWindowProps) {
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className="flex-1 overflow-y-auto bg-gray-900 p-4">
      <div className="max-w-4xl mx-auto">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center py-12">
            <div className="w-16 h-16 bg-blue-600 rounded-full flex items-center justify-center mb-4">
              <svg
                className="w-8 h-8 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
                />
              </svg>
            </div>
            <h2 className="text-2xl font-bold text-white mb-2">
              Welcome to Medical RAG Assistant
            </h2>
            <p className="text-gray-400 max-w-md">
              Ask me any medical questions and I'll provide evidence-based answers with citations from trusted sources.
            </p>
            <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-4 w-full max-w-2xl">
              <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
                <h3 className="font-semibold text-white mb-2">📚 Evidence-Based</h3>
                <p className="text-sm text-gray-400">
                  Answers backed by medical literature with source citations
                </p>
              </div>
              <div className="p-4 bg-gray-800 rounded-lg border border-gray-700">
                <h3 className="font-semibold text-white mb-2">🔒 HIPAA Compliant</h3>
                <p className="text-sm text-gray-400">
                  Your conversations are secure and private
                </p>
              </div>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
            
            {isLoading && (
              <div className="flex items-center gap-2 text-gray-400">
                <Loader2 className="w-5 h-5 animate-spin" />
                <span>Thinking...</span>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>
    </div>
  )
}
