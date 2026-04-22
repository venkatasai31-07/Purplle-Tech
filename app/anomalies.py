from fastapi import APIRouter
from .database import SessionLocal
from .models import Event, Session
from .queue_logic import calculate_queue_depth
import pandas as pd

router = APIRouter()

@router.get("/stores/{store_id}/anomalies")
def detect_anomalies(store_id: str):
    db = SessionLocal()
    try:
        # Use simple session-based metrics for speed
        sessions = db.query(Session).filter(Session.store_id == store_id).all()
        events = db.query(Event).filter(Event.store_id == store_id).all()
        
        anomalies = []

        # 1. Queue Spikes
        queue_depth = calculate_queue_depth(events)
        if queue_depth > 5:
            anomalies.append({
                "type": "QUEUE_SPIKE",
                "severity": "CRITICAL",
                "message": f"Queue depth reached {queue_depth}, exceeding threshold of 5",
                "suggested_action": "Open additional billing counter."
            })

        # 2. Dead Zone (No visits in last 15 mins)
        if sessions:
            # Check most recent event
            latest_ts = pd.to_datetime(max([s.entry_time for s in sessions]), utc=True)
            now = pd.to_datetime("now", utc=True)
            if (now - latest_ts).total_seconds() > 900: # 15 mins
                anomalies.append({
                    "type": "DEAD_ZONE",
                    "severity": "WARN",
                    "message": "No new visitors detected for over 15 minutes.",
                    "suggested_action": "Verify camera connectivity or check store status."
                })

        # 3. Low Conversion Drop
        total = len(sessions)
        converted = len([s for s in sessions if s.has_purchased])
        rate = converted / total if total > 20 else 0.5 # Default to safe if low sample
        
        if total > 10 and rate < 0.10: # If > 10 visitors and < 10% conversion
            anomalies.append({
                "type": "CONVERSION_DROP",
                "severity": "CRITICAL",
                "message": f"Conversion rate dropped to {round(rate*100, 1)}%",
                "suggested_action": "Check for stockouts or long queue abandonment."
            })

        return {
            "store_id": store_id,
            "total_anomalies": len(anomalies),
            "anomalies": anomalies,
            "current_queue_depth": queue_depth
        }
    finally:
        db.close()
