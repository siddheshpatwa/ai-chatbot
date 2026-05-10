"""
Document Processor
==================
Handles reading and extracting text from uploaded files.

Supported formats:
- PDF  → uses pypdf
- TXT  → plain text read
- CSV  → uses pandas, converts rows to text

Data Flow:
  File on disk → extract text → return raw string

This is the FIRST step in the RAG pipeline.
"""

import pandas as pd
from pathlib import Path
from pypdf import PdfReader
from loguru import logger
from typing import Optional


class DocumentProcessor:
    """
    Reads different file types and returns their text content.
    
    Why a class?
    - Groups related methods together
    - Easy to extend with new file types later
    - Can hold shared state (like config)
    """
    
    SUPPORTED_TYPES = {".pdf", ".txt", ".csv", ".md"}
    
    def extract_text(self, file_path: str | Path) -> str:
        """
        Main entry point: detect file type and extract text.
        
        Args:
            file_path: Path to the uploaded file
            
        Returns:
            Extracted text as a single string
            
        Raises:
            ValueError: If file type is not supported
            Exception: If file cannot be read
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        suffix = path.suffix.lower()
        
        if suffix not in self.SUPPORTED_TYPES:
            raise ValueError(
                f"Unsupported file type: {suffix}. "
                f"Supported: {', '.join(self.SUPPORTED_TYPES)}"
            )
        
        logger.info(f"Extracting text from {path.name} ({suffix})")
        
        # Route to the correct extractor
        if suffix == ".pdf":
            return self._extract_pdf(path)
        elif suffix == ".txt" or suffix == ".md":
            return self._extract_txt(path)
        elif suffix == ".csv":
            return self._extract_csv(path)
    
    def _extract_pdf(self, path: Path) -> str:
        """
        Extract text from PDF files.
        
        How it works:
        - PdfReader opens the PDF
        - Iterates through each page
        - Extracts text from each page
        - Joins all pages with newlines
        
        Common issue: Scanned PDFs (images) return empty text.
        Solution: OCR (future feature)
        """
        reader = PdfReader(str(path))
        pages_text = []
        
        for page_num, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                pages_text.append(f"[Page {page_num + 1}]\n{text}")
        
        if not pages_text:
            logger.warning(f"No text extracted from {path.name}. May be a scanned PDF.")
            return ""
        
        full_text = "\n\n".join(pages_text)
        logger.info(f"Extracted {len(full_text)} characters from {len(pages_text)} pages")
        return full_text
    
    def _extract_txt(self, path: Path) -> str:
        """
        Read plain text files.
        
        Tries UTF-8 first, falls back to latin-1 for older files.
        """
        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            logger.warning(f"UTF-8 failed for {path.name}, trying latin-1")
            return path.read_text(encoding="latin-1")
    
    def _extract_csv(self, path: Path) -> str:
        """
        Convert CSV to readable text.
        
        Strategy: Convert each row to a sentence-like format.
        
        Example CSV:
            Name, Age, City
            Alice, 30, NYC
        
        Becomes:
            Row 1: Name=Alice, Age=30, City=NYC
        """
        df = pd.read_csv(path)
        
        # Convert each row to "key=value, key=value" format
        rows_as_text = []
        for idx, row in df.iterrows():
            row_text = ", ".join([f"{col}={val}" for col, val in row.items()])
            rows_as_text.append(f"Row {idx + 1}: {row_text}")
        
        # Add column summary at the top
        header = f"CSV File with {len(df)} rows and columns: {', '.join(df.columns.tolist())}\n\n"
        return header + "\n".join(rows_as_text)


class TextChunker:
    """
    Splits long text into smaller overlapping chunks.
    
    Why chunk?
    - LLMs have token limits (can't process entire books at once)
    - Smaller chunks = more precise vector search
    - Overlap prevents losing context at chunk boundaries
    
    Example with chunk_size=20, overlap=5:
    Text: "The quick brown fox jumps over the lazy dog"
    
    Chunk 1: "The quick brown fox j"
    Chunk 2: "fox jumps over the la"  ← starts 5 chars before chunk 1 ended
    Chunk 3: "the lazy dog"
    
    The overlap ensures "fox jumps" isn't split across chunks without context.
    """
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        """
        Args:
            chunk_size: Target size of each chunk in characters
            chunk_overlap: How many characters to repeat between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def split(self, text: str) -> list[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: The full document text
            
        Returns:
            List of text chunks
        """
        if not text or not text.strip():
            return []
        
        # Clean up whitespace
        text = self._clean_text(text)
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # Don't cut in the middle of a word
            if end < len(text):
                # Find the last space before the end position
                last_space = text.rfind(" ", start, end)
                if last_space > start:
                    end = last_space
            
            chunk = text[start:end].strip()
            
            if chunk:  # Only add non-empty chunks
                chunks.append(chunk)
            
            # Move start forward, but overlap with previous chunk
            start = end - self.chunk_overlap
            
            # Prevent infinite loop if overlap >= chunk_size
            if start <= 0 or start >= len(text):
                break
        
        logger.info(f"Split text into {len(chunks)} chunks")
        return chunks
    
    def _clean_text(self, text: str) -> str:
        """
        Basic text cleaning:
        - Remove excessive whitespace
        - Normalize line endings
        """
        import re
        # Replace multiple whitespace/newlines with single space
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def split_by_sentences(self, text: str) -> list[str]:
        """
        Alternative: Split by sentences instead of character count.
        Better for preserving meaning, but chunks vary in size.
        """
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        current_chunk = []
        current_size = 0
        
        for sentence in sentences:
            if current_size + len(sentence) > self.chunk_size and current_chunk:
                chunks.append(" ".join(current_chunk))
                # Keep last sentence for overlap
                current_chunk = current_chunk[-1:] if self.chunk_overlap > 0 else []
                current_size = sum(len(s) for s in current_chunk)
            
            current_chunk.append(sentence)
            current_size += len(sentence)
        
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks


# ─────────────────────────────────────────────
# QUICK TEST
# ─────────────────────────────────────────────
if __name__ == "__main__":
    """Test the chunker with sample text"""
    chunker = TextChunker(chunk_size=100, chunk_overlap=20)
    
    sample = """
    Artificial intelligence (AI) is intelligence demonstrated by machines, 
    as opposed to the natural intelligence displayed by animals including humans. 
    AI research has been defined as the field of study of intelligent agents, 
    which refers to any system that perceives its environment and takes actions 
    that maximize its chance of achieving its goals.
    """
    
    chunks = chunker.split(sample)
    print(f"Created {len(chunks)} chunks:")
    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i+1} ({len(chunk)} chars):")
        print(chunk)
