/**
 * Search Tab
 * ==========
 * Manual vector search interface.
 * See what chunks match your query.
 */

import { useState } from 'react'
import { searchKnowledge, SearchResult } from '../api'
import { Search, Loader2 } from 'lucide-react'

export default function SearchTab() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchResult[]>([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)

  const handleSearch = async () => {
    if (!query.trim()) return

    setLoading(true)
    setSearched(true)
    try {
      const data = await searchKnowledge(query, 5)
      setResults(data.results)
    } catch (err) {
      console.error(err)
      setResults([])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl">
      <div className="mb-6">
        <h2 className="text-xl font-semibold mb-2">Vector Search</h2>
        <p className="text-sm text-gray-400">
          Search your uploaded documents using semantic similarity. This is the same search used during chat.
        </p>
      </div>

      {/* Search input */}
      <div className="flex space-x-3 mb-6">
        <input
          type="text"
          value={query}
          onChange={e => setQuery(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSearch()}
          placeholder="Search for anything..."
          className="flex-1 bg-gray-700 border border-gray-600 rounded-xl px-4 py-3 text-white placeholder-gray-400 focus:outline-none focus:border-blue-500"
        />
        <button
          onClick={handleSearch}
          disabled={loading || !query.trim()}
          className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-xl px-6 py-3 transition-colors flex items-center space-x-2"
        >
          {loading ? <Loader2 size={20} className="animate-spin" /> : <Search size={20} />}
          <span>Search</span>
        </button>
      </div>

      {/* Results */}
      {loading ? (
        <div className="flex justify-center py-12">
          <Loader2 size={32} className="animate-spin text-gray-400" />
        </div>
      ) : searched && results.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <p>No results found</p>
          <p className="text-sm mt-1">Try a different query or upload more documents</p>
        </div>
      ) : (
        <div className="space-y-4">
          {results.map((result, idx) => (
            <div
              key={idx}
              className="p-4 bg-gray-800/50 border border-gray-700 rounded-xl hover:border-gray-600 transition-colors"
            >
              <div className="flex items-start justify-between mb-2">
                <div className="flex items-center space-x-2">
                  <span className="text-xs font-mono bg-blue-900/50 text-blue-300 px-2 py-1 rounded">
                    #{result.chunk_id}
                  </span>
                  <span className="text-sm text-gray-400">{result.filename}</span>
                </div>
                <div className="flex items-center space-x-1">
                  <div className="text-xs text-gray-500">Similarity:</div>
                  <div className="text-sm font-semibold text-green-400">
                    {(result.similarity_score * 100).toFixed(1)}%
                  </div>
                </div>
              </div>
              <p className="text-gray-300 text-sm leading-relaxed">{result.text}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
