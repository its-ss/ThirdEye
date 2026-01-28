"""
Seed data generation for ThirdEye Worker Productivity Dashboard.

Generates realistic dummy data for 6 workers and 6 workstations.
"""

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta
import random
import uuid
from typing import List
from app.models import Worker, Workstation, AIEvent
from app.schemas import SeedDataResponse


# Sample worker data
WORKERS = [
    {"worker_id": "W1", "name": "Alice Johnson", "department": "Assembly"},
    {"worker_id": "W2", "name": "Bob Smith", "department": "Assembly"},
    {"worker_id": "W3", "name": "Carol Davis", "department": "Quality Control"},
    {"worker_id": "W4", "name": "David Wilson", "department": "Packaging"},
    {"worker_id": "W5", "name": "Eva Martinez", "department": "Assembly"},
    {"worker_id": "W6", "name": "Frank Brown", "department": "Quality Control"},
]

# Sample workstation data
WORKSTATIONS = [
    {"station_id": "S1", "name": "Assembly Line A", "station_type": "Assembly", "location": "Floor 1, Zone A"},
    {"station_id": "S2", "name": "Assembly Line B", "station_type": "Assembly", "location": "Floor 1, Zone B"},
    {"station_id": "S3", "name": "Quality Check 1", "station_type": "Quality Control", "location": "Floor 1, Zone C"},
    {"station_id": "S4", "name": "Quality Check 2", "station_type": "Quality Control", "location": "Floor 1, Zone D"},
    {"station_id": "S5", "name": "Packaging Station 1", "station_type": "Packaging", "location": "Floor 2, Zone A"},
    {"station_id": "S6", "name": "Packaging Station 2", "station_type": "Packaging", "location": "Floor 2, Zone B"},
]

# Worker-workstation assignments (primary workstation for each worker)
WORKER_ASSIGNMENTS = {
    "W1": "S1",
    "W2": "S2",
    "W3": "S3",
    "W4": "S5",
    "W5": "S1",  # Shares with W1
    "W6": "S4",
}


def create_workers(db: Session) -> List[Worker]:
    """Create sample workers."""
    workers = []
    for w_data in WORKERS:
        # Check if worker exists
        existing = db.query(Worker).filter(Worker.worker_id == w_data["worker_id"]).first()
        if existing:
            workers.append(existing)
            continue

        worker = Worker(**w_data)
        db.add(worker)
        workers.append(worker)
    db.commit()
    return workers


def create_workstations(db: Session) -> List[Workstation]:
    """Create sample workstations."""
    workstations = []
    for ws_data in WORKSTATIONS:
        # Check if workstation exists
        existing = db.query(Workstation).filter(
            Workstation.station_id == ws_data["station_id"]
        ).first()
        if existing:
            workstations.append(existing)
            continue

        workstation = Workstation(**ws_data)
        db.add(workstation)
        workstations.append(workstation)
    db.commit()
    return workstations


