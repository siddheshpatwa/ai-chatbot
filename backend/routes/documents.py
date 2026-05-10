"""
Documents Route
===============
GET  /api/documents       - List all uploaded documents
GET  /api/documents/{id}  - Get document details + chunks
DELETE /api/documents/{id} - Delete document and its vectors
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from loguru import logger
from typing import List

from database.db import get_db
from database.models import Document, Chunk, DocumentResponse, ChunkResponse
from vectorstore.faiss_store import vector_store

router = APIRouter()


@router.get("/documents", response_model=List[DocumentResponse])
async def list_documents(db: AsyncSession = Depends(get_db)):
    """
    List all uploaded documents.
    
    Returns metadata for each document (not the full text).
    """
    result = await db.execute(select(Document).order_by(Document.upload_date.desc()))
    documents = result.scalars().all()
    return documents


@router.get("/documents/{document_id}")
async def get_document(document_id: int, db: AsyncSession = Depends(get_db)):
    """
    Get a specific document with all its chunks.
    
    Useful for inspecting how a document was processed.
    """
    # Get document
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
    
    # Get chunks
    chunks_result = await db.execute(
        select(Chunk)
        .where(Chunk.document_id == document_id)
        .order_by(Chunk.chunk_index)
    )
    chunks = chunks_result.scalars().all()
    
    return {
        "document": DocumentResponse.model_validate(document),
        "chunks": [ChunkResponse.model_validate(c) for c in chunks],
        "total_chunks": len(chunks),
    }


@router.delete("/documents/{document_id}")
async def delete_document(document_id: int, db: AsyncSession = Depends(get_db)):
    """
    Delete a document and all associated data:
    - File from disk
    - Chunks from database
    - Vectors from FAISS
    - Document record from database
    """
    # Check document exists
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
    
    # Delete file from disk
    from pathlib import Path
    file_path = Path(document.file_path)
    if file_path.exists():
        file_path.unlink()
        logger.info(f"Deleted file: {file_path}")
    
    # Delete vectors from FAISS
    removed_vectors = vector_store.delete_by_document(document_id)
    logger.info(f"Removed {removed_vectors} vectors for document {document_id}")
    
    # Delete chunks from database (cascade from document)
    await db.execute(delete(Chunk).where(Chunk.document_id == document_id))
    
    # Delete document record
    await db.delete(document)
    await db.commit()
    
    logger.info(f"Deleted document {document_id}: {document.filename}")
    
    return {
        "message": f"Document '{document.filename}' deleted successfully",
        "vectors_removed": removed_vectors,
    }
