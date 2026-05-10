# Backend Architecture Explained

## 📁 Folder Structure

```
backend/
├── app.py                    # Main FastAPI application (entry point)
├── config.py                 # Configuration management (loads .env)
├── requirements.txt          # Python dependencies
│
├── database/                 # Database layer
│   ├── models.py            # SQLAlchemy models (tables) + Pydantic schemas (API)
│   └── db.py                # Database connection and session management
│
├── embeddings/              # Text → Vector conversion
│   └── embedder.py          # Sentence-transformers wrapper
│
├── vectorstore/             # Vector storage and search
│   └── faiss_store.py       # FAISS index management
│
├── rag/                     # Document processing
│   └── document_processor.py # Extract text, split into chunks
│
├── models/                  # LLM integration (next phase)
│   └── llm.py               # TinyLlama/Phi-2 wrapper
│
├── routes/                  # API endpoints (next phase)
│   ├── upload.py            # POST /upload
│   ├── chat.py              # POST /chat
│   ├── documents.py         # GET/DELETE /documents
│   ├── search.py            # GET /search
│   └── debug.py             # GET /debug/context
│
├── uploads/                 # Uploaded files stored here
└── data/                    # Database and vector store
    ├── chatbot.db           # SQLite database
    └── vector_store/        # FAISS index files
```

## 🔄 Data Flow

### Upload Pipeline
```
1. User uploads PDF
   ↓
2. FastAPI receives file → saves to uploads/
   ↓
3. DocumentProcessor extracts text
   ↓
4. TextChunker splits into 500-char chunks
   ↓
5. EmbeddingModel converts chunks → vectors
   ↓
6. FAISSVectorStore stores vectors
   ↓
7. Database stores metadata (filename, chunk count, etc.)
```

### Chat Pipeline (RAG)
```
1. User sends question: "What is RAG?"
   ↓
2. EmbeddingModel converts question → query vector
   ↓
3. FAISSVectorStore searches for similar chunk vectors
   ↓
4. Top 3 most similar chunks retrieved
   ↓
5. Chunks + question → formatted prompt
   ↓
6. LLM generates response using context
   ↓
7. Response sent back to user
   ↓
8. ChatHistory saved to database
```

## 🧩 Component Responsibilities

### 1. **config.py**
- Loads environment variables from `.env`
- Provides type-safe settings to the entire app
- Creates necessary directories on startup

### 2. **database/models.py**
- **SQLAlchemy models**: Define database tables (Document, Chunk, ChatHistory)
- **Pydantic schemas**: Validate API request/response data
- Keeps data structure consistent across the app

### 3. **database/db.py**
- Creates async database engine (aiosqlite)
- Provides `get_db()` dependency for route handlers
- Initializes tables on startup

### 4. **embeddings/embedder.py**
- Loads `sentence-transformers/all-MiniLM-L6-v2`
- Converts text → 384-dimensional vectors
- Lazy loading (only loads model when first needed)
- Batch processing for efficiency

### 5. **vectorstore/faiss_store.py**
- Stores vectors in FAISS index (fast similarity search)
- Maps FAISS positions → chunk metadata
- Persists to disk (survives server restarts)
- Search returns top-k most similar chunks

### 6. **rag/document_processor.py**
- **DocumentProcessor**: Extracts text from PDF/TXT/CSV
- **TextChunker**: Splits text into overlapping chunks
- Handles different file formats with appropriate parsers

### 7. **app.py**
- Creates FastAPI application
- Registers routes (API endpoints)
- Configures CORS (allows frontend to call backend)
- Runs uvicorn server

## 🔑 Key Concepts

### What is RAG?
**Retrieval Augmented Generation** = Give the LLM relevant context before asking it to answer.

Without RAG:
```
User: "What is our company's vacation policy?"
LLM: "I don't have information about your company."
```

With RAG:
```
1. Search vector DB for "vacation policy"
2. Find relevant chunks from uploaded HR handbook
3. Send to LLM: "Based on this context: [chunks], answer: What is the vacation policy?"
4. LLM: "According to the handbook, employees get 15 days..."
```

### What are Embeddings?
Embeddings convert text into numbers that capture meaning.

```python
"cat"      → [0.2, 0.8, -0.1, ...]  (384 numbers)
"kitten"   → [0.3, 0.7, -0.2, ...]  (very similar!)
"airplane" → [-0.5, 0.1, 0.9, ...]  (very different)
```

The vector database uses these numbers to find similar text.

### Why Chunks?
LLMs have token limits (e.g., 2048 tokens = ~1500 words).

If you upload a 100-page PDF:
- Can't send entire PDF to LLM (too long)
- Solution: Split into 200 chunks of 500 chars each
- Only send the 3 most relevant chunks to the LLM

### Why FAISS?
FAISS is optimized for finding similar vectors quickly.

Naive approach: Compare query vector to every chunk (slow for 10,000 chunks)
FAISS approach: Uses clever indexing to search millions of vectors in milliseconds

## 🚀 Next Steps

**Phase 2: Complete the API routes**
- Create `routes/upload.py` - handle file uploads
- Create `routes/chat.py` - RAG chat endpoint
- Create `routes/documents.py` - list/delete documents
- Create `routes/search.py` - manual vector search
- Create `routes/debug.py` - inspect internal state

**Phase 3: Add LLM integration**
- Create `models/llm.py` - load TinyLlama/Phi-2
- Implement prompt formatting
- Add streaming responses

**Phase 4: Build frontend**
- React + TailwindCSS
- Chat interface
- Document upload UI
- Search interface

## 🐛 Common Issues & Solutions

### Issue: "Model not found"
**Cause**: First run downloads models from HuggingFace
**Solution**: Wait for download to complete (~80MB for embeddings, ~2GB for LLM)

### Issue: "Vector dimension mismatch"
**Cause**: Embedding model changed but FAISS index still has old dimension
**Solution**: Delete `data/vector_store/` and re-upload documents

### Issue: "Database locked"
**Cause**: Multiple processes accessing SQLite simultaneously
**Solution**: Use `check_same_thread=False` in engine config (already done)

### Issue: "Empty search results"
**Cause**: No documents uploaded yet
**Solution**: Upload documents first via `/upload` endpoint

## 📚 Learning Resources

- **FastAPI**: https://fastapi.tiangolo.com/
- **Sentence Transformers**: https://www.sbert.net/
- **FAISS**: https://github.com/facebookresearch/faiss
- **SQLAlchemy**: https://docs.sqlalchemy.org/
- **RAG Explained**: https://www.pinecone.io/learn/retrieval-augmented-generation/
