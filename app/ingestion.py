from fastapi import APIRouter, Body, HTTPException
from sqlalchemy.dialects.sqlite import insert
from .database import SessionLocal
from .models import Event
from .logger import logger

router = APIRouter()

@router.post("/events/ingest")
def ingest_events(events: list = Body(...)):
    db = SessionLocal()
    inserted = 0
    failed = 0
    errors = []

    try:
        for e in events:
            try:
                # 1. Prepare Insert with Idempotency (sqlite_on_conflict_do_nothing)
                stmt = insert(Event).values(
                    event_id=e.get("event_id"),
                    store_id=e.get("store_id"),
                    camera_id=e.get("camera_id"),
                    visitor_id=e.get("visitor_id"),
                    event_type=e.get("event_type"),
                    zone_id=e.get("zone_id"),
                    timestamp=e.get("timestamp"),
                    dwell_ms=e.get("dwell_ms", 0),
                    is_staff=e.get("is_staff", False),
                    confidence=e.get("confidence", 1.0),
                    event_metadata=e.get("metadata", {})
                ).on_conflict_do_nothing(index_elements=["event_id"])
                
                res = db.execute(stmt)
                if res.rowcount > 0:
                    inserted += 1
                else:
                    # Not an error, just already exists
                    pass
            except Exception as item_err:
                failed += 1
                errors.append(f"Event {e.get('event_id', 'unknown')}: {str(item_err)}")

        db.commit()
        
        # Trigger Session Processing (Simplified for this project, 
        # normally would be an async task or cron)
        # Note: We'll call the session_builder in a separate step or background
        
        return {
            "status": "success" if inserted > 0 or failed == 0 else "partial_failure",
            "ingested": inserted,
            "failed": failed,
            "errors": errors if errors else None
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Global ingestion error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Database ingestion error: {str(e)}")
    finally:
        db.close()
