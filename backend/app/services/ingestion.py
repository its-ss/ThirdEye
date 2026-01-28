"""
Event ingestion service for ThirdEye Worker Productivity Dashboard.

HANDLING EDGE CASES:

1. DUPLICATE EVENTS:
   - Events can have an optional event_id field for idempotency
   - If event_id is provided, we check for existing events with same ID
   - If duplicate found, we mark it and skip processing
   - For events without event_id, we use a hash of (timestamp, worker_id, workstation_id, event_type)

2. OUT-OF-ORDER TIMESTAMPS:
   - Events may arrive out of order due to network delays
   - We store all events with their original timestamps
   - Metrics computation sorts events by timestamp, not arrival order
   - We do NOT reject out-of-order events

3. INTERMITTENT CONNECTIVITY:
   - Edge devices may buffer events during disconnection
   - Batch ingestion API allows sending multiple events at once
   - Idempotent processing ensures retries don't create duplicates

4. VALIDATION:
   - Worker and workstation IDs are validated against existing records
   - Invalid references can be auto-created or rejected based on config
   - Confidence scores are clamped to [0, 1]
"""

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from typing import List, Tuple, Optional
import hashlib
from app.models import AIEvent, Worker, Workstation
from app.schemas import AIEventCreate, IngestionResponse


def generate_event_hash(event: AIEventCreate) -> str:
    """
    Generate a unique hash for an event based on its key fields.
    Used for duplicate detection when event_id is not provided.
    """
    data = f"{event.timestamp.isoformat()}|{event.worker_id}|{event.workstation_id}|{event.event_type}|{event.count}"
    return hashlib.sha256(data.encode()).hexdigest()[:32]


def check_duplicate(db: Session, event_id: str) -> bool:
    """Check if an event with this ID already exists."""
    existing = db.query(AIEvent).filter(AIEvent.event_id == event_id).first()
    return existing is not None


def validate_references(
    db: Session,
    worker_id: str,
    workstation_id: str,
    auto_create: bool = False
) -> Tuple[bool, Optional[str]]:
    """
    Validate that worker and workstation exist.

    Args:
        db: Database session
        worker_id: Worker ID to validate
        workstation_id: Workstation ID to validate
        auto_create: If True, create missing records

    Returns:
        Tuple of (is_valid, error_message)
    """
    worker = db.query(Worker).filter(Worker.worker_id == worker_id).first()
    workstation = db.query(Workstation).filter(
        Workstation.station_id == workstation_id
    ).first()

    if not worker:
        if auto_create:
            worker = Worker(
                worker_id=worker_id,
                name=f"Worker {worker_id}",
            )
            db.add(worker)
        else:
            return False, f"Worker {worker_id} not found"

    if not workstation:
        if auto_create:
            workstation = Workstation(
                station_id=workstation_id,
                name=f"Workstation {workstation_id}",
            )
            db.add(workstation)
        else:
            return False, f"Workstation {workstation_id} not found"

    return True, None


def ingest_event(
    db: Session,
    event: AIEventCreate,
    auto_create_refs: bool = True
) -> Tuple[bool, Optional[AIEvent], Optional[str]]:
    """
    Ingest a single event into the database.

    Args:
        db: Database session
        event: Event to ingest
        auto_create_refs: Auto-create missing workers/workstations

    Returns:
        Tuple of (success, event_record, error_message)
    """
    # Generate or use provided event_id
    event_id = event.event_id or generate_event_hash(event)

    # Check for duplicates
    if check_duplicate(db, event_id):
        return True, None, "duplicate"

    # Validate references
    is_valid, error = validate_references(
        db, event.worker_id, event.workstation_id, auto_create_refs
    )
    if not is_valid:
        return False, None, error

    # Clamp confidence to [0, 1]
    confidence = max(0.0, min(1.0, event.confidence))

    # Create event record
    db_event = AIEvent(
        event_id=event_id,
        timestamp=event.timestamp,
        worker_id=event.worker_id,
        workstation_id=event.workstation_id,
        event_type=event.event_type.value,
        confidence=confidence,
        count=event.count if event.event_type.value == "product_count" else 0,
        model_version=event.model_version,
        camera_id=event.camera_id,
        processed_at=datetime.utcnow(),
        is_duplicate=False
    )

    try:
        db.add(db_event)
        db.commit()
        db.refresh(db_event)
        return True, db_event, None
    except IntegrityError as e:
        db.rollback()
        # Handle race condition on duplicate
        if "UNIQUE constraint" in str(e) or "duplicate key" in str(e).lower():
            return True, None, "duplicate"
        return False, None, str(e)


def ingest_batch(
    db: Session,
    events: List[AIEventCreate],
    auto_create_refs: bool = True
) -> IngestionResponse:
    """
    Ingest a batch of events.

    Processes all events, tracking successes, duplicates, and errors.
    """
    processed = 0
    duplicates = 0
    errors = []

    for event in events:
        success, _, error = ingest_event(db, event, auto_create_refs)
        if success:
            if error == "duplicate":
                duplicates += 1
            else:
                processed += 1
        else:
            errors.append(f"Event at {event.timestamp}: {error}")

    return IngestionResponse(
        success=len(errors) == 0,
        message=f"Processed {processed} events, {duplicates} duplicates skipped",
        events_processed=processed,
        duplicates_detected=duplicates,
        errors=errors
    )
