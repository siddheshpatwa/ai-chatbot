"""
Search Route
============
GET /api/search?query=...&top_k=5

Allows manual searching of the vector database.
Useful for:
- Testing what chunks are stored
- Debugging retrieval quality
- Understanding what the AI "sees" when answering
"""

from fastapi import APIRouter, Query, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from database.db import get_db
from database.models import Document, Chunk, SearchResponse, SearchResult
from embeddings.embedder import embedder
from vectorstore.faiss_store import vector_store

router = APIRouter()


@router.get("/search", response_model=SearchResponse)
async def search_knowledge(
    query: str = Query(..., min_length=1, max_length=500, description="Search query"),
    top_k: int = Query(default=5, ge=1, le=20, description="Number of results"),
    db: AsyncSession = Depends(get_db),
):
    """
    Search the vector database for relevant chunks.
    
    This is the same search that happens internally during chat.
    Use this to understand what context the AI is using.
    
    Example: GET /api/search?query=what+is+machine+learning&top_k=3
    """
    if vector_store._index.ntotal == 0:
        raise HTTPException(
            status_code=404,
            detail="No documents uploaded yet. Upload documents first."
        )
    
    logger.info(f"Searching for: '{query}' (top_k={top_k})")
    
    # Convert query to vector
    query_vector = embedder.embed_text(query)
    
    # Search vector database
    raw_results = vector_store.search(query_vector, top_k=top_k)
    
    if not raw_results:
        return SearchResponse(query=query, results=[], total_results=0)
    
    # Enrich results with document filenames from database
    results = []
    for r in raw_results:
        # Get document filename
        doc_result = await db.execute(
            select(Document).where(Document.id == r["document_id"])
        )
        document = doc_result.scalar_one_or_none()
        filename = document.filename if document else "Unknown"
        
        results.append(SearchResult(
            chunk_id=r["chunk_id"],
            document_id=r["document_id"],
            filename=filename,
            text=r["text"],
            similarity_score=r["similarity_score"],
        ))
    
    return SearchResponse(
        query=query,
        results=results,
        total_results=len(results),
    )
