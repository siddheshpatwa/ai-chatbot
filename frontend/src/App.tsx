/**
 * Main App Component
 * ==================
 * Simple tabbed interface:
 * - Chat: Talk with AI
 * - Documents: Upload and manage files
 * - Search: Manual vector search
 * - Debug: Inspect internals
 */

import { useState } from 'react'
import ChatTab from './components/ChatTab'
import DocumentsTab from './components/DocumentsTab'
import SearchTab from './components/SearchTab'
import DebugTab from './components/DebugTab'
import { MessageSquare, FileText, Search, Bug } from 'lucide-react'

type Tab = 'chat' | 'documents' | 'search' | 'debug'

function App() {
  const [activeTab, setActiveTab] = useState<Tab>('chat')

  const tabs = [
    { id: 'chat' as Tab, label: 'Chat', icon: MessageSquare },
    { id: 'documents' as Tab, label: 'Documents', icon: FileText },
    { id: 'search' as Tab, label: 'Search', icon: Search },
    { id: 'debug' as Tab, label: 'Debug', icon: Bug },
  ]

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-white">
      {/* Header */}
      <header className="bg-gray-800/50 backdrop-blur-sm border-b border-gray-700">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <h1 className="text-2xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
            🤖 Local AI Chatbot
          </h1>
          <p className="text-sm text-gray-400 mt-1">
            RAG-powered assistant running entirely on your machine
          </p>
        </div>
      </header>

      {/* Tabs */}
      <div className="max-w-7xl mx-auto px-4 mt-6">
        <div className="flex space-x-2 border-b border-gray-700">
          {tabs.map((tab) => {
            const Icon = tab.icon
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`
                  flex items-center space-x-2 px-4 py-3 font-medium transition-colors
                  ${
                    activeTab === tab.id
                      ? 'text-blue-400 border-b-2 border-blue-400'
                      : 'text-gray-400 hover:text-gray-200'
                  }
                `}
              >
                <Icon size={18} />
                <span>{tab.label}</span>
              </button>
            )
          })}
        </div>

        {/* Tab Content */}
        <div className="mt-6 pb-8">
          {activeTab === 'chat' && <ChatTab />}
          {activeTab === 'documents' && <DocumentsTab />}
          {activeTab === 'search' && <SearchTab />}
          {activeTab === 'debug' && <DebugTab />}
        </div>
      </div>
    </div>
  )
}

export default App
