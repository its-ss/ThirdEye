"""
Pydantic schemas for request/response validation.
"""

from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional, List
from enum import Enum


class EventType(str, Enum):
    WORKING = "working"
    IDLE = "idle"
    ABSENT = "absent"
    PRODUCT_COUNT = "product_count"


# ============= Event Schemas =============

class AIEventCreate(BaseModel):
    """Schema for creating a new AI event."""
    timestamp: datetime
    worker_id: str
    workstation_id: str
    event_type: EventType
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    count: int = Field(default=0, ge=0)
    event_id: Optional[str] = None
    model_version: Optional[str] = None
    camera_id: Optional[str] = None

    @field_validator("event_type", mode="before")
    @classmethod
    def normalize_event_type(cls, v):
        if isinstance(v, str):
            return v.lower()
        return v


class AIEventBatchCreate(BaseModel):
    """Schema for batch event ingestion."""
    events: List[AIEventCreate]


class AIEventResponse(BaseModel):
    """Schema for event response."""
    id: int
    event_id: Optional[str]
    timestamp: datetime
    worker_id: str
    workstation_id: str
    event_type: str
    confidence: float
    count: int
    model_version: Optional[str]
    camera_id: Optional[str]
    processed_at: datetime
    is_duplicate: bool

    class Config:
        from_attributes = True


# ============= Worker Schemas =============

class WorkerBase(BaseModel):
    """Base schema for worker."""
    worker_id: str
    name: str
    department: Optional[str] = None


class WorkerCreate(WorkerBase):
    """Schema for creating a worker."""
    pass


class WorkerResponse(WorkerBase):
    """Schema for worker response."""
    created_at: datetime

    class Config:
        from_attributes = True


class WorkerMetrics(BaseModel):
    """Metrics for a single worker."""
    worker_id: str
    worker_name: str
    total_active_time_minutes: float
    total_idle_time_minutes: float
    total_absent_time_minutes: float
    utilization_percentage: float
    total_units_produced: int
    units_per_hour: float
    current_status: Optional[str] = None
    current_workstation: Optional[str] = None


# ============= Workstation Schemas =============

class WorkstationBase(BaseModel):
    """Base schema for workstation."""
    station_id: str
    name: str
    station_type: Optional[str] = None
    location: Optional[str] = None


class WorkstationCreate(WorkstationBase):
    """Schema for creating a workstation."""
    pass


class WorkstationResponse(WorkstationBase):
    """Schema for workstation response."""
    created_at: datetime

    class Config:
        from_attributes = True


class WorkstationMetrics(BaseModel):
    """Metrics for a single workstation."""
    station_id: str
    station_name: str
    station_type: Optional[str]
    occupancy_time_minutes: float
    idle_time_minutes: float
    utilization_percentage: float
    total_units_produced: int
    throughput_rate: float  # units per hour
    current_worker: Optional[str] = None
    current_status: Optional[str] = None


# ============= Factory Metrics Schemas =============

class FactoryMetrics(BaseModel):
    """Factory-wide aggregate metrics."""
    total_productive_time_minutes: float
    total_idle_time_minutes: float
    total_production_count: int
    average_production_rate: float  # units per hour across all workers
    average_worker_utilization: float  # percentage
    average_workstation_utilization: float  # percentage
    total_workers: int
    total_workstations: int
    active_workers: int
    active_workstations: int


# ============= Dashboard Response =============

class DashboardResponse(BaseModel):
    """Complete dashboard data response."""
    factory_metrics: FactoryMetrics
    worker_metrics: List[WorkerMetrics]
    workstation_metrics: List[WorkstationMetrics]
    last_updated: datetime


# ============= API Response Wrappers =============

class IngestionResponse(BaseModel):
    """Response for event ingestion."""
    success: bool
    message: str
    events_processed: int
    duplicates_detected: int
    errors: List[str] = []


class SeedDataResponse(BaseModel):
    """Response for seed data endpoint."""
    success: bool
    message: str
    workers_created: int
    workstations_created: int
    events_created: int


# ============= Filter/Query Schemas =============

class MetricsFilter(BaseModel):
    """Filter parameters for metrics queries."""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    worker_ids: Optional[List[str]] = None
    workstation_ids: Optional[List[str]] = None
    min_confidence: float = 0.0
