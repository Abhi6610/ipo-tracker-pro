import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.bootstrap import bootstrap_reference_data
from app.database.session import Base, SessionLocal, engine, get_db
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
import app.models  # noqa: F401 - register all 19 SQLAlchemy models
from app.services.sync_service import get_data_status_summary, sync_provider
from app.services.websocket_manager import ws_manager

settings = get_settings()
configure_logging()
logger = logging.getLogger(__name__)


def _run_scheduled_sync() -> None:
    db = SessionLocal()
    try:
        sync_provider(db, "ipoalerts", force=False)
    finally:
        db.close()


async def _periodic_sync_loop():
    """Background scheduler that refreshes live IPO data at SYNC_INTERVAL_MINUTES."""
    interval_sec = max(300, settings.SYNC_INTERVAL_MINUTES * 60)
    while True:
        await asyncio.sleep(interval_sec)
        try:
            await asyncio.to_thread(_run_scheduled_sync)
        except Exception as exc:
            logger.warning("Scheduled live sync failed: %s", exc)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ws_manager.set_loop(asyncio.get_running_loop())
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        bootstrap_reference_data(db)
        if settings.ENVIRONMENT != "test" and settings.SYNC_ENABLED:
            try:
                log = sync_provider(db, "ipoalerts", force=True)
                logger.info("Startup live sync status=%s records=%s", log.status, log.records_processed)
            except Exception as exc:
                logger.warning("Startup live sync failed (no fake data substituted): %s", exc)
    finally:
        db.close()

    sync_task = None
    if settings.ENVIRONMENT != "test" and settings.SYNC_ENABLED:
        sync_task = asyncio.create_task(_periodic_sync_loop())

    try:
        yield
    finally:
        if sync_task:
            sync_task.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Personalized Indian IPO tracking, multi-Demat application management, "
        "live exchange IPO data sync, GMP/subscription tracking, allotment tracking, and listing-day portfolio P&L API."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


@app.exception_handler(ValueError)
async def value_error_handler(_request, exc: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    ds = get_data_status_summary(db)
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "timezone": settings.TIMEZONE,
        "data_provider_mode": settings.DATA_PROVIDER_MODE,
        "database_dialect": engine.dialect.name,
        "total_ipos": ds["total_ipos"],
        "demo_ipos_remaining": ds["demo_ipos_remaining"],
        "is_preview_feed": ds["is_preview_feed"],
        "last_success_at": ds["last_success_at"],
    }


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
