from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# 1. Create the Async Engine
# The Engine is the starting point for any SQLAlchemy application.
# It manages the connection pool to PostgreSQL. We use `create_async_engine` 
# because we are using the `asyncpg` driver for non-blocking I/O.
engine = create_async_engine(
    settings.SQLALCHEMY_DATABASE_URI, 
    echo=True, # Set to True to log all SQL queries (good for learning/debugging)
    future=True # Enforce SQLAlchemy 2.0 style usage
)

# 2. Create the Session Factory
# A Session is a "workspace" for your objects. It holds connections and transactions.
# We create a factory (`SessionLocal`) that we will use in our FastAPI dependencies 
# to spawn a new Session for every incoming HTTP request.
SessionLocal = sessionmaker(
    bind=engine, 
    class_=AsyncSession, # Explicitly tell it to use AsyncSession
    expire_on_commit=False, # Prevents objects from expiring after commit, useful in async contexts
    autocommit=False, 
    autoflush=False
)

# 3. FastAPI Dependency
# This generator function will be injected into our API endpoints.
# It ensures that a database session is opened when a request starts, 
# and cleanly closed (yielding back to the connection pool) when the request finishes.
async def get_db() -> AsyncSession:
    async with SessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
