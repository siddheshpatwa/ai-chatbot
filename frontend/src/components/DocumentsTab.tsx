/**
 * Documents Tab
 * =============
 * Upload and manage documents.
 * Shows file list with chunk counts.
 */

import { useState, useEffect, useRef } from 'react'
import { listDocuments, uploadDocument, deleteDocument, Document } from '../api'
import { Upload, Trash2, FileText, Loader2, RefreshCw } from 'lucide-react'

export default function DocumentsTab() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const fileInputRef = useRef<HTMLInputElement>(null)

  const fetchDocuments = async () => {
    setLoading(true)
    try {
      const docs = await listDocuments()
      setDocuments(docs)
    } catch (err: any) {
      setError('Failed to load documents: ' + (err.response?.data?.detail || err.message))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDocuments()
  }, [])

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    setUploading(true)
    setError('')
    setSuccess('')

    try {
      const doc = await uploadDocument(file)
      setSuccess(`✅ "${doc.filename}" uploaded successfully! Created ${doc.chunk_count} chunks.`)
      await fetchDocuments()
    } catch (err: any) {
      setError('Upload failed: ' + (err.response?.data?.detail || err.message))
    } finally {
      setUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const handleDelete = async (doc: Document) => {
    if (!confirm(`Delete "${doc.filename}"? This will remove all its vectors too.`)) return

    try {
      await deleteDocument(doc.id)
      setSuccess(`Deleted "${doc.filename}"`)
      await fetchDocuments()
    } catch (err: any) {
      setError('Delete failed: ' + (err.response?.data?.detail || err.message))
    }
  }

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  }

  const fileTypeColor: Record<string, string> = {
    pdf: 'text-red-400',
    txt: 'text-green-400',
    csv: 'text-yellow-400',
    md: 'text-blue-400',
  }

  return (
    <div className="max-w-4xl">
      {/* Upload area */}
      <div
        className="border-2 border-dashed border-gray-600 hover:border-blue-500 rounded-xl p-8 text-center cursor-pointer transition-colors mb-6"
        onClick={() => fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.txt,.csv,.md"
          onChange={handleUpload}
          className="hidden"
        />
        {uploading ? (
          <div className="flex flex-col items-center space-y-3">
            <Loader2 size={40} className="animate-spin text-blue-400" />
            <p className="text-gray-300">Processing document...</p>
            <p className="text-xs text-gray-500">Extracting text, creating chunks, generating embeddings</p>
          </div>
        ) : (
          <div className="flex flex-col items-center space-y-3">
            <Upload size={40} className="text-gray-400" />
            <p className="text-gray-300 font-medium">Click to upload a document</p>
            <p className="text-sm text-gray-500">Supports PDF, TXT, CSV, Markdown</p>
          </div>
        )}
      </div>

      {/* Status messages */}
      {error && (
        <div className="mb-4 p-3 bg-red-900/50 border border-red-700 rounded-lg text-red-200 text-sm">
          {error}
        </div>
      )}
      {success && (
        <div className="mb-4 p-3 bg-green-900/50 border border-green-700 rounded-lg text-green-200 text-sm">
          {success}
        </div>
      )}

      {/* Document list */}
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-lg font-semibold text-gray-200">
          Uploaded Documents ({documents.length})
        </h2>
        <button
          onClick={fetchDocuments}
          className="flex items-center space-x-1 text-sm text-gray-400 hover:text-gray-200"
        >
          <RefreshCw size={14} />
          <span>Refresh</span>
        </button>
      </div>

      {loading ? (
        <div className="flex justify-center py-8">
          <Loader2 size={24} className="animate-spin text-gray-400" />
        </div>
      ) : documents.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <FileText size={48} className="mx-auto mb-3 opacity-30" />
          <p>No documents uploaded yet</p>
          <p className="text-sm mt-1">Upload a PDF, TXT, or CSV to get started</p>
        </div>
      ) : (
        <div className="space-y-3">
          {documents.map(doc => (
            <div
              key={doc.id}
              className="flex items-center justify-between p-4 bg-gray-800/50 border border-gray-700 rounded-xl hover:border-gray-600 transition-colors"
            >
              <div className="flex items-center space-x-3">
                <FileText size={20} className={fileTypeColor[doc.file_type] || 'text-gray-400'} />
                <div>
                  <p className="font-medium text-gray-200">{doc.filename}</p>
                  <p className="text-xs text-gray-500">
                    {formatSize(doc.file_size)} · {doc.chunk_count} chunks ·{' '}
                    {new Date(doc.upload_date).toLocaleDateString()}
                  </p>
                </div>
              </div>
              <button
                onClick={() => handleDelete(doc)}
                className="p-2 text-gray-500 hover:text-red-400 transition-colors"
                title="Delete document"
              >
                <Trash2 size={16} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
