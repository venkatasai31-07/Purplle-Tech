# CHOICES.md - Engineering Decisions & Trade-offs

## 1. Tracking: ByteTrack vs. DeepSORT
For the retail detection pipeline, I selected **ByteTrack** (integrated via Ultralytics) over DeepSORT. 
- **Reasoning**: Retail environments suffer from high occlusion (customers passing behind shelves) and high density in checkout areas. ByteTrack utilizes low-confidence detections to maintain track continuity, which significantly reduces "ID switching" during partial occlusions compared to DeepSORT's appearance-based association.
- **Trade-off**: While DeepSORT can handle longer-term occlusions using Re-ID embeddings, it is computationally heavier and prone to ID switches in varying lighting conditions within a store.

## 2. API Design: FastAPI vs. Message Queues
I chose **FastAPI** for event ingestion with RESTful endpoints.
- **Reasoning**: At the current scale of 50-100 events per frame from multiple cameras, a well-optimized FastAPI with batching is highly performant and provides immediate synchronization for real-time dashboards.
- **Trade-off**: For thousands of stores, a message broker (Kafka/RabbitMQ) would be necessary to handle the ingestion spike. I've designed the `EventEngine` to be "broker-ready" by ensuring self-contained event schemas.

## 3. Data Storage: SQLite vs. NoSQL
**SQLite** was chosen for the primary event and session store.
- **Reasoning**: SQLite provides ACID compliance and is zero-config, making it ideal for the Dockerized assessment environment. The use of the `json1` extension allows us to store arbitrary metadata while maintaining structured queries for sessions.
- **Trade-off**: A NoSQL database (MongoDB) would handle the JSON schema more natively, but would lose the powerful relational Join capabilities needed for complex POS-to-Session correlation.

## 4. Event Schema Selection
The event schema was designed to be lean but extensible:
- **`dwell_ms`**: Tracks time since entry per event.
- **`is_staff`**: Persistent flag determined by the `EventEngine` based on behavioral heuristics.
- **`metadata`**: Catch-all for camera-specific or zone-specific data.
- **Why JSON-L?**: The simulation pipeline outputs to a JSONL-style structure to allow for stream-processing compatibility.

## 5. Session State Machine
Implementing an explicit state machine for sessions (`ENTERED` -> `BROWSING` -> `IN_QUEUE` -> `PURCHASED` -> `EXITED`) was a deliberate choice to handle the "Shopping Funnel" accurately. Most basic implementations count zone hits; RetailVision counts **customer state transitions**, which is far more accurate for conversion metrics.
