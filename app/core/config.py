import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """
    Core Application Settings.
    We use Pydantic's BaseSettings to automatically read from environment variables.
    This is best practice for 12-factor apps, allowing us to easily change config 
    between environments (dev, staging, prod) without changing code.
    """
    PROJECT_NAME: str = "WorkCtrl"
    API_V1_STR: str = "/api/v1"
    
    # Database Configuration
    # We switched from SQLite to PostgreSQL as requested. 
    # `postgresql+asyncpg` is the asynchronous driver, allowing FastAPI to handle 
    # many database requests concurrently without blocking the main event loop.
    POSTGRES_SERVER: str = os.getenv("POSTGRES_SERVER", "localhost")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "postgres")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "postgres")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "workctrl")
    
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        # Constructs the standard async Postgres connection string
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}/{self.POSTGRES_DB}"
    
    # Security/Auth Configuration
    SECRET_KEY: str = os.getenv("SECRET_KEY", "supersecretkey") 
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days
    
    # Redis Configuration for Rate Limiting
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    class Config:
        case_sensitive = True

# Instantiate a global settings object to be imported across the app
settings = Settings()
