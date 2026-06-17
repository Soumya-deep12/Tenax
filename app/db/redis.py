import redis.asyncio as redis
from typing import Optional
from app.core.config import settings

# Global redis client instance
redis_client: Optional[redis.Redis] = None

async def init_redis():
    """
    Initialize the Redis connection pool.
    """
    
    global redis_client
    redis_client = redis.from_url(
        settings.REDIS_URL, 
        encoding="utf-8", 
        decode_responses=True
    )

async def close_redis():
    """
    Close the Redis connection pool.
    """

    global redis_client
    if redis_client:
        await redis_client.close()
