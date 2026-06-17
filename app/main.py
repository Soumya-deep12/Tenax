from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
from app.routers import resources, bookings, food, auth, roles, employees, superuser
from app.db.redis import init_redis, close_redis
from app.middleware.rate_limit import RateLimitMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_redis()
    yield
    await close_redis()


# Create the main FastAPI application
app = FastAPI(
    title="WorkCtrl API",
    description="Multi-tenant booking and resource management system.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate Limiting Middleware for Auth
app.add_middleware(RateLimitMiddleware, max_requests=5, window_seconds=60)

# Include routers
app.include_router(auth.router)
app.include_router(superuser.router)
app.include_router(roles.router)
app.include_router(employees.router)
app.include_router(resources.router)
app.include_router(bookings.router)
app.include_router(food.router)

# Serve the frontend static files from the /frontend directory.
# The API routes above take priority because they are registered first.
_frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.isdir(_frontend_dir):
    app.mount("/app", StaticFiles(directory=_frontend_dir, html=True), name="frontend")

@app.get("/health")
async def health_check():
    """
    Simple endpoint to verify the server is running.
    """
    
    return {"status": "ok"}

@app.get("/")
async def root():
    """
    Redirect to the frontend application.
    """

    from fastapi.responses import RedirectResponse
    if os.path.isdir(_frontend_dir):
        return RedirectResponse(url="/app")
    return RedirectResponse(url="/docs")
