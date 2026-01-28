"""
ThirdEye Worker Productivity Dashboard - Backend API

FastAPI application for ingesting AI-generated events and computing productivity metrics.
"""

from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
import logging
import traceback

from app.database import get_db, init_db
from app.models import Worker, Workstation, AIEvent
from app.schemas import (
    AIEventCreate, AIEventBatchCreate, AIEventResponse,
    WorkerCreate, WorkerResponse, WorkerMetrics,
    WorkstationCreate, WorkstationResponse, WorkstationMetrics,
    FactoryMetrics, DashboardResponse,
    IngestionResponse, SeedDataResponse
)
from app.services.ingestion import ingest_event, ingest_batch
from app.services.metrics import (
    get_worker_metrics, get_workstation_metrics,
    get_factory_metrics, get_dashboard_data
)
from app.services.seed import seed_database

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="ThirdEye API",
    description="AI-Powered Worker Productivity Dashboard Backend",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Configure CORS - must be added before other middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


# Global exception handler to ensure CORS headers on errors
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}")
    logger.error(traceback.format_exc())
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc), "type": type(exc).__name__},
    )


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    logger.info("Initializing database...")
    init_db()

    # Auto-seed if database is empty
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        worker_count = db.query(Worker).count()
        if worker_count == 0:
            logger.info("Database is empty, seeding with sample data...")
            result = seed_database(db, days=7, clear_existing=False)
            logger.info(f"Seeded: {result.workers_created} workers, "
                       f"{result.workstations_created} workstations, "
                       f"{result.events_created} events")
    finally:
        db.close()


# ============= Root & Health Check =============

@app.get("/")
async def root():
    """Root endpoint - redirect to API docs."""
    return {
        "message": "ThirdEye API",
        "docs": "/api/docs",
        "health": "/api/health"
    }


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


# ============= Event Ingestion =============

@app.post("/api/events", response_model=IngestionResponse)
async def ingest_single_event(
    event: AIEventCreate,
    db: Session = Depends(get_db)
):
    """
    Ingest a single AI event from CCTV system.

    Handles:
    - Duplicate detection via event_id
    - Auto-creation of unknown workers/workstations
    - Confidence score validation
    """
    success, db_event, error = ingest_event(db, event, auto_create_refs=True)

    if not success:
        raise HTTPException(status_code=400, detail=error)

    if error == "duplicate":
        return IngestionResponse(
            success=True,
            message="Event already exists (duplicate)",
            events_processed=0,
            duplicates_detected=1
        )

    return IngestionResponse(
        success=True,
        message="Event ingested successfully",
        events_processed=1,
        duplicates_detected=0
    )


@app.post("/api/events/batch", response_model=IngestionResponse)
async def ingest_event_batch(
    batch: AIEventBatchCreate,
    db: Session = Depends(get_db)
):
    """
    Ingest a batch of AI events.

    Optimized for edge devices sending buffered events after connectivity is restored.
    Each event is processed independently - failures don't affect other events.
    """
    return ingest_batch(db, batch.events, auto_create_refs=True)


