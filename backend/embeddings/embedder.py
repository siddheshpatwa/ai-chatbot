"""
Embedding Model
===============
Converts text into vectors (lists of numbers).

What is an embedding?
- A way to represent text as numbers that capture meaning
- Similar texts produce similar vectors
- "cat" and "kitten" will have vectors close together
- "cat" and "airplane" will have vectors far apart

Why all-MiniLM-L6-v2?
- Small (80MB) but powerful
- Produces 384-dimensional vectors
- Fast on CPU
- Great for semantic search

Visual example:
  "What is AI?"     → [0.12, -0.34, 0.89, ...]  (384 numbers)
  "Define AI"       → [0.11, -0.33, 0.91, ...]  (very similar!)
  "Recipe for cake" → [-0.78, 0.45, -0.12, ...] (very different)

The vector database uses these numbers to find similar chunks.
"""

import numpy as np
from sentence_transformers import SentenceTransformer
from loguru import logger
from typing import Union
import time

from config import settings


class EmbeddingModel:
    """
    Wrapper around sentence-transformers for generating embeddings.
    
    Uses lazy loading: model is only downloaded/loaded when first needed.
    This prevents slow startup if embeddings aren't used immediately.
    """
    
    _instance = None  # Singleton pattern - only one model loaded at a time
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._model = None  # Not loaded yet
    
    @property
    def model(self) -> SentenceTransformer:
        """
        Lazy load the model on first access.
        
        First call: downloads model from HuggingFace (~80MB), loads into memory
        Subsequent calls: returns already-loaded model instantly
        """
        if self._model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            logger.info("(First load may take a minute to download...)")
            start = time.time()
            self._model = SentenceTransformer(self.model_name)
            elapsed = time.time() - start
            logger.info(f"Embedding model loaded in {elapsed:.1f}s")
        return self._model
    
    def embed_text(self, text: str) -> np.ndarray:
        """
        Convert a single text string to a vector.
        
        Args:
            text: Any text string
            
        Returns:
            numpy array of shape (384,) for all-MiniLM-L6-v2
            
        Example:
            vector = embedder.embed_text("What is machine learning?")
            print(vector.shape)  # (384,)
            print(vector[:5])    # [-0.12, 0.34, 0.89, -0.45, 0.23]
        """
        if not text or not text.strip():
            raise ValueError("Cannot embed empty text")
        
        vector = self.model.encode(text, convert_to_numpy=True)
        return vector
    
    def embed_batch(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """
        Convert multiple texts to vectors efficiently.
        
        Processing in batches is much faster than one-by-one.
        
        Args:
            texts: List of text strings
            batch_size: How many texts to process at once
            
        Returns:
            numpy array of shape (len(texts), 384)
            
        Example:
            chunks = ["chunk 1 text", "chunk 2 text", "chunk 3 text"]
            vectors = embedder.embed_batch(chunks)
            print(vectors.shape)  # (3, 384)
        """
        if not texts:
            return np.array([])
        
        logger.info(f"Embedding {len(texts)} texts in batches of {batch_size}...")
        start = time.time()
        
        vectors = self.model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            show_progress_bar=len(texts) > 10,  # Show progress for large batches
        )
        
        elapsed = time.time() - start
        logger.info(f"Embedded {len(texts)} texts in {elapsed:.2f}s")
        
        return vectors
    
    def similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two vectors.
        
        Returns a value between -1 and 1:
        - 1.0 = identical meaning
        - 0.0 = unrelated
        - -1.0 = opposite meaning
        
        This is how the vector database finds similar chunks!
        """
        # Cosine similarity formula: dot(a, b) / (|a| * |b|)
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    @property
    def dimension(self) -> int:
        """Return the vector dimension (384 for all-MiniLM-L6-v2)"""
        return self.model.get_sentence_embedding_dimension()


# ─── Global instance ───
# Import this in other files: from embeddings.embedder import embedder
embedder = EmbeddingModel()


# ─────────────────────────────────────────────
# QUICK TEST
# ─────────────────────────────────────────────
if __name__ == "__main__":
    """
    Test the embedding model.
    Run: python embeddings/embedder.py
    """
    print("Testing embedding model...")
    
    texts = [
        "What is artificial intelligence?",
        "Define machine learning",
        "How do I bake a chocolate cake?",
    ]
    
    vectors = embedder.embed_batch(texts)
    print(f"\nVector shape: {vectors.shape}")
    print(f"Dimension: {embedder.dimension}")
    
    # Compare similarities
    sim_ai_ml = embedder.similarity(vectors[0], vectors[1])
    sim_ai_cake = embedder.similarity(vectors[0], vectors[2])
    
    print(f"\nSimilarity 'AI' vs 'machine learning': {sim_ai_ml:.3f}")
    print(f"Similarity 'AI' vs 'baking cake':       {sim_ai_cake:.3f}")
    print("\nExpected: AI/ML similarity >> AI/cake similarity")
