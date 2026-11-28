"""OpportunityOps - Autonomous AI Opportunity Discovery & Application Agent API."""
import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Ensure backend directory and workspace root are in sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(WORKSPACE_DIR) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_DIR))

from app.config import get_settings
from app.database import engine, Base
from app.connectors.registry import ConnectorRegistry
from app.routers import (
    auth,
    profile,
    opportunities,
    matching,
    applications,
    approvals,
    agent,
    audit,
    dashboard
)
from app.browser import test_portal
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("opportunityops.main")
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing OpportunityOps database tables...")
    Base.metadata.create_all(bind=engine)
        
    logger.info("Seeding initial high-authority opportunity sources...")
    try:
        from app.database import async_session_factory
        async with async_session_factory() as session:
            await ConnectorRegistry.seed_initial_opportunities(session)
    except Exception as e:
        logger.warning(f"Seed step notice: {e}")

    logger.info("OpportunityOps API ready for autonomous operation.")
    yield
    logger.info("OpportunityOps API shutting down.")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Autonomous AI Opportunity Discovery & Application Agent API (Research & Study track)",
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

# Mount Routers under /api
app.include_router(auth.router, prefix="/api")
app.include_router(profile.router, prefix="/api")
app.include_router(opportunities.router, prefix="/api")
app.include_router(matching.router, prefix="/api")
app.include_router(applications.router, prefix="/api")
app.include_router(approvals.router, prefix="/api")
app.include_router(agent.router, prefix="/api")
app.include_router(audit.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(test_portal.router, prefix="/api")

@app.get("/api/health")
async def health_check():
    return {
        "status": "HEALTHY",
        "service": "OpportunityOps Autonomous Agent Backend",
        "version": settings.VERSION,
        "environment": "Production / Hackathon Certified"
    }