def generate_events_for_shift(
    worker_id: str,
    workstation_id: str,
    shift_start: datetime,
    shift_duration_hours: int = 8
) -> List[dict]:
    """
    Generate realistic event patterns for a worker's shift.

    Simulates a typical workday:
    - Arrival and start working
    - Periods of work interspersed with short breaks (idle)
    - Occasional absence (bathroom, etc.)
    - Production counts during working periods
    """
    events = []
    current_time = shift_start
    shift_end = shift_start + timedelta(hours=shift_duration_hours)

    # Event ID counter for this worker/shift
    event_counter = 0

    # State machine: start with arrival
    states = ["working", "idle", "absent"]
    current_state = "working"

    while current_time < shift_end:
        event_counter += 1
        event_id = f"{worker_id}_{shift_start.strftime('%Y%m%d')}_{event_counter:04d}"

        # Generate event
        confidence = random.uniform(0.85, 0.99)
        events.append({
            "event_id": event_id,
            "timestamp": current_time,
            "worker_id": worker_id,
            "workstation_id": workstation_id,
            "event_type": current_state,
            "confidence": confidence,
            "count": 0,
            "model_version": "v2.1.0",
            "camera_id": f"CAM_{workstation_id}",
        })

        # Generate production counts during working periods
        if current_state == "working":
            # Random chance to produce units
            if random.random() < 0.4:
                event_counter += 1
                prod_event_id = f"{worker_id}_{shift_start.strftime('%Y%m%d')}_{event_counter:04d}"
                units = random.randint(1, 5)
                events.append({
                    "event_id": prod_event_id,
                    "timestamp": current_time + timedelta(seconds=random.randint(30, 120)),
                    "worker_id": worker_id,
                    "workstation_id": workstation_id,
                    "event_type": "product_count",
                    "confidence": 0.95,
                    "count": units,
                    "model_version": "v2.1.0",
                    "camera_id": f"CAM_{workstation_id}",
                })

        # Advance time based on current state
        if current_state == "working":
            # Work for 15-45 minutes
            minutes = random.randint(15, 45)
        elif current_state == "idle":
            # Idle for 2-10 minutes
            minutes = random.randint(2, 10)
        else:  # absent
            # Absent for 5-15 minutes
            minutes = random.randint(5, 15)

        current_time += timedelta(minutes=minutes)

        # Transition to next state
        if current_state == "working":
            # 70% chance to keep working, 20% idle, 10% absent
            next_state = random.choices(
                ["working", "idle", "absent"],
                weights=[0.7, 0.2, 0.1]
            )[0]
        elif current_state == "idle":
            # 80% chance to go back to working, 15% stay idle, 5% absent
            next_state = random.choices(
                ["working", "idle", "absent"],
                weights=[0.8, 0.15, 0.05]
            )[0]
        else:  # absent
            # Always return to working after absence
            next_state = "working"

        current_state = next_state

    return events


def generate_events(
    db: Session,
    days: int = 7,
    clear_existing: bool = False
) -> int:
    """
    Generate events for all workers over multiple days.

    Args:
        db: Database session
        days: Number of days of history to generate
        clear_existing: If True, clear existing events first

    Returns:
        Number of events created
    """
    if clear_existing:
        db.query(AIEvent).delete()
        db.commit()

    events_created = 0
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    current_date = start_date
    while current_date < end_date:
        # Simulate one shift per day (8am - 4pm)
        shift_start = current_date.replace(hour=8, minute=0, second=0, microsecond=0)

        for worker_id, workstation_id in WORKER_ASSIGNMENTS.items():
            # Generate events for this worker's shift
            events = generate_events_for_shift(
                worker_id=worker_id,
                workstation_id=workstation_id,
                shift_start=shift_start,
                shift_duration_hours=8
            )

            # Insert events with unique IDs
            for event_data in events:
                # Generate unique event_id using UUID to avoid conflicts
                unique_event_id = f"{event_data['event_id']}_{uuid.uuid4().hex[:8]}"
                db_event = AIEvent(
                    event_id=unique_event_id,
                    timestamp=event_data["timestamp"],
                    worker_id=event_data["worker_id"],
                    workstation_id=event_data["workstation_id"],
                    event_type=event_data["event_type"],
                    confidence=event_data["confidence"],
                    count=event_data["count"],
                    model_version=event_data["model_version"],
                    camera_id=event_data["camera_id"],
                    processed_at=datetime.utcnow(),
                    is_duplicate=False
                )
                db.add(db_event)
                events_created += 1

        current_date += timedelta(days=1)

    db.commit()
    return events_created


def seed_database(db: Session, days: int = 7, clear_existing: bool = False) -> SeedDataResponse:
    """
    Seed the database with sample data.

    Args:
        db: Database session
        days: Number of days of event history to generate
        clear_existing: If True, clear all existing data first

    Returns:
        SeedDataResponse with creation counts
    """
    if clear_existing:
        db.query(AIEvent).delete()
        db.query(Worker).delete()
        db.query(Workstation).delete()
        db.commit()

    # Create workers and workstations
    workers = create_workers(db)
    workstations = create_workstations(db)

    # Generate events
    events_count = generate_events(db, days=days, clear_existing=False)

    return SeedDataResponse(
        success=True,
        message=f"Database seeded successfully with {days} days of event data",
        workers_created=len([w for w in workers if w]),
        workstations_created=len([ws for ws in workstations if ws]),
        events_created=events_count
    )
