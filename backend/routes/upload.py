"""
Upload Route
============
POST /api/upload

Handles document uploads and triggers the full processing pipeline:
1. Validate file type and size
2. Save file to disk
3. Extract text
4. Split into chunks
5. Generate embeddings
6. Store in vector database
7. Save metadata to SQLite

This is the most complex route because it orchestrates multiple components.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pathlib import Path
from loguru import logger
import shutil
import time

from config import settings, get_max_file_size_bytes
from database.db import get_db
from database.models import Document, Chunk, DocumentResponse
from rag.document_processor import DocumentProcessor, TextChunker
from embeddings.embedder import embedder
from vectorstore.faiss_store import vector_store

router = APIRouter()

# Initialize processors
doc_processor = DocumentProcessor()
chunker = TextChunker(
    chunk_size=settings.CHUNK_SIZE,
    chunk_overlap=settings.CHUNK_OVERLAP,
)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".csv", ".md"}


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload and process a document.
    
    Steps:
    1. Validate file
    2. Save to disk
    3. Extract text
    4. Chunk text
    5. Embed chunks
    6. Store vectors
    7. Save to database
    
    Returns document metadata including chunk count.
    """
    start_time = time.time()
    
    # ─── Step 1: Validate file ───
    suffix = Path(file.filename).suffix.lower()
    
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{suffix}' not supported. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Check file size
    content = await file.read()
    file_size = len(content)
    max_size = get_max_file_size_bytes()
    
    if file_size > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large: {file_size / 1024 / 1024:.1f}MB. Max: {settings.MAX_FILE_SIZE_MB}MB"
        )
    
    # ─── Step 2: Save file to disk ───
    file_path = settings.UPLOAD_DIR / file.filename
    
    # Handle duplicate filenames by adding a timestamp
    if file_path.exists():
        stem = Path(file.filename).stem
        file_path = settings.UPLOAD_DIR / f"{stem}_{int(time.time())}{suffix}"
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    logger.info(f"Saved file: {file_path}")
    
    try:
        # ─── Step 3: Extract text ───
        logger.info("Extracting text...")
        text = doc_processor.extract_text(file_path)
        
        if not text.strip():
            raise HTTPException(
                status_code=422,
                detail="Could not extract text from file. PDF may be scanned/image-based."
            )
        
        # ─── Step 4: Split into chunks ───
        logger.info("Splitting into chunks...")
        chunks = chunker.split(text)
        
        if not chunks:
            raise HTTPException(status_code=422, detail="No text chunks created from document")
        
        # ─── Step 5: Save document to database ───
        document = Document(
            filename=file.filename,
            file_type=suffix.lstrip("."),
            file_path=str(file_path),
            file_size=file_size,
            chunk_count=len(chunks),
        )
        db.add(document)
        await db.flush()  # Get the document ID without committing
        
        # ─── Step 6: Save chunks to database ───
        chunk_objects = []
        for i, chunk_text in enumerate(chunks):
            chunk = Chunk(
                document_id=document.id,
                chunk_index=i,
                text=chunk_text,
                char_count=len(chunk_text),
            )
            db.add(chunk)
            chunk_objects.append(chunk)
        
        await db.flush()  # Get chunk IDs
        
        # ─── Step 7: Generate embeddings ───
        logger.info(f"Generating embeddings for {len(chunks)} chunks...")
        vectors = embedder.embed_batch(chunks)
        
        # ─── Step 8: Store in vector database ───
        logger.info("Storing vectors in FAISS...")
        vector_store.add_vectors(
            vectors=vectors,
            chunk_ids=[c.id for c in chunk_objects],
            document_ids=[document.id] * len(chunks),
            texts=chunks,
        )
        
        # Commit everything to database
        await db.commit()
        await db.refresh(document)
        
        elapsed = time.time() - start_time
        logger.info(f"✅ Document processed in {elapsed:.2f}s: {file.filename} ({len(chunks)} chunks)")
        
        return document
    
    except HTTPException:
        # Clean up file if processing failed
        file_path.unlink(missing_ok=True)
        raise
    except Exception as e:
        # Clean up file if processing failed
        file_path.unlink(missing_ok=True)
        logger.error(f"Error processing document: {e}")
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
