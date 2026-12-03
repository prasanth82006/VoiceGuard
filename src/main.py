"""FastAPI application entrypoint for VoiceGuard."""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.analytics import router as analytics_router
from src.api.audits import router as audits_router
from src.api.calls import router as calls_router
from src.api.policies import router as policies_router
from src.config import get_settings
from src.database.connection import mongo_manager
from src.database.indexes import ensure_indexes
from src.policies.policy_manager import PolicyManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("voiceguard.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize MongoDB connection, indexes, and default safety policies."""
    db = mongo_manager.connect()
    ensure_indexes(db)
    PolicyManager(db).seed_default_policies()
    logger.info("VoiceGuard startup complete.")
    yield
    mongo_manager.close()


settings = get_settings()

app = FastAPI(
    title="VoiceGuard API",
    description="AI Voice Agent Safety & Invariant Verification Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(calls_router)
app.include_router(audits_router)
app.include_router(policies_router)
app.include_router(analytics_router)
