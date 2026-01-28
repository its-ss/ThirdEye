"""
Metrics computation service for ThirdEye Worker Productivity Dashboard.

ASSUMPTIONS FOR TIME CALCULATIONS:
1. Events are point-in-time observations from the CV system
2. Time between consecutive events represents the duration of the first event's state
3. If no subsequent event exists, we assume the state continues until now (capped at 8 hours)
4. Standard shift duration is 8 hours (480 minutes)
5. Events with confidence < 0.5 are excluded from metrics by default
6. product_count events are instantaneous and don't affect time calculations

PRODUCTION EVENT AGGREGATION:
- product_count events include a 'count' field indicating units produced
- These are aggregated per worker/workstation
- Production rate = total_units / total_active_time_hours
"""

from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
from app.models import AIEvent, Worker, Workstation
from app.schemas import (
    WorkerMetrics, WorkstationMetrics, FactoryMetrics,
    DashboardResponse, MetricsFilter
)


# Constants
DEFAULT_EVENT_DURATION_MINUTES = 5  # Default duration if only one event
MAX_EVENT_DURATION_MINUTES = 480  # 8 hour cap
MIN_CONFIDENCE = 0.5


def calculate_time_metrics(
    events: List[AIEvent],
    end_time: datetime
) -> Dict[str, float]:
    """
    Calculate time spent in each state from a list of events.

    The algorithm:
    1. Sort events by timestamp
    2. For each event, calculate duration until next event (or end_time)
    3. Aggregate time by event_type

    Returns dict with minutes for: working, idle, absent
    """
    if not events:
        return {"working": 0, "idle": 0, "absent": 0}

    # Sort by timestamp
    sorted_events = sorted(events, key=lambda e: e.timestamp)

    time_by_type = {"working": 0.0, "idle": 0.0, "absent": 0.0}

    for i, event in enumerate(sorted_events):
        # Skip product_count as it's instantaneous
        if event.event_type == "product_count":
            continue

        # Skip low confidence events
        if event.confidence < MIN_CONFIDENCE:
            continue

        # Calculate duration until next non-product_count event or end_time
        next_timestamp = end_time
        for j in range(i + 1, len(sorted_events)):
            if sorted_events[j].event_type != "product_count":
                next_timestamp = sorted_events[j].timestamp
                break

        duration_minutes = (next_timestamp - event.timestamp).total_seconds() / 60

        # Cap duration at MAX_EVENT_DURATION_MINUTES
        duration_minutes = min(duration_minutes, MAX_EVENT_DURATION_MINUTES)

        # Ensure non-negative
        duration_minutes = max(0, duration_minutes)

        if event.event_type in time_by_type:
            time_by_type[event.event_type] += duration_minutes

    return time_by_type


def get_worker_metrics(
    db: Session,
    worker: Worker,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    min_confidence: float = MIN_CONFIDENCE
) -> WorkerMetrics:
    """
    Compute productivity metrics for a single worker.
    """
    if end_time is None:
        end_time = datetime.utcnow()
    if start_time is None:
        start_time = end_time - timedelta(days=7)

    # Query events for this worker
    query = db.query(AIEvent).filter(
        AIEvent.worker_id == worker.worker_id,
        AIEvent.timestamp >= start_time,
        AIEvent.timestamp <= end_time,
        AIEvent.confidence >= min_confidence,
        AIEvent.is_duplicate == False
    )

    events = query.all()

    # Calculate time metrics
    time_metrics = calculate_time_metrics(events, end_time)

    # Calculate production metrics
    production_events = [e for e in events if e.event_type == "product_count"]
    total_units = sum(e.count for e in production_events)

    # Calculate utilization
    total_tracked_time = (
        time_metrics["working"] +
        time_metrics["idle"] +
        time_metrics["absent"]
    )

    utilization = 0.0
    if total_tracked_time > 0:
        utilization = (time_metrics["working"] / total_tracked_time) * 100

    # Units per hour
    active_hours = time_metrics["working"] / 60
    units_per_hour = total_units / active_hours if active_hours > 0 else 0

    # Get current status (most recent event)
    latest_event = db.query(AIEvent).filter(
        AIEvent.worker_id == worker.worker_id,
        AIEvent.event_type.in_(["working", "idle", "absent"])
    ).order_by(AIEvent.timestamp.desc()).first()

    current_status = latest_event.event_type if latest_event else None
    current_workstation = latest_event.workstation_id if latest_event else None

    return WorkerMetrics(
        worker_id=worker.worker_id,
        worker_name=worker.name,
        total_active_time_minutes=round(time_metrics["working"], 2),
        total_idle_time_minutes=round(time_metrics["idle"], 2),
        total_absent_time_minutes=round(time_metrics["absent"], 2),
        utilization_percentage=round(utilization, 2),
        total_units_produced=total_units,
        units_per_hour=round(units_per_hour, 2),
        current_status=current_status,
        current_workstation=current_workstation
    )