@app.get("/api/events", response_model=List[AIEventResponse])
async def list_events(
    worker_id: Optional[str] = None,
    workstation_id: Optional[str] = None,
    event_type: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = Query(default=100, le=1000),
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Query events with optional filters."""
    query = db.query(AIEvent)

    if worker_id:
        query = query.filter(AIEvent.worker_id == worker_id)
    if workstation_id:
        query = query.filter(AIEvent.workstation_id == workstation_id)
    if event_type:
        query = query.filter(AIEvent.event_type == event_type)
    if start_time:
        query = query.filter(AIEvent.timestamp >= start_time)
    if end_time:
        query = query.filter(AIEvent.timestamp <= end_time)

    events = query.order_by(AIEvent.timestamp.desc()).offset(offset).limit(limit).all()
    return events


# ============= Workers =============

@app.get("/api/workers", response_model=List[WorkerResponse])
async def list_workers(db: Session = Depends(get_db)):
    """Get all workers."""
    return db.query(Worker).all()


@app.post("/api/workers", response_model=WorkerResponse)
async def create_worker(
    worker: WorkerCreate,
    db: Session = Depends(get_db)
):
    """Create a new worker."""
    existing = db.query(Worker).filter(Worker.worker_id == worker.worker_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Worker already exists")

    db_worker = Worker(**worker.model_dump())
    db.add(db_worker)
    db.commit()
    db.refresh(db_worker)
    return db_worker


@app.get("/api/workers/{worker_id}", response_model=WorkerResponse)
async def get_worker(worker_id: str, db: Session = Depends(get_db)):
    """Get a specific worker."""
    worker = db.query(Worker).filter(Worker.worker_id == worker_id).first()
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    return worker


@app.get("/api/workers/{worker_id}/metrics", response_model=WorkerMetrics)
async def get_worker_metrics_endpoint(
    worker_id: str,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """Get productivity metrics for a specific worker."""
    worker = db.query(Worker).filter(Worker.worker_id == worker_id).first()
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")

    return get_worker_metrics(db, worker, start_time, end_time)


# ============= Workstations =============

@app.get("/api/workstations", response_model=List[WorkstationResponse])
async def list_workstations(db: Session = Depends(get_db)):
    """Get all workstations."""
    return db.query(Workstation).all()


@app.post("/api/workstations", response_model=WorkstationResponse)
async def create_workstation(
    workstation: WorkstationCreate,
    db: Session = Depends(get_db)
):
    """Create a new workstation."""
    existing = db.query(Workstation).filter(
        Workstation.station_id == workstation.station_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Workstation already exists")

    db_workstation = Workstation(**workstation.model_dump())
    db.add(db_workstation)
    db.commit()
    db.refresh(db_workstation)
    return db_workstation


@app.get("/api/workstations/{station_id}", response_model=WorkstationResponse)
async def get_workstation(station_id: str, db: Session = Depends(get_db)):
    """Get a specific workstation."""
    workstation = db.query(Workstation).filter(
        Workstation.station_id == station_id
    ).first()
    if not workstation:
        raise HTTPException(status_code=404, detail="Workstation not found")
    return workstation


@app.get("/api/workstations/{station_id}/metrics", response_model=WorkstationMetrics)
async def get_workstation_metrics_endpoint(
    station_id: str,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """Get productivity metrics for a specific workstation."""
    workstation = db.query(Workstation).filter(
        Workstation.station_id == station_id
    ).first()
    if not workstation:
        raise HTTPException(status_code=404, detail="Workstation not found")

    return get_workstation_metrics(db, workstation, start_time, end_time)


# ============= Factory Metrics =============

@app.get("/api/metrics/factory", response_model=FactoryMetrics)
async def get_factory_metrics_endpoint(
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """Get factory-wide aggregate metrics."""
    return get_factory_metrics(db, start_time, end_time)


# ============= Dashboard =============

@app.get("/api/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """
    Get complete dashboard data including all metrics.

    Returns:
    - Factory-level summary metrics
    - Per-worker metrics
    - Per-workstation metrics
    """
    return get_dashboard_data(db, start_time, end_time)


# ============= Data Management =============

@app.post("/api/seed", response_model=SeedDataResponse)
async def seed_data(
    days: int = Query(default=7, ge=1, le=30),
    clear_existing: bool = False,
    db: Session = Depends(get_db)
):
    """
    Seed or refresh the database with sample data.

    Args:
        days: Number of days of event history to generate (1-30)
        clear_existing: If True, clear all existing data first

    This endpoint allows evaluators to easily add or refresh dummy data
    without manually editing the database or frontend code.
    """
    try:
        logger.info(f"Seeding database with {days} days of data, clear_existing={clear_existing}")
        result = seed_database(db, days=days, clear_existing=clear_existing)
        logger.info(f"Seeding complete: {result}")
        return result
    except Exception as e:
        logger.error(f"Error seeding database: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Failed to seed database: {str(e)}")


@app.delete("/api/events")
async def clear_events(db: Session = Depends(get_db)):
    """Clear all events from the database."""
    count = db.query(AIEvent).delete()
    db.commit()
    return {"message": f"Deleted {count} events"}


@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get database statistics."""
    return {
        "workers": db.query(Worker).count(),
        "workstations": db.query(Workstation).count(),
        "events": db.query(AIEvent).count(),
        "timestamp": datetime.utcnow().isoformat()
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
