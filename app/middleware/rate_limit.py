from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import time

from app.db.redis import redis_client

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to rate limit requests to authentication endpoints.
    Uses a fixed window algorithm with Redis.
    """

    def __init__(self, app: ASGIApp, max_requests: int = 5, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    async def dispatch(self, request: Request, call_next):
        # Only rate limit /auth/ endpoints
        if not request.url.path.startswith("/auth/"):
            return await call_next(request)

        # Identify client by IP address
        client_ip = request.client.host if request.client else "127.0.0.1"
        
        # We need the redis_client to be initialized
        if redis_client is None:
            
            return await call_next(request)

        # Current time window (e.g., minute bucket)
        current_minute = int(time.time() // self.window_seconds)
        redis_key = f"rate_limit:{client_ip}:{current_minute}"

        try:
            # Increment the request count for this IP in the current window
            request_count = await redis_client.incr(redis_key)
            
            # Set expiry for the key if it's the first request in the window
            if request_count == 1:
                await redis_client.expire(redis_key, self.window_seconds + 5)
            
            # If the count exceeds the maximum allowed requests, reject the request
            if request_count > self.max_requests:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Too Many Requests"}
                )
        except Exception:
            # If Redis throws an exception (e.g. connection error), fail open so users can still log in,
            # or fail closed. Failing open is standard for availability, but could be abused.
            pass

        return await call_next(request)