def get_workstation_metrics(
    db: Session,
    workstation: Workstation,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    min_confidence: float = MIN_CONFIDENCE
) -> WorkstationMetrics:
    """
    Compute productivity metrics for a single workstation.
    """
    if end_time is None:
        end_time = datetime.utcnow()
    if start_time is None:
        start_time = end_time - timedelta(days=7)

    # Query events for this workstation
    query = db.query(AIEvent).filter(
        AIEvent.workstation_id == workstation.station_id,
        AIEvent.timestamp >= start_time,
        AIEvent.timestamp <= end_time,
        AIEvent.confidence >= min_confidence,
        AIEvent.is_duplicate == False
    )

    events = query.all()

    # Calculate time metrics
    time_metrics = calculate_time_metrics(events, end_time)

    # Occupancy = working + idle (someone is at the station)
    occupancy_time = time_metrics["working"] + time_metrics["idle"]
    idle_time = time_metrics["idle"]

    # Calculate production metrics
    production_events = [e for e in events if e.event_type == "product_count"]
    total_units = sum(e.count for e in production_events)

    # Calculate utilization (working time / total tracked time)
    total_tracked_time = (
        time_metrics["working"] +
        time_metrics["idle"] +
        time_metrics["absent"]
    )

    utilization = 0.0
    if total_tracked_time > 0:
        utilization = (time_metrics["working"] / total_tracked_time) * 100

    # Throughput rate (units per hour of occupancy)
    occupancy_hours = occupancy_time / 60
    throughput_rate = total_units / occupancy_hours if occupancy_hours > 0 else 0

    # Get current status
    latest_event = db.query(AIEvent).filter(
        AIEvent.workstation_id == workstation.station_id,
        AIEvent.event_type.in_(["working", "idle", "absent"])
    ).order_by(AIEvent.timestamp.desc()).first()

    current_status = latest_event.event_type if latest_event else None
    current_worker = None
    if latest_event and latest_event.event_type != "absent":
        worker = db.query(Worker).filter(
            Worker.worker_id == latest_event.worker_id
        ).first()
        current_worker = worker.name if worker else latest_event.worker_id

    return WorkstationMetrics(
        station_id=workstation.station_id,
        station_name=workstation.name,
        station_type=workstation.station_type,
        occupancy_time_minutes=round(occupancy_time, 2),
        idle_time_minutes=round(idle_time, 2),
        utilization_percentage=round(utilization, 2),
        total_units_produced=total_units,
        throughput_rate=round(throughput_rate, 2),
        current_worker=current_worker,
        current_status=current_status
    )


def get_factory_metrics(
    db: Session,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    min_confidence: float = MIN_CONFIDENCE
) -> FactoryMetrics:
    """
    Compute factory-wide aggregate metrics.
    """
    if end_time is None:
        end_time = datetime.utcnow()
    if start_time is None:
        start_time = end_time - timedelta(days=7)

    # Get all workers and workstations
    workers = db.query(Worker).all()
    workstations = db.query(Workstation).all()

    # Calculate metrics for each worker
    worker_metrics_list = [
        get_worker_metrics(db, w, start_time, end_time, min_confidence)
        for w in workers
    ]

    # Calculate metrics for each workstation
    workstation_metrics_list = [
        get_workstation_metrics(db, ws, start_time, end_time, min_confidence)
        for ws in workstations
    ]

    # Aggregate factory metrics
    total_productive_time = sum(wm.total_active_time_minutes for wm in worker_metrics_list)
    total_idle_time = sum(wm.total_idle_time_minutes for wm in worker_metrics_list)
    total_production = sum(wm.total_units_produced for wm in worker_metrics_list)

    # Average production rate
    total_active_hours = total_productive_time / 60
    avg_production_rate = total_production / total_active_hours if total_active_hours > 0 else 0

    # Average utilizations
    worker_utils = [wm.utilization_percentage for wm in worker_metrics_list if wm.utilization_percentage > 0]
    avg_worker_util = sum(worker_utils) / len(worker_utils) if worker_utils else 0

    ws_utils = [wsm.utilization_percentage for wsm in workstation_metrics_list if wsm.utilization_percentage > 0]
    avg_ws_util = sum(ws_utils) / len(ws_utils) if ws_utils else 0

    # Count active workers/workstations (had events in time period)
    active_workers = len([wm for wm in worker_metrics_list if wm.total_active_time_minutes > 0 or wm.total_idle_time_minutes > 0])
    active_workstations = len([wsm for wsm in workstation_metrics_list if wsm.occupancy_time_minutes > 0])

    return FactoryMetrics(
        total_productive_time_minutes=round(total_productive_time, 2),
        total_idle_time_minutes=round(total_idle_time, 2),
        total_production_count=total_production,
        average_production_rate=round(avg_production_rate, 2),
        average_worker_utilization=round(avg_worker_util, 2),
        average_workstation_utilization=round(avg_ws_util, 2),
        total_workers=len(workers),
        total_workstations=len(workstations),
        active_workers=active_workers,
        active_workstations=active_workstations
    )


def get_dashboard_data(
    db: Session,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    min_confidence: float = MIN_CONFIDENCE
) -> DashboardResponse:
    """
    Get complete dashboard data including all metrics.
    """
    if end_time is None:
        end_time = datetime.utcnow()
    if start_time is None:
        # Default to 7 days to capture seeded shift data
        start_time = end_time - timedelta(days=7)

    workers = db.query(Worker).all()
    workstations = db.query(Workstation).all()

    worker_metrics = [
        get_worker_metrics(db, w, start_time, end_time, min_confidence)
        for w in workers
    ]

    workstation_metrics = [
        get_workstation_metrics(db, ws, start_time, end_time, min_confidence)
        for ws in workstations
    ]

    factory_metrics = get_factory_metrics(db, start_time, end_time, min_confidence)

    return DashboardResponse(
        factory_metrics=factory_metrics,
        worker_metrics=worker_metrics,
        workstation_metrics=workstation_metrics,
        last_updated=datetime.utcnow()
    )
