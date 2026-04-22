from fastapi import APIRouter
from .database import SessionLocal
from .models import Session, Transaction
from .session import process_visitor_sessions, correlate_transactions
from .pos_loader import sync_pos_to_db
import pandas as pd

router = APIRouter()

@router.get("/stores/{store_id}/metrics")
def get_metrics(store_id: str):
    db = SessionLocal()
    try:
        # Sync and Process for the simulation
        sync_pos_to_db()
        process_visitor_sessions(db, store_id)
        correlate_transactions(db, store_id)

        # Query sessions (excluding staff)
        sessions = db.query(Session).filter(Session.store_id == store_id, Session.is_staff == False).all()

        total_visitors = len(sessions)
        converted = [s for s in sessions if s.has_purchased]
        
        # Calculate rates with zero protection
        conversion_rate = len(converted) / total_visitors if total_visitors > 0 else 0.0
        
        # Dwells
        dwells = [s.total_dwell_sec for s in sessions if s.total_dwell_sec > 0]
        avg_dwell = sum(dwells) / len(dwells) if dwells else 0.0

        # Query active cameras
        from .models import Event
        cameras = db.query(Event.camera_id).filter(Event.store_id == store_id).distinct().all()
        active_cameras = [c[0] for c in cameras if c[0]]

        # Anomaly helper: 5-min conversion trend (simple mockup)
        # In a real system, we'd query by timestamp intervals
        
        return {
            "store_id": store_id,
            "active_cameras": active_cameras,
            "total_unique_visitors": total_visitors,
            "converted_visitors": len(converted),
            "conversion_rate": round(conversion_rate, 4),
            "avg_dwell_sec": round(avg_dwell, 2),
            "last_updated": pd.Timestamp.now(tz='UTC').isoformat()
        }
    finally:
        db.close()
