"""
Configuration Management
========================
This file loads settings from .env and provides them to the rest of the app.

Why we need this:
- Centralized configuration (change settings in one place)
- Environment-specific settings (dev vs production)
- Type safety with Pydantic
- Default values for optional settings
"""

from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Literal


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Pydantic automatically:
    - Loads values from .env file
    - Validates types (e.g., PORT must be an integer)
    - Provides defaults if not specified
    - Raises errors if required fields are missing
    """
    
    # ─── Server Settings ───
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True
    
    # ─── Model Settings ───
    LLM_MODEL: str = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    MAX_TOKENS: int = 512
    TEMPERATURE: float = 0.7
    
    # ─── Vector Database ───
    VECTOR_DB: Literal["faiss", "chromadb"] = "faiss"
    VECTOR_DIMENSION: int = 384  # Must match embedding model output
    TOP_K: int = 3  # Number of similar chunks to retrieve
    
    # ─── Document Processing ───
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    MAX_FILE_SIZE_MB: int = 10
    
    # ─── Database ───
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/chatbot.db"
    
    # ─── Paths ───
    UPLOAD_DIR: Path = Path("./uploads")
    DATA_DIR: Path = Path("./data")
    VECTOR_STORE_PATH: Path = Path("./data/vector_store")
    
    class Config:
        """Pydantic configuration"""
        env_file = ".env"  # Load from .env file
        case_sensitive = True  # Environment variables are case-sensitive
    
    def __init__(self, **kwargs):
        """Create necessary directories on initialization"""
        super().__init__(**kwargs)
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.VECTOR_STORE_PATH.mkdir(parents=True, exist_ok=True)


# ─── Global Settings Instance ───
# Import this in other files: from config import settings
settings = Settings()


# ─── Helper Functions ───
def get_max_file_size_bytes() -> int:
    """Convert MB to bytes for file upload validation"""
    return settings.MAX_FILE_SIZE_MB * 1024 * 1024


if __name__ == "__main__":
    """Test configuration loading"""
    print("Configuration loaded successfully:")
    print(f"  LLM Model: {settings.LLM_MODEL}")
    print(f"  Embedding Model: {settings.EMBEDDING_MODEL}")
    print(f"  Vector DB: {settings.VECTOR_DB}")
    print(f"  Upload Directory: {settings.UPLOAD_DIR}")
    print(f"  Max File Size: {settings.MAX_FILE_SIZE_MB}MB")
