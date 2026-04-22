# DESIGN.md - RetailVision System Architecture

## Overview
RetailVision is a production-grade CCTV intelligence system designed to convert raw video feeds into actionable retail insights. Unlike basic detection systems, RetailVision implements a state-machine session layer that tracks individual customer journeys from entry to purchase.

## Architecture Diagram
```mermaid
graph TD
    subgraph "CCTV Pipeline (Python/YOLOv8)"
        V[Video Feed] --> D[Object Detection]
        D --> T[ByteTrack Tracking]
        T --> E[Event Engine]
        E --> S[Batch Emitter]
    end

    subgraph "Analytics Core (FastAPI)"
        S --> I[Ingestion API]
        I --> DB[(SQLite Event Store)]
        DB --> SL[Session Layer]
        SL --> ME[Metrics Engine]
        SL --> AC[Anomaly Checker]
    end

    subgraph "POS Integration"
        P[pos_transactions.csv] --> PL[POS Loader]
        PL --> DB
    end

    subgraph "Dashboard (Streamlit)"
        ME --> DS[UI Visualization]
        AC --> DS
        DS --> H[Heatmap & Funnel]
    end
```

## Core Components

### 1. Unified Event Engine
The Event Engine processes raw trajectories into semantic retail events (`ENTRY`, `ZONE_ENTER`, `BILLING_QUEUE_JOIN`, etc.). 
- **Hybrid Re-entry**: Combines stable track IDs with spatial-temporal proximity to prevent double-counting visitors who briefly exit and return.
- **Directional Queue Logic**: Implements a 10-second "settle" threshold to filter out customers just walking past the billing counters.

### 2. Session State-Machine
RetailVision's primary differentiator is its explicit session-building layer. Instead of counting raw zones, it manages a visitor's state:
- `ENTERED`: Visitor detected at entrance.
- `BROWSING`: Visitor interacting with non-billing zones.
- `IN_QUEUE`: Visitor settled in the checkout area.
- `PURCHASED`: Visitor correlated with a POS transaction within a 5-minute window.
- `EXITED`: Visitor left the camera view.

### 3. POS Correlation Logic
The system performs time-series correlation between POS transaction logs and visitor sessions. A session is marked as `PURCHASED` if the visitor was in the `BILLING` zone within a 5-minute window prior to the recorded transaction timestamp.

## AI-Assisted Decisions
- **ByteTrack Selection**: I chose ByteTrack over DeepSORT for retail environments due to higher stability in crowded aisles where occlusions are frequent.
- **Dwell Policy**: Improved the 10-minute threshold for staff classification with "zone switch" frequency tracking to catch frequent movers (staff).

## Honest Limitations
- **Camera Overlap**: Currently handles single-camera streams; multi-camera stitching would require Re-ID embeddings.
- **Occlusion**: Deep occlusions behind tall shelves may still cause ID switches, mitigated by the spatial re-identification "stabilizer" in the pipeline.
