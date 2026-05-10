/**
 * API Client
 * ==========
 * All calls to the FastAPI backend go through here.
 * 
 * Why centralize API calls?
 * - One place to change the base URL
 * - Consistent error handling
 * - Easy to add auth headers later
 */

import axios from 'axios'

// Base URL of the FastAPI backend
const BASE_URL = 'http://localhost:8000/api'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 600000, // 10 minutes (model download ~2GB + first inference on CPU can be slow)
})

// ─── Types ───
export interface Document {
  id: number
  filename: string
  file_type: string
  file_size: number
  upload_date: string
  chunk_count: number
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  context_used?: string[]
  response_time?: number
}

export interface SearchResult {
  chunk_id: number
  document_id: number
  filename: string
  text: string
  similarity_score: number
}

// ─── Document APIs ───
export const uploadDocument = async (file: File): Promise<Document> => {
  const formData = new FormData()
  formData.append('file', file)
  const response = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

export const listDocuments = async (): Promise<Document[]> => {
  const response = await api.get('/documents')
  return response.data
}

export const deleteDocument = async (id: number): Promise<void> => {
  await api.delete(`/documents/${id}`)
}

export const getDocument = async (id: number) => {
  const response = await api.get(`/documents/${id}`)
  return response.data
}

// ─── Chat APIs ───
export const sendMessage = async (
  message: string,
  useRag: boolean = true,
  topK: number = 3
) => {
  const response = await api.post('/chat', { message, use_rag: useRag, top_k: topK })
  return response.data
}

export const getChatHistory = async () => {
  const response = await api.get('/chat/history')
  return response.data
}

// ─── Search APIs ───
export const searchKnowledge = async (
  query: string,
  topK: number = 5
): Promise<{ query: string; results: SearchResult[]; total_results: number }> => {
  const response = await api.get('/search', { params: { query, top_k: topK } })
  return response.data
}

// ─── Debug APIs ───
export const debugContext = async (query: string, topK: number = 3) => {
  const response = await api.get('/debug/context', { params: { query, top_k: topK } })
  return response.data
}

export const debugVectorStore = async () => {
  const response = await api.get('/debug/vector-store')
  return response.data
}

export const healthCheck = async () => {
  const response = await axios.get('http://localhost:8000/health')
  return response.data
}
