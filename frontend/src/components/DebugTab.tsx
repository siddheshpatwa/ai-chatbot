/**
 * Debug Tab
 * =========
 * Inspect the full RAG pipeline for any query.
 * Shows embeddings, retrieved chunks, and the exact prompt.
 */

import { useState } from 'react'
import { debugContext, debugVectorStore } from '../api'
import { Bug, Loader2, ChevronDown, ChevronUp } from 'lucide-react'

export default function DebugTab() {
  const [query, setQuery] = useState('')
  const [debugData, setDebugData] = useState<any>(null)
  const [vectorStats, setVectorStats] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [expandedStep, setExpandedStep] = useState<number | null>(null)

  const handleDebug = async () => {
    if (!query.trim()) return
    setLoading(true)
    try {
      const data = await debugContext(query)
      setDebugData(data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleVectorStats = async () => {
    try {
      const stats = await debugVectorStore()
      setVectorStats(stats)
    } catch (err) {
      console.error(err)
    }
  }

  return (
    <div className="max-w-4xl">
      <div className="mb-6">
        <h2 className="text-xl font-semibold mb-2">🔍 Debug Inspector</h2>
        <p className="text-sm text-gray-400">
          See exactly what happens inside the RAG pipeline for any query.
          Inspect embeddings, retrieved chunks, and the full prompt.
        </p>
      </div>

      {/* Query input */}
      <div className="flex space-x-3 mb-6">
        <input
          type="text"
          value={query}
          onChange={e => setQuery(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleDebug()}
          placeholder="Enter a query to inspect..."
          className="flex-1 bg-gray-700 border border-gray-600 rounded-xl px-4 py-3 text-white placeholder-gray-400 focus:outline-none focus:border-blue-500"
        />
        <button
          onClick={handleDebug}
          disabled={loading || !query.trim()}
          className="bg-purple-600 hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-xl px-6 py-3 transition-colors flex items-center space-x-2"
        >
          {loading ? <Loader2 size={20} className="animate-spin" /> : <Bug size={20} />}
          <span>Inspect</span>
        </button>
        <button
          onClick={handleVectorStats}
          className="bg-gray-700 hover:bg-gray-600 rounded-xl px-4 py-3 transition-colors text-sm"
        >
          Vector Stats
        </button>
      </div>

      {/* Vector store stats */}
      {vectorStats && (
        <div className="mb-6 p-4 bg-gray-800/50 border border-gray-700 rounded-xl">
          <h3 className="font-semibold text-gray-200 mb-3">📊 Vector Store Statistics</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {Object.entries(vectorStats.stats).map(([key, val]) => (
              <div key={key} className="bg-gray-700/50 rounded-lg p-3">
                <div className="text-xs text-gray-400">{key.replace(/_/g, ' ')}</div>
                <div className="text-lg font-semibold text-blue-400">{String(val)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Pipeline steps */}
      {debugData && (
        <div className="space-y-4">
          <div className="text-sm text-gray-400 mb-2">
            Query: <span className="text-white font-medium">"{debugData.query}"</span>
          </div>

          {debugData.pipeline_steps?.map((step: any) => (
            <div key={step.step} className="border border-gray-700 rounded-xl overflow-hidden">
              <button
                onClick={() => setExpandedStep(expandedStep === step.step ? null : step.step)}
                className="w-full flex items-center justify-between p-4 bg-gray-800/50 hover:bg-gray-700/50 transition-colors"
              >
                <div className="flex items-center space-x-3">
                  <span className="w-7 h-7 rounded-full bg-blue-600 flex items-center justify-center text-sm font-bold">
                    {step.step}
                  </span>
                  <div className="text-left">
                    <div className="font-medium text-gray-200">{step.name}</div>
                    <div className="text-xs text-gray-400">{step.description}</div>
                  </div>
                </div>
                {expandedStep === step.step ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
              </button>

              {expandedStep === step.step && (
                <div className="p-4 bg-gray-900/50 border-t border-gray-700">
                  <pre className="text-xs text-gray-300 overflow-x-auto whitespace-pre-wrap font-mono">
                    {JSON.stringify(step.data, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          ))}

          {/* System stats */}
          {debugData.system_stats && (
            <div className="p-4 bg-gray-800/50 border border-gray-700 rounded-xl">
              <h3 className="font-semibold text-gray-200 mb-3">⚙️ System Configuration</h3>
              <div className="grid grid-cols-2 gap-2">
                {Object.entries(debugData.system_stats).map(([key, val]) => (
                  <div key={key} className="flex justify-between text-sm">
                    <span className="text-gray-400">{key.replace(/_/g, ' ')}</span>
                    <span className="text-gray-200 font-mono text-xs">{String(val)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
