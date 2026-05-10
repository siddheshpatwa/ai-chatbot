"""
Main FastAPI Application
=========================
This is the entry point of the backend server.

What happens here:
1. FastAPI app is created
2. CORS is configured (allows frontend to talk to backend)
3. Routes are registered (API endpoints)
4. Database is initialized
5. Server starts listening for requests

Run this file to start the server: python app.py
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import uvicorn
import multiprocessing

from config import settings
from database.db import init_db
from routes import upload, chat, documents, search, debug


# ─────────────────────────────────────────────
# LIFESPAN CONTEXT MANAGER
# ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs code on startup and shutdown.
    
    Startup:
    - Initialize database tables
    - Load AI models into memory
    - Verify vector store exists
    
    Shutdown:
    - Close database connections
    - Clean up resources
    """
    logger.info("🚀 Starting AI Chatbot Backend...")
    
    # Startup logic
    await init_db()  # Create database tables if they don't exist
    logger.info("✅ Database initialized")
    
    # NOTE: LLM is NOT preloaded here to keep startup fast.
    # It loads on the first /chat request.
    # To preload, uncomment:
    # from models.llm import llm
    # llm.load()
    
    logger.info(f"✅ Server ready at http://{settings.HOST}:{settings.PORT}")
    logger.info(f"📖 API docs: http://{settings.HOST}:{settings.PORT}/docs")
    
    yield  # Server runs here
    
    # Shutdown logic
    logger.info("👋 Shutting down...")


# ─────────────────────────────────────────────
# CREATE FASTAPI APP
# ─────────────────────────────────────────────
app = FastAPI(
    title="Local AI Chatbot API",
    description="Upload documents, search knowledge, chat with AI using RAG",
    version="1.0.0",
    lifespan=lifespan,
    debug=settings.DEBUG,
)


# ─────────────────────────────────────────────
# CORS MIDDLEWARE
# ─────────────────────────────────────────────
# CORS = Cross-Origin Resource Sharing
# Without this, browsers block frontend (localhost:3000) from calling backend (localhost:8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React/Vite dev servers
    allow_credentials=True,
    allow_methods=["*"],  # Allow GET, POST, DELETE, etc.
    allow_headers=["*"],  # Allow all headers
)


# ─────────────────────────────────────────────
# ROUTES / ENDPOINTS
# ─────────────────────────────────────────────
@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "message": "AI Chatbot API is running",
        "docs": "/docs",  # FastAPI auto-generates interactive API docs
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "llm_model": settings.LLM_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL,
        "vector_db": settings.VECTOR_DB,
    }


# ─── Register route modules ───
app.include_router(upload.router, prefix="/api", tags=["Upload"])
app.include_router(chat.router, prefix="/api", tags=["Chat"])
app.include_router(documents.router, prefix="/api", tags=["Documents"])
app.include_router(search.router, prefix="/api", tags=["Search"])
app.include_router(debug.router, prefix="/api", tags=["Debug"])


# ─────────────────────────────────────────────
# RUN SERVER
# ─────────────────────────────────────────────
if __name__ == "__main__":
    """
    Start the server when running: python app.py
    
    The multiprocessing.freeze_support() + spawn guard is REQUIRED on Windows.
    Without it, uvicorn's reload mode causes recursive process spawning
    which produces the colorama/KeyboardInterrupt traceback you saw.
    """
    multiprocessing.freeze_support()  # Required for Windows + PyInstaller
    
    uvicorn.run(
        "app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info",
        # Use 'spawn' on Windows to avoid multiprocessing issues with PyTorch
        # This is the default on Windows but being explicit prevents issues
    )
