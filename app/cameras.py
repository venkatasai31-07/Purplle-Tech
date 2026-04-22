from fastapi import APIRouter
from .database import SessionLocal
from .models import Event
from sqlalchemy import func

router = APIRouter()

@router.get("/stores/{store_id}/cameras")
def get_cameras(store_id: str):
    """Returns per-camera stats: event count, visitor count, last active time."""
    db = SessionLocal()
    try:
        # Get distinct cameras for this store
        cameras = db.query(Event.camera_id).filter(Event.store_id == store_id).distinct().all()
        camera_ids = [c[0] for c in cameras if c[0]]

        result = []
        for cam_id in sorted(camera_ids):
            cam_events = db.query(Event).filter(
                Event.store_id == store_id,
                Event.camera_id == cam_id
            ).all()

            total_events = len(cam_events)
            unique_visitors = len({e.visitor_id for e in cam_events})
            last_seen = max((e.timestamp for e in cam_events), default=None)
            
            # Zone breakdown for this camera
            zones = {}
            for e in cam_events:
                if e.zone_id and e.event_type == "ZONE_ENTER":
                    zones[e.zone_id] = zones.get(e.zone_id, 0) + 1

            result.append({
                "camera_id": cam_id,
                "total_events": total_events,
                "unique_visitors": unique_visitors,
                "last_active": last_seen,
                "zone_breakdown": zones
            })

        return {
            "store_id": store_id,
            "total_cameras": len(result),
            "cameras": result
        }
    finally:
        db.close()
