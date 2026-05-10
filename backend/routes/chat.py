"""
Chat Route
==========
POST /api/chat

The main RAG pipeline endpoint.

Full flow:
1. Receive user message
2. Embed the message
3. Search vector database for relevant chunks
4. Build prompt with context
5. Generate response with LLM
6. Save to chat history
7. Return response with metadata
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor

from database.db import get_db
from database.models import ChatHistory, ChatRequest, ChatResponse
from embeddings.embedder import embedder
from vectorstore.faiss_store import vector_store
from models.llm import llm
from config import settings

router = APIRouter()

# Thread pool for running blocking model operations
# (model loading and inference block the CPU - must run off the async event loop)
_executor = ThreadPoolExecutor(max_workers=1)


async def load_llm_async():
    """
    Load the LLM in a background thread so it doesn't block FastAPI.
    
    Why this matters:
    - FastAPI runs on an async event loop
    - llm.load() is a blocking operation (downloads + loads 2GB model)
    - If you call blocking code directly in an async function, it freezes
      the entire server and all requests time out
    - run_in_executor() moves the blocking call to a separate thread
    """
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(_executor, llm.load)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message and get an AI response.
    
    With RAG (use_rag=True, default):
    - Searches uploaded documents for relevant context
    - Sends context + question to LLM
    - AI answers based on your documents
    
    Without RAG (use_rag=False):
    - Sends question directly to LLM
    - AI answers from its training data only
    """
    start_time = time.time()
    
    # ─── Ensure LLM is loaded ───
    if not llm.is_loaded:
        logger.info("LLM not loaded yet, loading now (this may take several minutes on first run)...")
        try:
            await load_llm_async()  # Non-blocking - runs in thread pool
        except Exception as e:
            logger.error(f"LLM load failed: {e}")
            raise HTTPException(
                status_code=503,
                detail=f"Failed to load language model: {str(e)}"
            )
    
    context_chunks = []
    context_text = ""
    
    # ─── RAG: Retrieve relevant context ───
    if request.use_rag and vector_store._index.ntotal > 0:
        logger.info(f"RAG search for: '{request.message[:50]}...'")
        
        # Embed the user's question
        query_vector = embedder.embed_text(request.message)
        
        # Find similar chunks
        top_k = request.top_k or settings.TOP_K
        results = vector_store.search(query_vector, top_k=top_k)
        
        if results:
            context_chunks = [r["text"] for r in results]
            context_text = "\n\n".join([
                f"[Source {i+1}]:\n{chunk}"
                for i, chunk in enumerate(context_chunks)
            ])
            logger.info(f"Retrieved {len(context_chunks)} context chunks")
        else:
            logger.info("No relevant chunks found, answering without context")
    
    # ─── Build prompt ───
    prompt = llm.format_chat_prompt(
        question=request.message,
        context=context_text,
    )
    
    # ─── Generate response ───
    # Also run in thread pool - inference is blocking (can take 10-60s on CPU)
    try:
        loop = asyncio.get_event_loop()
        response_text = await loop.run_in_executor(_executor, llm.generate, prompt)
    except Exception as e:
        logger.error(f"LLM generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")
    
    elapsed = time.time() - start_time
    
    # ─── Save to chat history ───
    import json
    history = ChatHistory(
        user_message=request.message,
        ai_response=response_text,
        context_used=json.dumps(context_chunks) if context_chunks else None,
        response_time=elapsed,
    )
    db.add(history)
    await db.commit()
    
    logger.info(f"Chat response generated in {elapsed:.2f}s")
    
    return ChatResponse(
        response=response_text,
        context_used=context_chunks if context_chunks else None,
        response_time=round(elapsed, 2),
        model_used=settings.LLM_MODEL,
    )


@router.get("/chat/history")
async def get_chat_history(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """Get recent chat history"""
    from sqlalchemy import select
    
    result = await db.execute(
        select(ChatHistory)
        .order_by(ChatHistory.timestamp.desc())
        .limit(limit)
    )
    history = result.scalars().all()
    
    return {
        "messages": [
            {
                "id": h.id,
                "user_message": h.user_message,
                "ai_response": h.ai_response,
                "timestamp": h.timestamp,
                "response_time": h.response_time,
            }
            for h in reversed(history)  # Chronological order
        ],
        "total": len(history),
    }
