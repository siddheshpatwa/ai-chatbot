"""
Debug Route
===========
GET /api/debug/context?query=...

The most educational endpoint - shows you EVERYTHING that happens internally:
- What chunks were retrieved
- What the full prompt looks like
- What embeddings look like (first 10 dimensions)
- Vector store statistics
- Model information

This is your "X-ray vision" into the AI system.
"""

from fastapi import APIRouter, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from loguru import logger

from database.db import get_db
from database.models import Document, Chunk, ChatHistory
from embeddings.embedder import embedder
from vectorstore.faiss_store import vector_store
from config import settings

router = APIRouter()


@router.get("/debug/context")
async def debug_context(
    query: str = Query(..., description="Question to debug"),
    top_k: int = Query(default=3, ge=1, le=10),
    db: AsyncSession = Depends(get_db),
):
    """
    Full transparency into the RAG pipeline for a given query.
    
    Shows:
    1. Query embedding (first 10 dimensions)
    2. Retrieved chunks with similarity scores
    3. The exact prompt that would be sent to the LLM
    4. Vector store statistics
    
    Use this to understand WHY the AI gives certain answers.
    """
    debug_info = {
        "query": query,
        "pipeline_steps": [],
    }
    
    # ─── Step 1: Embed the query ───
    query_vector = embedder.embed_text(query)
    
    debug_info["pipeline_steps"].append({
        "step": 1,
        "name": "Query Embedding",
        "description": "Your question converted to a vector",
        "data": {
            "embedding_model": settings.EMBEDDING_MODEL,
            "vector_dimension": len(query_vector),
            "first_10_values": [round(float(v), 4) for v in query_vector[:10]],
            "note": "These numbers represent the 'meaning' of your question",
        }
    })
    
    # ─── Step 2: Vector search ───
    raw_results = vector_store.search(query_vector, top_k=top_k)
    
    debug_info["pipeline_steps"].append({
        "step": 2,
        "name": "Vector Search",
        "description": "Finding most similar chunks in the database",
        "data": {
            "total_vectors_in_db": vector_store._index.ntotal,
            "top_k_requested": top_k,
            "results_found": len(raw_results),
            "results": [
                {
                    "rank": i + 1,
                    "chunk_id": r["chunk_id"],
                    "document_id": r["document_id"],
                    "similarity_score": r["similarity_score"],
                    "distance": r["distance"],
                    "text_preview": r["text"][:200] + "..." if len(r["text"]) > 200 else r["text"],
                }
                for i, r in enumerate(raw_results)
            ]
        }
    })
    
    # ─── Step 3: Build the prompt ───
    if raw_results:
        context_text = "\n\n".join([
            f"[Source {i+1}]: {r['text']}"
            for i, r in enumerate(raw_results)
        ])
        
        prompt = f"""You are a helpful AI assistant. Answer the question based on the provided context.
If the context doesn't contain enough information, say so clearly.

Context:
{context_text}

Question: {query}

Answer:"""
    else:
        prompt = f"""You are a helpful AI assistant. Answer the following question:

Question: {query}

Answer:"""
    
    debug_info["pipeline_steps"].append({
        "step": 3,
        "name": "Prompt Construction",
        "description": "The exact text sent to the language model",
        "data": {
            "prompt_length_chars": len(prompt),
            "context_chunks_used": len(raw_results),
            "full_prompt": prompt,
        }
    })
    
    # ─── Step 4: System stats ───
    doc_count = await db.execute(select(func.count(Document.id)))
    chunk_count = await db.execute(select(func.count(Chunk.id)))
    chat_count = await db.execute(select(func.count(ChatHistory.id)))
    
    debug_info["system_stats"] = {
        "documents_in_db": doc_count.scalar(),
        "chunks_in_db": chunk_count.scalar(),
        "chat_messages": chat_count.scalar(),
        "vectors_in_faiss": vector_store._index.ntotal,
        "vector_dimension": settings.VECTOR_DIMENSION,
        "llm_model": settings.LLM_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL,
        "chunk_size": settings.CHUNK_SIZE,
        "chunk_overlap": settings.CHUNK_OVERLAP,
        "top_k": settings.TOP_K,
    }
    
    return debug_info


@router.get("/debug/embeddings/{chunk_id}")
async def debug_chunk_embedding(
    chunk_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Show the embedding vector for a specific chunk.
    
    Educational: See what a real embedding looks like.
    """
    # Get chunk text
    result = await db.execute(select(Chunk).where(Chunk.id == chunk_id))
    chunk = result.scalar_one_or_none()
    
    if not chunk:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Chunk {chunk_id} not found")
    
    # Generate embedding
    vector = embedder.embed_text(chunk.text)
    
    return {
        "chunk_id": chunk_id,
        "document_id": chunk.document_id,
        "text_preview": chunk.text[:200],
        "embedding": {
            "dimension": len(vector),
            "first_20_values": [round(float(v), 6) for v in vector[:20]],
            "min_value": round(float(vector.min()), 6),
            "max_value": round(float(vector.max()), 6),
            "mean_value": round(float(vector.mean()), 6),
            "note": "Full vector has 384 values. Showing first 20 for readability."
        }
    }


@router.get("/debug/vector-store")
async def debug_vector_store():
    """Show vector store statistics"""
    stats = vector_store.get_stats()
    
    # Show sample metadata entries
    sample_metadata = vector_store._metadata[:5] if vector_store._metadata else []
    
    return {
        "stats": stats,
        "sample_entries": [
            {
                "index_position": i,
                "chunk_id": m["chunk_id"],
                "document_id": m["document_id"],
                "text_preview": m["text_preview"],
            }
            for i, m in enumerate(sample_metadata)
        ],
        "note": f"Showing first {len(sample_metadata)} of {stats['total_vectors']} entries"
    }
