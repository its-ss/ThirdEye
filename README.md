# ThirdEye - AI-Powered Worker Productivity Dashboard

A full-stack web application that ingests AI-generated events from CCTV computer vision systems and displays real-time productivity metrics for factory workers and workstations.

## Live Demo
 
| Resource | URL |
|----------|-----|
| **Dashboard** | https://thirdeye-1-td0i.onrender.com |
| **Backend API** | https://thirdeye-8nyl.onrender.com |
| **API Documentation (Swagger)** | https://thirdeye-8nyl.onrender.com/api/docs |
| **Health Check** | https://thirdeye-8nyl.onrender.com/api/health |
| **GitHub Repository** | https://github.com/its-ss/ThirdEye |
 
### Key API Endpoints
 
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard` | GET | Get all dashboard metrics |
| `/api/seed?days=7` | POST | Seed database with dummy data |
| `/api/seed?days=7&clear_existing=true` | POST | Clear and reseed database |
| `/api/events` | POST | Ingest single AI event |
| `/api/events/batch` | POST | Ingest batch of events |
| `/api/events` | GET | List events with filters |
| `/api/events` | DELETE | Clear all events |
| `/api/workers` | GET | List all workers |
| `/api/workers/{id}/metrics` | GET | Get worker metrics |
| `/api/workstations` | GET | List all workstations |
| `/api/workstations/{id}/metrics` | GET | Get workstation metrics |
| `/api/metrics/factory` | GET | Get factory-wide metrics |
| `/api/stats` | GET | Get database statistics |
 
---

## Quick Start

### Using Docker (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd ThirdEye

# Build and run with Docker Compose
docker-compose up --build

# Access the dashboard at http://localhost:3000
# API docs available at http://localhost:8000/api/docs
```

### Local Development

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Deploy to Render

The application includes a `render.yaml` Blueprint for one-click deployment:

