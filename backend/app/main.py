"""Main FastAPI application initialization."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import logging
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.database import init_db
from app.api import auth, predictions, alerts, nodes, weather

# Setup logging
logger = setup_logging()

# Create FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION,
    debug=settings.DEBUG
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted Host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]
)


# Initialize database
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    try:
        init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")


# Include routers
app.include_router(auth.router)
app.include_router(predictions.router)
app.include_router(alerts.router)
app.include_router(nodes.router)
app.include_router(weather.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        'name': settings.API_TITLE,
        'version': settings.API_VERSION,
        'status': 'running',
        'docs': '/docs'
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    from datetime import datetime
    return {
        'status': 'healthy',
        'timestamp': datetime.utcnow(),
        'service': settings.API_TITLE
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
