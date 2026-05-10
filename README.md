# Local AI Chatbot with RAG

A beginner-friendly local AI assistant built with Python FastAPI + React.
Upload your own documents, search them, and chat with an AI that uses your data.

## Architecture Overview

```
User → React Frontend
         ↓
    FastAPI Backend
         ↓
   ┌─────────────────────────────────┐
   │  Upload → Chunk → Embed → Store │  ← Document Pipeline
   └─────────────────────────────────┘
         ↓
   ┌─────────────────────────────────┐
   │  Query → Embed → Search → RAG  │  ← Chat Pipeline
   └─────────────────────────────────┘
         ↓
    TinyLlama / Phi-2 (local LLM)
```

## How RAG Works (Simple Explanation)

1. You upload a PDF/TXT/CSV
2. Backend splits it into small chunks (e.g. 500 words each)
3. Each chunk is converted to a vector (list of numbers) using an embedding model
4. Vectors are stored in a vector database (FAISS/ChromaDB)
5. When you ask a question:
   - Your question is also converted to a vector
   - Vector DB finds the most similar chunks
   - Those chunks + your question are sent to the LLM
   - LLM generates a response using that context

## Quick Start

```bash
# Backend
cd backend
pip install -r requirements.txt
python app.py

# Frontend
cd frontend
npm install
npm run dev
```

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | /upload | Upload PDF/TXT/CSV |
| POST | /chat | Send message, get AI response |
| GET | /search | Search stored knowledge |
| GET | /documents | List uploaded documents |
| DELETE | /documents/{id} | Remove a document |
| GET | /debug/context | Inspect chunks, prompts, embeddings |