1. Fork this repository to your GitHub account
2. Go to [Render Dashboard](https://dashboard.render.com/)
3. Click "New" → "Blueprint"
4. Connect your GitHub and select the forked repository
5. Render will automatically detect `render.yaml` and create both services

**Manual Setup (Alternative):**

**Backend (Web Service):**
- Runtime: Python 3
- Root Directory: `backend`
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Add a Disk: Mount path `/app/data`, size 1GB

**Frontend (Static Site):**
- Root Directory: `frontend`
- Build Command: `npm install && npm run build`
- Publish Directory: `dist`
- Add Environment Variable: `VITE_API_URL` = your backend URL (e.g., `https://thirdeye-api.onrender.com`)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           EDGE LAYER                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ Camera 1 │  │ Camera 2 │  │ Camera 3 │  │ Camera 4 │  │ Camera N │   │
│  │  + CV    │  │  + CV    │  │  + CV    │  │  + CV    │  │  + CV    │   │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘   │
│       │             │             │             │             │          │
│       └─────────────┴─────────────┴─────────────┴─────────────┘          │
│                                   │                                       │
│                         ┌─────────▼─────────┐                            │
│                         │   Edge Gateway    │                            │
│                         │  (Event Buffer)   │                            │
│                         └─────────┬─────────┘                            │
└───────────────────────────────────┼─────────────────────────────────────┘
                                    │ HTTPS/JSON
                                    │ (Batch Events)
┌───────────────────────────────────┼─────────────────────────────────────┐
│                           BACKEND LAYER                                  │
│                         ┌─────────▼─────────┐                            │
│                         │   FastAPI Server  │                            │
│                         │  /api/events      │                            │
│                         │  /api/dashboard   │                            │
│                         └─────────┬─────────┘                            │
│                                   │                                       │
│                    ┌──────────────┼──────────────┐                       │
│                    │              │              │                        │
│              ┌─────▼────┐  ┌──────▼─────┐  ┌────▼─────┐                  │
│              │ Ingestion│  │  Metrics   │  │   Seed   │                  │
│              │ Service  │  │  Service   │  │  Service │                  │
│              └─────┬────┘  └──────┬─────┘  └────┬─────┘                  │
│                    │              │              │                        │
│                    └──────────────┼──────────────┘                       │
│                                   │                                       │
│                         ┌─────────▼─────────┐                            │
│                         │   SQLite / DB     │                            │
│                         │  (Workers, WS,    │                            │
│                         │   Events)         │                            │
│                         └───────────────────┘                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ REST API
                                    │
┌───────────────────────────────────┼─────────────────────────────────────┐
│                         FRONTEND LAYER                                   │
│                         ┌─────────▼─────────┐                            │
│                         │   React + TS      │                            │
│                         │   Dashboard       │                            │
│                         │  (Auto-refresh)   │                            │
│                         └───────────────────┘                            │
└─────────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility |
|-----------|---------------|
| **Edge Cameras** | Run CV models, detect worker activities, generate events |
| **Edge Gateway** | Buffer events during connectivity issues, batch & forward to backend |
| **FastAPI Backend** | Receive events, validate, deduplicate, compute metrics |
| **SQLite Database** | Persist workers, workstations, and all AI events |
| **React Dashboard** | Display real-time metrics with auto-refresh |

---

## Database Schema

### Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────┐
│     Worker      │       │   Workstation   │
├─────────────────┤       ├─────────────────┤
│ worker_id (PK)  │       │ station_id (PK) │
│ name            │       │ name            │
│ department      │       │ station_type    │
│ created_at      │       │ location        │
└────────┬────────┘       │ created_at      │
         │                └────────┬────────┘
         │                         │
         │    ┌────────────────────┘
         │    │
         ▼    ▼
┌─────────────────────────────────────────┐
│              AIEvent                     │
├─────────────────────────────────────────┤
│ id (PK, auto)                           │
│ event_id (unique, for deduplication)    │
│ timestamp (indexed)                      │
│ worker_id (FK → Worker)                 │
│ workstation_id (FK → Workstation)       │
│ event_type (working|idle|absent|product)│
│ confidence (0.0 - 1.0)                  │
│ count (for product_count events)        │
│ model_version                           │
│ camera_id                               │
│ processed_at                            │
│ is_duplicate                            │
└─────────────────────────────────────────┘
```

### Table Details

**workers**
| Column | Type | Description |
|--------|------|-------------|
| worker_id | VARCHAR(50) PK | Unique identifier (e.g., "W1") |
| name | VARCHAR(255) | Full name |
| department | VARCHAR(100) | Department assignment |
| created_at | DATETIME | Record creation time |

**workstations**
| Column | Type | Description |
|--------|------|-------------|
| station_id | VARCHAR(50) PK | Unique identifier (e.g., "S1") |
| name | VARCHAR(255) | Descriptive name |
| station_type | VARCHAR(100) | Type (Assembly, QC, Packaging) |
| location | VARCHAR(255) | Physical location |
| created_at | DATETIME | Record creation time |

**ai_events**
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment ID |
| event_id | VARCHAR(100) UNIQUE | Idempotency key |
| timestamp | DATETIME | When event occurred (from CV) |
| worker_id | VARCHAR(50) FK | Reference to worker |
| workstation_id | VARCHAR(50) FK | Reference to workstation |
| event_type | VARCHAR(50) | working/idle/absent/product_count |
| confidence | FLOAT | Model confidence (0-1) |
| count | INTEGER | Units produced (product_count only) |
| model_version | VARCHAR(50) | CV model version |
| camera_id | VARCHAR(50) | Source camera |
| processed_at | DATETIME | Backend processing time |
| is_duplicate | BOOLEAN | Duplicate detection flag |

---

## Metric Definitions

### Worker-Level Metrics

| Metric | Definition | Formula |
|--------|------------|---------|
| **Total Active Time** | Time spent in "working" state | Sum of durations between consecutive "working" events |
| **Total Idle Time** | Time spent in "idle" state | Sum of durations between consecutive "idle" events |
| **Utilization %** | Productive time ratio | `(active_time / (active + idle + absent)) × 100` |
| **Total Units Produced** | Production count | Sum of `count` from product_count events |
| **Units/Hour** | Productivity rate | `total_units / active_hours` |

### Workstation-Level Metrics

| Metric | Definition | Formula |
|--------|------------|---------|
| **Occupancy Time** | Time with worker present | `working_time + idle_time` |
| **Idle Time** | Occupied but not productive | Sum of "idle" event durations |
| **Utilization %** | Active usage ratio | `(working_time / total_tracked) × 100` |
| **Total Units Produced** | Production at station | Sum of product_count events for station |
| **Throughput Rate** | Station efficiency | `total_units / occupancy_hours` |

### Factory-Level Metrics

| Metric | Definition |
|--------|------------|
| **Total Productive Time** | Sum of all workers' active time |
| **Total Production Count** | Sum of all units produced |
| **Avg Production Rate** | `total_units / total_active_hours` |
| **Avg Worker Utilization** | Mean of all worker utilization percentages |
| **Avg Workstation Utilization** | Mean of all station utilization percentages |

---

## Assumptions and Tradeoffs

### Time Calculation Assumptions

1. **Event Duration**: The time between consecutive events represents the duration of the first event's state. For example, if a "working" event at 10:00 is followed by an "idle" event at 10:30, the worker was "working" for 30 minutes.

2. **End State**: If no subsequent event exists, the current state continues until now (capped at 8 hours to prevent infinite durations).

3. **Confidence Threshold**: Events with confidence < 0.5 are excluded from metrics by default to reduce noise from uncertain detections.

4. **Product Count Events**: These are instantaneous observations and don't affect time calculations. They're aggregated separately.

5. **Shift Duration**: Standard shift is assumed to be 8 hours (480 minutes) for capping calculations.

### Production Event Aggregation

- `product_count` events include a `count` field indicating units produced at that moment
- These are aggregated by summing all `count` values per worker/workstation
- Production rate = `total_units / total_active_hours`
- Multiple production events can occur during a single "working" period

---

## Edge Case Handling

### 1. Intermittent Connectivity

**Problem**: Edge devices may lose network connectivity, causing event delivery delays.

**Solution**:
```
Edge Device                    Backend
    │                             │
    ├── Event 1 ────────────────►│ ✓ Stored
    ├── Event 2 ────────────────►│ ✓ Stored
    │   ┌─────────────────┐       │
    │   │ Network Outage  │       │
    │   └─────────────────┘       │
    │   (Events 3-10 buffered)    │
    │                             │
    │   ┌─────────────────┐       │
    │   │ Network Restored│       │
    │   └─────────────────┘       │
    ├── Batch [3-10] ───────────►│ ✓ All stored with
    │                             │   original timestamps
```

**Implementation**:
- Batch ingestion API (`POST /api/events/batch`) accepts arrays of events
- Events are stored with their original `timestamp`, not arrival time
- `processed_at` field tracks when backend received each event
- Metrics computation uses `timestamp` (event time), not `processed_at`

### 2. Duplicate Events

**Problem**: Network retries or edge device bugs may send the same event multiple times.

**Solution**:
```python
# Event with explicit ID
{
  "event_id": "W1_20260115_0042",  # Unique across system
  "timestamp": "2026-01-15T10:15:00Z",
  ...
}

# Event without ID - generates hash-based ID
event_id = sha256(f"{timestamp}|{worker_id}|{workstation_id}|{event_type}|{count}")[:32]
```

**Implementation**:
- Events can include optional `event_id` for client-controlled deduplication
- If not provided, a hash is generated from event content
- Database enforces `UNIQUE` constraint on `event_id`
- Duplicate attempts return success (idempotent) but are not re-stored

### 3. Out-of-Order Timestamps

**Problem**: Events may arrive in different order than they occurred due to:
- Network routing variations
- Multi-camera processing delays
- Buffered batch uploads after outages

**Solution**:
```
Arrival Order:          Stored Order:         Metrics Order:
Event 3 (10:30)  ──►   Event 3 (10:30)  ──►  Event 1 (10:00)
Event 1 (10:00)  ──►   Event 1 (10:00)  ──►  Event 2 (10:15)
Event 2 (10:15)  ──►   Event 2 (10:15)  ──►  Event 3 (10:30)
     │                      │                     │
     │                      │                     └── Sorted by timestamp
     │                      └── Stored as received   for calculations
     └── Arrival order
```

**Implementation**:
- All events are accepted regardless of timestamp order
- Events stored in arrival order with both `timestamp` and `processed_at`
- Metrics computation ALWAYS sorts by `timestamp` before calculating durations
- No rejection of "old" events - they're integrated into historical calculations

---

## Scaling & Advanced Topics

### Model Versioning

**Current Support**:
- Each event includes optional `model_version` field
- Allows tracking which CV model generated each detection
- Can filter/analyze metrics by model version

**Recommended Enhancement**:
```sql
CREATE TABLE model_versions (
    version_id VARCHAR(50) PRIMARY KEY,
    model_name VARCHAR(100),
    deployed_at DATETIME,
    accuracy_score FLOAT,
    event_types_supported JSON,
    is_active BOOLEAN
);

-- Add foreign key to events
ALTER TABLE ai_events ADD COLUMN model_version_id VARCHAR(50)
    REFERENCES model_versions(version_id);
```

**Best Practices**:
- Use semantic versioning (v1.2.3)
- Track model deployment dates
- Store model performance benchmarks
- Enable side-by-side comparison of model versions

### Detecting Model Drift

**Indicators of Drift**:
1. Confidence score distribution changes
2. Event type ratio shifts
3. Anomalous detection patterns

**Implementation Strategy**:
```python
# Monitor confidence trends
SELECT
    DATE(timestamp) as date,
    AVG(confidence) as avg_confidence,
    STDDEV(confidence) as stddev_confidence
FROM ai_events
WHERE model_version = 'v2.1.0'
GROUP BY DATE(timestamp)
ORDER BY date;

# Detect ratio changes
SELECT
    DATE(timestamp) as date,
    SUM(CASE WHEN event_type = 'working' THEN 1 ELSE 0 END) /
        COUNT(*) as working_ratio
FROM ai_events
GROUP BY DATE(timestamp);
```

**Alert Thresholds**:
- Average confidence drops below 0.7
- Standard deviation increases by >50%
- Event type ratios deviate >20% from baseline

### Triggering Retraining

**Automated Retraining Pipeline**:
```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Drift Monitor  │────►│  Training Queue │────►│   ML Pipeline   │
│  (Scheduled)    │     │  (SQS/Kafka)    │     │  (SageMaker)    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                                               │
        ▼                                               ▼
┌─────────────────┐                           ┌─────────────────┐
│  Alert System   │                           │  Model Registry │
│  (PagerDuty)    │                           │  (MLflow)       │
└─────────────────┘                           └─────────────────┘
```

**Retraining Triggers**:
1. **Scheduled**: Weekly retraining with latest labeled data
2. **Drift-based**: Auto-trigger when drift metrics exceed thresholds
3. **Manual**: Operator-initiated via admin dashboard
4. **Event-based**: After adding new workstation types

### Scaling: 5 Cameras → 100+ → Multi-Site

#### 5 Cameras (Current)
```
Single Server Architecture:
- 1 FastAPI instance
- SQLite database
- ~1000 events/day
- Simple deployment
```

#### 100+ Cameras (Medium Scale)
```
┌─────────────────────────────────────────────────────────────┐
│                    Load Balancer (nginx)                     │
└──────────────┬──────────────────────────────────┬───────────┘
               │                                   │
    ┌──────────▼────────┐              ┌──────────▼────────┐
    │  FastAPI Pod 1    │              │  FastAPI Pod N    │
    │  (Kubernetes)     │              │  (Kubernetes)     │
    └──────────┬────────┘              └──────────┬────────┘
               │                                   │
               └──────────────┬────────────────────┘
                              │
               ┌──────────────▼──────────────┐
               │     PostgreSQL (Primary)    │
               │        + Read Replicas      │
               └──────────────┬──────────────┘
                              │
               ┌──────────────▼──────────────┐
               │     Redis (Caching)         │
               │     - Dashboard cache       │
               │     - Dedup check           │
               └─────────────────────────────┘
```

**Changes Required**:
- Switch SQLite → PostgreSQL
- Add Redis for caching computed metrics
- Horizontal pod autoscaling
- Message queue for event ingestion (Kafka/SQS)
- CDN for frontend static assets

#### Multi-Site (Enterprise Scale)
```
┌─────────────────────────────────────────────────────────────────────────┐
│                         GLOBAL LAYER                                     │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐      │
│  │  Global CDN     │    │  Central Data   │    │  ML Training    │      │
│  │  (CloudFront)   │    │  Warehouse      │    │  (Centralized)  │      │
│  └─────────────────┘    │  (Snowflake)    │    └─────────────────┘      │
│                         └─────────────────┘                              │
└─────────────────────────────────────────────────────────────────────────┘
         │                        │                        │
         │                        │                        │
┌────────▼────────┐    ┌─────────▼─────────┐    ┌─────────▼─────────┐
│    SITE A       │    │     SITE B        │    │     SITE C        │
│  ┌───────────┐  │    │  ┌───────────┐    │    │  ┌───────────┐    │
│  │ Edge GW   │  │    │  │ Edge GW   │    │    │  │ Edge GW   │    │
│  └─────┬─────┘  │    │  └─────┬─────┘    │    │  └─────┬─────┘    │
│        │        │    │        │          │    │        │          │
│  ┌─────▼─────┐  │    │  ┌─────▼─────┐    │    │  ┌─────▼─────┐    │
│  │ Local API │  │    │  │ Local API │    │    │  │ Local API │    │
│  └─────┬─────┘  │    │  └─────┬─────┘    │    │  └─────┬─────┘    │
│        │        │    │        │          │    │        │          │
│  ┌─────▼─────┐  │    │  ┌─────▼─────┐    │    │  ┌─────▼─────┐    │
│  │ Local DB  │  │    │  │ Local DB  │    │    │  │ Local DB  │    │
│  └───────────┘  │    │  └───────────┘    │    │  └───────────┘    │
└─────────────────┘    └───────────────────┘    └───────────────────┘
```

**Architecture Decisions**:
1. **Edge-First Processing**: Each site has local compute for real-time metrics
2. **Data Replication**: Events sync to central warehouse for cross-site analytics
3. **Model Distribution**: Centrally trained models pushed to edge devices
4. **Hierarchical Dashboards**: Site-level → Regional → Global views
5. **Offline Resilience**: Sites operate independently during WAN outages

**Technologies for Multi-Site**:
- Kubernetes with multi-cluster federation
- Apache Kafka for cross-site event streaming
- TimescaleDB for time-series optimization
- GraphQL Federation for unified API
- Feature store for consistent ML features

---

## API Reference

### Event Ingestion

```bash
# Single event
POST /api/events
{
  "timestamp": "2026-01-15T10:15:00Z",
  "worker_id": "W1",
  "workstation_id": "S3",
  "event_type": "working",
  "confidence": 0.93,
  "count": 0
}

# Batch events
POST /api/events/batch
{
  "events": [
    {"timestamp": "...", "worker_id": "W1", ...},
    {"timestamp": "...", "worker_id": "W2", ...}
  ]
}
```

### Dashboard Data

```bash
# Full dashboard
GET /api/dashboard
GET /api/dashboard?start_time=2026-01-14T00:00:00Z&end_time=2026-01-15T00:00:00Z

# Factory metrics only
GET /api/metrics/factory

# Worker metrics
GET /api/workers/{worker_id}/metrics

# Workstation metrics
GET /api/workstations/{station_id}/metrics
```

### Data Management

```bash
# Seed/refresh data
POST /api/seed?days=7&clear_existing=false

# Database stats
GET /api/stats

# Health check
GET /api/health
```

---

## Development

### Running Tests

```bash
cd backend
pytest tests/ -v
```

### Code Structure

```
ThirdEye/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application
│   │   ├── models.py         # SQLAlchemy models
│   │   ├── schemas.py        # Pydantic schemas
│   │   ├── database.py       # DB configuration
│   │   └── services/
│   │       ├── ingestion.py  # Event processing
│   │       ├── metrics.py    # Metrics computation
│   │       └── seed.py       # Sample data generation
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx           # Main dashboard
│   │   ├── components/       # UI components
│   │   └── types/            # TypeScript types
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── README.md
```

---

## License

MIT License - See LICENSE file for details.
