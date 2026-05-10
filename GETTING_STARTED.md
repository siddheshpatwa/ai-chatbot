# Getting Started Guide

Welcome! This guide will walk you through setting up and running your local AI chatbot.

## 📋 Prerequisites

Before starting, make sure you have:

- **Python 3.10+** installed
- **Node.js 18+** and npm installed
- **At least 8GB RAM** (4GB for embeddings + 2-4GB for LLM)
- **~5GB free disk space** (for models)

## 🚀 Quick Start

### Step 1: Set Up Backend

```bash
cd ai-chatbot/backend

# Create a virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies (this may take a few minutes)
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Start the server
python app.py
```

**First run will download models:**
- Embedding model (~80MB) - downloads automatically on first use
- LLM model (~2GB for TinyLlama) - downloads on first chat message

The server will start at `http://localhost:8000`

Visit `http://localhost:8000/docs` to see the interactive API documentation.

### Step 2: Set Up Frontend

Open a **new terminal** (keep the backend running):

```bash
cd ai-chatbot/frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The frontend will start at `http://localhost:5173`

## 🎯 First Steps

### 1. Upload a Document

1. Open `http://localhost:5173` in your browser
2. Go to the **Documents** tab
3. Click to upload a PDF, TXT, or CSV file
4. Wait for processing (you'll see chunk count when done)

**What happens during upload:**
- Text is extracted from the file
- Text is split into ~500 character chunks
- Each chunk is converted to a 384-dimensional vector
- Vectors are stored in FAISS index
- Metadata is saved to SQLite database

### 2. Chat with Your Documents

1. Go to the **Chat** tab
2. Make sure "Use RAG" is checked
3. Ask a question about your uploaded document
4. The AI will search your documents and answer based on them

**Example questions:**
- "What is this document about?"
- "Summarize the main points"
- "What does it say about [specific topic]?"

### 3. Inspect the Pipeline

1. Go to the **Debug** tab
2. Enter a query and click "Inspect"
3. See the full RAG pipeline:
   - Your query converted to a vector
   - Which chunks were retrieved
   - The exact prompt sent to the LLM
   - System statistics

This is the most educational part - you can see exactly how RAG works!

## 📚 Understanding the System

### What is RAG?

**RAG = Retrieval Augmented Generation**

Without RAG:
```
You: "What is our vacation policy?"
AI: "I don't have information about your company."
```

With RAG:
```
1. Your question → converted to vector
2. Vector DB finds similar chunks from uploaded HR handbook
3. AI receives: "Based on this context: [chunks], answer the question"
4. AI: "According to the handbook, employees get 15 days..."
```

### How Embeddings Work

Embeddings convert text into numbers that capture meaning:

```python
"cat"      → [0.2, 0.8, -0.1, ...]  (384 numbers)
"kitten"   → [0.3, 0.7, -0.2, ...]  (very similar!)
"airplane" → [-0.5, 0.1, 0.9, ...]  (very different)
```

Similar texts have similar vectors. The vector database uses this to find relevant chunks.

### Why Chunks?

LLMs have token limits (e.g., 2048 tokens ≈ 1500 words).

If you upload a 100-page PDF:
- Can't send entire PDF to LLM (too long)
- Solution: Split into 200 chunks of 500 chars each
- Only send the 3 most relevant chunks to the LLM

## ⚙️ Configuration

Edit `backend/.env` to customize:

```bash
# Use a different model
LLM_MODEL=microsoft/phi-2  # More capable but slower

# Adjust chunk size
CHUNK_SIZE=1000  # Larger chunks = more context per chunk
CHUNK_OVERLAP=100  # More overlap = better continuity

# Retrieve more context
TOP_K=5  # Retrieve 5 chunks instead of 3

# Adjust creativity
TEMPERATURE=0.3  # Lower = more deterministic
TEMPERATURE=1.0  # Higher = more creative
```

## 🐛 Troubleshooting

### "Model not found" error
**Cause:** First run downloads models from HuggingFace  
**Solution:** Wait for download to complete (~2GB for TinyLlama)

### "Vector dimension mismatch"
**Cause:** Changed embedding model but FAISS index has old dimension  
**Solution:** Delete `backend/data/vector_store/` and re-upload documents

### "Database locked"
**Cause:** Multiple processes accessing SQLite  
**Solution:** Already handled in code with `check_same_thread=False`

### Slow responses (30+ seconds)
**Cause:** Running LLM on CPU  
**Solution:** This is normal for CPU inference. For faster responses:
- Use a smaller model (TinyLlama is already small)
- Reduce `MAX_TOKENS` in .env
- Consider using a GPU if available

### "No results found" when searching
**Cause:** No documents uploaded yet  
**Solution:** Upload documents in the Documents tab first

### Frontend can't connect to backend
**Cause:** Backend not running or wrong port  
**Solution:** Make sure backend is running on port 8000

## 📖 API Endpoints

The backend exposes these REST APIs:

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/upload` | Upload a document |
| POST | `/api/chat` | Send a message, get AI response |
| GET | `/api/documents` | List all documents |
| DELETE | `/api/documents/{id}` | Delete a document |
| GET | `/api/search` | Search vector database |
| GET | `/api/debug/context` | Inspect RAG pipeline |
| GET | `/api/debug/vector-store` | Vector store statistics |

Visit `http://localhost:8000/docs` for interactive API documentation.

## 🎓 Learning Path

1. **Start simple:** Upload a small text file, ask basic questions
2. **Inspect the debug tab:** See how embeddings and retrieval work
3. **Try different documents:** PDFs, CSVs, see how they're processed
4. **Experiment with settings:** Change chunk size, top_k, temperature
5. **Compare RAG vs no-RAG:** Toggle "Use RAG" in chat to see the difference
6. **Read the code:** Every file has detailed comments explaining how it works

## 🚀 Next Steps

Once you're comfortable with the basics:

1. **Add more document types:** Extend `document_processor.py` to support DOCX, HTML
2. **Implement streaming:** Make responses appear word-by-word
3. **Add chat memory:** Let the AI remember previous messages
4. **Try fine-tuning:** Train the model on your specific domain
5. **Add authentication:** Protect your API with user accounts
6. **Deploy it:** Run on a server so others can use it

## 💡 Tips

- **Start with small files** (< 1MB) to test quickly
- **Use the debug tab** to understand what's happening
- **Check the logs** in the terminal for detailed information
- **Read the comments** in the code - they explain everything
- **Experiment!** Change settings and see what happens

## 🆘 Getting Help

If you're stuck:

1. Check the terminal logs (both backend and frontend)
2. Visit `http://localhost:8000/docs` to test API directly
3. Use the Debug tab to inspect what's happening
4. Read `backend/ARCHITECTURE.md` for system overview
5. Check the comments in the code files

## 🎉 You're Ready!

You now have a fully functional local AI chatbot with RAG. Upload some documents and start chatting!

Remember: This is a learning project. The goal is to understand how modern AI systems work, not just to use them. Take your time exploring each component.
