/**
 * Chat Tab
 * ========
 * Main chat interface for talking with the AI.
 * Shows messages, context used, and response time.
 */

import { useState, useRef, useEffect } from 'react'
import { sendMessage } from '../api'
import { Send, Loader2, ChevronDown, ChevronUp, Bot, User } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

interface Message {
  role: 'user' | 'assistant'
  content: string
  context_used?: string[]
  response_time?: number
  error?: boolean
}

export default function ChatTab() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: 'Hello! I\'m your local AI assistant. Upload some documents in the **Documents** tab, then ask me questions about them. I\'ll use RAG to find relevant information from your files.',
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [useRag, setUseRag] = useState(true)
  const [expandedContext, setExpandedContext] = useState<number | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || loading) return

    const userMessage = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: userMessage }])
    setLoading(true)

    try {
      const data = await sendMessage(userMessage, useRag)
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: data.response,
          context_used: data.context_used,
          response_time: data.response_time,
        }
      ])
    } catch (err: any) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: `Error: ${err.response?.data?.detail || err.message}`,
          error: true,
        }
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-220px)]">
      {/* Settings bar */}
      <div className="flex items-center space-x-4 mb-4 p-3 bg-gray-800/50 rounded-lg border border-gray-700">
        <label className="flex items-center space-x-2 cursor-pointer">
          <input
            type="checkbox"
            checked={useRag}
            onChange={e => setUseRag(e.target.checked)}
            className="w-4 h-4 accent-blue-500"
          />
          <span className="text-sm text-gray-300">Use RAG (search documents)</span>
        </label>
        <span className="text-xs text-gray-500">
          {useRag ? '✅ AI will search your uploaded documents' : '⚠️ AI uses only its training data'}
        </span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto chat-scroll space-y-4 pr-2">
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[80%] ${msg.role === 'user' ? 'order-2' : 'order-1'}`}>
              {/* Avatar */}
              <div className={`flex items-start space-x-2 ${msg.role === 'user' ? 'flex-row-reverse space-x-reverse' : ''}`}>
                <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                  msg.role === 'user' ? 'bg-blue-600' : 'bg-purple-600'
                }`}>
                  {msg.role === 'user' ? <User size={16} /> : <Bot size={16} />}
                </div>

                <div className={`rounded-2xl px-4 py-3 ${
                  msg.role === 'user'
                    ? 'bg-blue-600 text-white'
                    : msg.error
                    ? 'bg-red-900/50 border border-red-700 text-red-200'
                    : 'bg-gray-700/80 text-gray-100'
                }`}>
                  <div className="prose prose-invert prose-sm max-w-none">
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  </div>

                  {/* Response metadata */}
                  {msg.response_time && (
                    <div className="mt-2 text-xs text-gray-400">
                      ⏱ {msg.response_time}s
                    </div>
                  )}
                </div>
              </div>

              {/* Context used (collapsible) */}
              {msg.context_used && msg.context_used.length > 0 && (
                <div className="mt-2 ml-10">
                  <button
                    onClick={() => setExpandedContext(expandedContext === idx ? null : idx)}
                    className="flex items-center space-x-1 text-xs text-blue-400 hover:text-blue-300"
                  >
                    {expandedContext === idx ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    <span>📚 {msg.context_used.length} source chunk{msg.context_used.length > 1 ? 's' : ''} used</span>
                  </button>

                  {expandedContext === idx && (
                    <div className="mt-2 space-y-2">
                      {msg.context_used.map((chunk, i) => (
                        <div key={i} className="bg-gray-800 border border-gray-600 rounded-lg p-3 text-xs text-gray-300">
                          <div className="text-blue-400 font-medium mb-1">Source {i + 1}</div>
                          <div className="line-clamp-4">{chunk}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}

        {/* Loading indicator */}
        {loading && (
          <div className="flex justify-start">
            <div className="flex items-center space-x-2 bg-gray-700/80 rounded-2xl px-4 py-3">
              <Loader2 size={16} className="animate-spin text-purple-400" />
              <span className="text-sm text-gray-300">Thinking...</span>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="mt-4 flex space-x-3">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && !e.shiftKey && handleSend()}
          placeholder="Ask a question about your documents..."
          disabled={loading}
          className="flex-1 bg-gray-700 border border-gray-600 rounded-xl px-4 py-3 text-white placeholder-gray-400 focus:outline-none focus:border-blue-500 disabled:opacity-50"
        />
        <button
          onClick={handleSend}
          disabled={loading || !input.trim()}
          className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-xl px-4 py-3 transition-colors"
        >
          {loading ? <Loader2 size={20} className="animate-spin" /> : <Send size={20} />}
        </button>
      </div>
    </div>
  )
}
