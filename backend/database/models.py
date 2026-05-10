"""
Database Models (Tables)
=========================
Defines the structure of our SQLite database tables.

We store:
1. Documents - metadata about uploaded files
2. Chunks - text pieces extracted from documents
3. ChatHistory - conversation logs

Why SQLite?
- No separate database server needed
- Perfect for local development
- Can upgrade to PostgreSQL later if needed
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Document(Base):
    """
    Stores metadata about uploaded documents.
    
    Example row:
    id=1, filename="research.pdf", file_type="pdf", 
    file_size=1024000, upload_date="2024-01-15", chunk_count=25
    """
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)  # pdf, txt, csv
    file_path = Column(String(500), nullable=False)  # Where file is stored on disk
    file_size = Column(Integer, nullable=False)  # Bytes
    upload_date = Column(DateTime, default=datetime.utcnow)
    chunk_count = Column(Integer, default=0)  # How many chunks created from this doc
    
    # Relationship: One document has many chunks
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(id={self.id}, filename='{self.filename}')>"


class Chunk(Base):
    """
    Stores text chunks extracted from documents.
    
    Why chunks?
    - LLMs have token limits (can't process entire books)
    - Smaller chunks = more precise retrieval
    - Each chunk gets its own embedding vector
    
    Example row:
    id=1, document_id=1, chunk_index=0, 
    text="Introduction to AI...", char_count=500
    """
    __tablename__ = "chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)  # Order within document (0, 1, 2...)
    text = Column(Text, nullable=False)  # The actual text content
    char_count = Column(Integer, nullable=False)
    created_date = Column(DateTime, default=datetime.utcnow)
    
    # Relationship: Each chunk belongs to one document
    document = relationship("Document", back_populates="chunks")
    
    def __repr__(self):
        preview = self.text[:50] + "..." if len(self.text) > 50 else self.text
        return f"<Chunk(id={self.id}, doc_id={self.document_id}, text='{preview}')>"


class ChatHistory(Base):
    """
    Stores conversation history.
    
    Why store chat history?
    - Users can review past conversations
    - Can implement "memory" (AI remembers context)
    - Analytics and debugging
    
    Example row:
    id=1, user_message="What is RAG?", 
    ai_response="RAG stands for...", 
    context_used="[chunk1, chunk2]", timestamp="2024-01-15 10:30:00"
    """
    __tablename__ = "chat_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_message = Column(Text, nullable=False)
    ai_response = Column(Text, nullable=False)
    context_used = Column(Text, nullable=True)  # JSON string of retrieved chunks
    timestamp = Column(DateTime, default=datetime.utcnow)
    response_time = Column(Float, nullable=True)  # Seconds taken to generate response
    
    def __repr__(self):
        return f"<ChatHistory(id={self.id}, timestamp={self.timestamp})>"


# ─────────────────────────────────────────────
# PYDANTIC SCHEMAS (API Request/Response Models)
# ─────────────────────────────────────────────
"""
These define the shape of data sent to/from the API.
SQLAlchemy models = database tables
Pydantic models = API data validation
"""

from pydantic import BaseModel, Field
from typing import Optional, List


class DocumentResponse(BaseModel):
    """Response when listing or uploading documents"""
    id: int
    filename: str
    file_type: str
    file_size: int
    upload_date: datetime
    chunk_count: int
    
    class Config:
        from_attributes = True  # Allows conversion from SQLAlchemy model


class ChunkResponse(BaseModel):
    """Response when viewing chunks"""
    id: int
    document_id: int
    chunk_index: int
    text: str
    char_count: int
    
    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    """Request body for /chat endpoint"""
    message: str = Field(..., min_length=1, max_length=2000, description="User's question")
    use_rag: bool = Field(default=True, description="Whether to use RAG or just LLM")
    top_k: Optional[int] = Field(default=3, description="Number of chunks to retrieve")


class ChatResponse(BaseModel):
    """Response from /chat endpoint"""
    response: str
    context_used: Optional[List[str]] = None  # Retrieved chunks
    response_time: float
    model_used: str

    model_config = {"protected_namespaces": ()}


class SearchRequest(BaseModel):
    """Request body for /search endpoint"""
    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResult(BaseModel):
    """Individual search result"""
    chunk_id: int
    document_id: int
    filename: str
    text: str
    similarity_score: float


class SearchResponse(BaseModel):
    """Response from /search endpoint"""
    query: str
    results: List[SearchResult]
    total_results: int
