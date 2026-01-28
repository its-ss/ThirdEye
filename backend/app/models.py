"""
SQLAlchemy models for ThirdEye Worker Productivity Dashboard.

Schema Design:
- Workers: Factory workers with unique IDs
- Workstations: Physical workstations in the factory
- AIEvents: Computer vision events from CCTV cameras
"""

from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Index, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Worker(Base):
    """
    Represents a factory worker.

    Attributes:
        worker_id: Unique identifier (e.g., 'W1', 'W2')
        name: Full name of the worker
        department: Optional department assignment
        created_at: Timestamp when record was created
    """
    __tablename__ = "workers"

    worker_id = Column(String(50), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    department = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to events
    events = relationship("AIEvent", back_populates="worker")


class Workstation(Base):
    """
    Represents a physical workstation in the factory.

    Attributes:
        station_id: Unique identifier (e.g., 'S1', 'S2')
        name: Descriptive name
        station_type: Type of workstation (e.g., 'Assembly', 'Quality Control')
        location: Physical location in the factory
        created_at: Timestamp when record was created
    """
    __tablename__ = "workstations"

    station_id = Column(String(50), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    station_type = Column(String(100), nullable=True)
    location = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to events
    events = relationship("AIEvent", back_populates="workstation")


class AIEvent(Base):
    """
    Represents an AI-generated event from CCTV computer vision system.

    Event Types:
    - 'working': Worker is actively working at the station
    - 'idle': Worker is present but not actively working
    - 'absent': Worker is not at the station
    - 'product_count': A production event with count of units produced

    Attributes:
        id: Auto-generated primary key
        event_id: Unique event identifier for deduplication
        timestamp: When the event occurred (from CV system)
        worker_id: Foreign key to worker
        workstation_id: Foreign key to workstation
        event_type: Type of event (working, idle, absent, product_count)
        confidence: CV model confidence score (0-1)
        count: Number of units for product_count events
        model_version: Version of the CV model that generated this event
        camera_id: ID of the camera that captured this event
        processed_at: When the backend received/processed this event
    """
    __tablename__ = "ai_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(100), unique=True, index=True, nullable=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    worker_id = Column(String(50), ForeignKey("workers.worker_id"), nullable=False, index=True)
    workstation_id = Column(String(50), ForeignKey("workstations.station_id"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False, index=True)
    confidence = Column(Float, default=1.0)
    count = Column(Integer, default=0)
    model_version = Column(String(50), nullable=True)
    camera_id = Column(String(50), nullable=True)
    processed_at = Column(DateTime, default=datetime.utcnow)
    is_duplicate = Column(Boolean, default=False)

    # Relationships
    worker = relationship("Worker", back_populates="events")
    workstation = relationship("Workstation", back_populates="events")

    # Composite indexes for common query patterns
    __table_args__ = (
        Index("idx_worker_timestamp", "worker_id", "timestamp"),
        Index("idx_workstation_timestamp", "workstation_id", "timestamp"),
        Index("idx_event_type_timestamp", "event_type", "timestamp"),
    )
