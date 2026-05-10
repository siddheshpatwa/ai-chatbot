"""
Database Connection and Initialization
=======================================
Sets up the SQLite database connection using SQLAlchemy.

SQLAlchemy is an ORM (Object-Relational Mapper):
- Instead of writing raw SQL, you work with Python objects
- Example: session.query(Document).all() instead of SELECT * FROM documents

Async vs Sync:
- FastAPI is async (handles many requests simultaneously)
- We use aiosqlite for async SQLite access
- This prevents the database from blocking other requests
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from loguru import logger

from config import settings
from database.models import Base


# ─────────────────────────────────────────────
# DATABASE ENGINE
# ─────────────────────────────────────────────
# The engine is the connection to the database
# echo=True prints all SQL queries (useful for debugging, disable in production)
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # Log SQL queries in debug mode
    connect_args={"check_same_thread": False},  # Required for SQLite
)

# Session factory - creates database sessions
# A session is like a "conversation" with the database
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Keep objects accessible after commit
)


# ─────────────────────────────────────────────
# DEPENDENCY INJECTION
# ─────────────────────────────────────────────
async def get_db():
    """
    FastAPI dependency that provides a database session.
    
    Usage in route handlers:
        @app.get("/documents")
        async def list_docs(db: AsyncSession = Depends(get_db)):
            ...
    
    The 'async with' ensures the session is always closed,
    even if an error occurs (like a try/finally block).
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()  # Save changes if no errors
        except Exception:
            await session.rollback()  # Undo changes if error occurred
            raise


# ─────────────────────────────────────────────
# INITIALIZATION
# ─────────────────────────────────────────────
async def init_db():
    """
    Create all database tables if they don't exist.
    Called once on application startup.
    
    Base.metadata.create_all() reads all models that inherit from Base
    and creates the corresponding tables in SQLite.
    """
    logger.info("Initializing database...")
    async with engine.begin() as conn:
        # Create tables based on models in database/models.py
        await conn.run_sync(Base.metadata.create_all)
    logger.info(f"Database ready at: {settings.DATABASE_URL}")


async def drop_all_tables():
    """
    ⚠️  WARNING: Deletes all data!
    Only use during development for resetting the database.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    logger.warning("All database tables dropped!")
