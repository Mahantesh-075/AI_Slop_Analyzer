from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config.settings import settings
from db.base import Base
from db.session import engine
import db.models  # ensure models are registered
from api.routers import health, scans, resources
from engine.security.ssrf_validator import SSRFValidationError


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables on startup (automatic schema setup)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Passive AI Slop and Risk Analyzer. Audits web applications and repositories for AI slop, security flaws, and compliance risks.",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# SSRF Error Handler
@app.exception_handler(SSRFValidationError)
async def ssrf_exception_handler(request: Request, exc: SSRFValidationError):
    return JSONResponse(
        status_code=400,
        content={"detail": f"SSRF Protection Error: {str(exc)}"}
    )

# Include Routers
app.include_router(health.router)
app.include_router(scans.router)
app.include_router(resources.router)


@app.get("/")
def root():
    return {
        "message": f"Welcome to {settings.APP_NAME} API v{settings.APP_VERSION}",
        "documentation": "/docs",
        "health": "/health",
        "resources": "/api/resources"
    }
