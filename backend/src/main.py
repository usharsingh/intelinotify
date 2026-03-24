"""
Main FastAPI application entry point.
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import time
from contextlib import asynccontextmanager

from .config.settings import get_settings
from .database import init_db, check_db_connection
from .api import websites, snapshots, notifications, config, ml, websocket, auth
from .api import notification_settings
from .core.scheduler import Scheduler
from .core.monitoring_pipeline import MonitoringPipeline
from .database import get_db_context

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()

# Global scheduler instance
scheduler: Scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting IntelliNotify application...")
    
    # Initialize database
    try:
        init_db()
        if check_db_connection():
            logger.info("Database connection successful")
        else:
            logger.error("Database connection failed")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")

    # Initialize and train ML classifier if needed
    try:
        with get_db_context() as db:
            pipeline = MonitoringPipeline(db)
            pipeline.train_classifier_if_needed()
    except Exception as e:
        logger.error(f"ML classifier initialization failed: {e}")
    
    # Start scheduler
    global scheduler
    scheduler = Scheduler(max_workers=5)
    websites.set_scheduler(scheduler)
    scheduler.start()
    logger.info("Scheduler started")
    
    # Load existing websites into scheduler
    try:
        with get_db_context() as db:
            from .models.website import MonitoredWebsite
            from datetime import timedelta
            
            active_websites = db.query(MonitoredWebsite).filter(
                MonitoredWebsite.is_active == True,
                MonitoredWebsite.user_id != None,
            ).all()
            
            def monitoring_callback(url: str):
                """Callback function for monitoring tasks."""
                import asyncio
                try:
                    with get_db_context() as session:
                        pipeline = MonitoringPipeline(session)
                        had_changes = pipeline.execute_monitoring(url)
                        # Broadcast real-time update via WebSocket
                        if had_changes:
                            try:
                                loop = asyncio.new_event_loop()
                                loop.run_until_complete(
                                    websocket.manager.broadcast("new_change", {"url": url})
                                )
                                loop.close()
                            except Exception as ws_err:
                                logger.debug(f"WebSocket broadcast skipped: {ws_err}")
                except Exception as e:
                    logger.error(f"Error in monitoring callback for {url}: {e}", exc_info=True)
                    raise
            
            for website in active_websites:
                scheduler.add_monitoring_task(
                    url=website.url,
                    interval=timedelta(seconds=website.monitoring_interval),
                    callback=monitoring_callback,
                    task_id=f"website_{website.id}"
                )
            
            logger.info(f"Loaded {len(active_websites)} websites into scheduler")
    except Exception as e:
        logger.error(f"Failed to load websites into scheduler: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down IntelliNotify application...")
    if scheduler:
        scheduler.stop()
        logger.info("Scheduler stopped")


# Create FastAPI app
app = FastAPI(
    title="IntelliNotify API",
    description="Automated website monitoring with ML-based change classification",
    version="1.0.0",
    lifespan=lifespan
)

# ── Middleware ──────────────────────────────────────────────────────────────

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log every request with timing."""
    start = time.time()
    response = await call_next(request)
    duration = (time.time() - start) * 1000
    logger.info(f"{request.method} {request.url.path} → {response.status_code} ({duration:.1f}ms)")
    return response

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Return consistent JSON for any unhandled exception."""
    logger.error(f"Unhandled error on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred.", "path": str(request.url.path)}
    )

# Configure CORS
origins = settings.CORS_ORIGINS.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ─────────────────────────────────────────────────────────────────
app.include_router(websocket.router)
app.include_router(auth.router)
app.include_router(websites.router)
app.include_router(snapshots.router)
app.include_router(notifications.router)
app.include_router(notification_settings.router)
app.include_router(config.router)
app.include_router(ml.router)


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "name": "IntelliNotify API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    db_healthy = check_db_connection()
    
    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected",
        "scheduler": "running" if scheduler and scheduler.running else "stopped"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD
    )
