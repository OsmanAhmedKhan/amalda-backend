import os
import hmac
import uuid
import logging
import asyncio
import contextvars
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Header, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
import uvicorn
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

# --- 1. LOGGING & DB SETUP ---
os.makedirs("./logs", exist_ok=True)

request_id_context_var = contextvars.ContextVar("request_id", default="SYSTEM")


class RequestIDFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id_context_var.get()
        return True


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] - [ReqID: %(request_id)s] - %(message)s",
    handlers=[
        logging.FileHandler("./logs/amalda_backend.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

for handler in logging.root.handlers:
    handler.addFilter(RequestIDFilter())

logger = logging.getLogger("AMALDA_API")

from app.core.config import settings
from app.core.rate_limit import limiter
from app.db.session import engine, Base, get_db
from app.db import models  # Ensure all models are registered before create_all
from app.api.v1.api_router import api_router

from app.retrieval.vector_store import VectorDatabase
from app.parsers.pdf_parser import LegalDocumentParser
from app.agents.graph import build_agent_graph
from app.workers.db_queue import document_worker_loop, sweep_orphaned_tasks

IS_PRODUCTION = (
    os.getenv("ENVIRONMENT", "production").strip().lower() == "production"
    or bool(os.getenv("RENDER"))
)


async def resilient_worker_launcher(app_state):
    while True:
        try:
            await document_worker_loop(app_state)
        except asyncio.CancelledError:
            logger.info("Worker thread cleanly cancelled.")
            break
        except Exception as e:
            logger.error(f"Worker loop crashed fatally: {e}. Restarting in 5s...")
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🟢 STARTUP: Initializing Supabase tables and engines...")
    Base.metadata.create_all(bind=engine)

    app.state.db = VectorDatabase()
    app.state.parser = LegalDocumentParser()
    app.state.agent_graph = build_agent_graph()

    sweep_orphaned_tasks()
    worker_task = asyncio.create_task(resilient_worker_launcher(app.state))
    logger.info("🟢 STARTUP: All cloud systems operational.")

    yield

    logger.info("🔴 SHUTDOWN: Safely closing engines...")
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass

    app.state.db = None
    app.state.parser = None
    app.state.agent_graph = None


# Disable /docs, /redoc, and /openapi.json in production (Audit 10.3)
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise Backend for Multi-Agent Legal Document Analysis",
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        token = request_id_context_var.set(request_id)

        try:
            response: Response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "no-referrer"
            return response
        finally:
            request_id_context_var.reset(token)


app.add_middleware(RequestIDMiddleware)

# Strict exact-origin CORS allowlist — never allow "*" with credentials (Audit 6.2)
default_origins = (
    "https://amaldalegal.pages.dev"
    if IS_PRODUCTION
    else "https://amaldalegal.pages.dev,http://localhost:3000,http://127.0.0.1:3000"
)
raw_origins = os.getenv("ALLOWED_ORIGINS", default_origins).split(",")
allowed_origins = [
    origin.strip().rstrip("/")
    for origin in raw_origins
    if origin.strip() and origin.strip() != "*"
]
if not allowed_origins:
    allowed_origins = ["https://amaldalegal.pages.dev"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-API-Key",
        "X-Request-ID",
        "Accept",
    ],
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(api_router, prefix="/api/v1")


# --- FAST LIVENESS HEALTH CHECK (Used by Render & UptimeRobot) ---
@app.get("/", include_in_schema=False)
@app.head("/", include_in_schema=False)
@app.head("/health", include_in_schema=False)
@app.get("/health", summary="Health Check")
async def health_check():
    return {
        "system": settings.PROJECT_NAME,
        "version": "v1",
        "status": "healthy",
        "ready": app.state.db is not None,
    }


# --- DEEP DEPENDENCY CHECK (Protected by X-API-Key — Audit 3.6) ---
@app.get("/health/deep", summary="Deep Dependency Health Check", include_in_schema=False)
def deep_health_check(
    db: Session = Depends(get_db),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    expected_key = os.getenv("AMALDA_BACKEND_API_KEY") or getattr(settings, "API_KEY", None)
    if not expected_key or not x_api_key or not hmac.compare_digest(x_api_key, expected_key):
        raise HTTPException(status_code=403, detail="Forbidden")

    health_status = {
        "system": settings.PROJECT_NAME,
        "version": "v1",
        "status": "healthy",
        "dependencies": {
            "sql_database": "unknown",
            "vector_store": "unknown",
        },
    }

    try:
        db.execute(text("SELECT 1"))
        health_status["dependencies"]["sql_database"] = "healthy"
    except Exception as e:
        logger.error(f"Deep Health Check Failed (SQL): {e}")
        health_status["dependencies"]["sql_database"] = "unhealthy"
        health_status["status"] = "degraded"

    try:
        app.state.db.count()
        health_status["dependencies"]["vector_store"] = "healthy"
    except Exception as e:
        logger.error(f"Deep Health Check Failed (Vector DB): {e}")
        health_status["dependencies"]["vector_store"] = "unhealthy"
        health_status["status"] = "degraded"

    if health_status["status"] == "degraded":
        raise HTTPException(status_code=503, detail=health_status)

    return health_status


if __name__ == "__main__":
    logger.info(f"🚀 Starting {settings.PROJECT_NAME} API on port {settings.PORT}...")
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT)
