from fastapi import APIRouter
from .database import SessionLocal
from .models import Session

router = APIRouter()

@router.get("/stores/{store_id}/funnel")
def get_funnel(store_id: str):
    db = SessionLocal()
    try:
        # We assume sessions are updated by metrics call or ingest
        sessions = db.query(Session).filter(Session.store_id == store_id, Session.is_staff == False).all()

        entry = [s for s in sessions if s.state in ["ENTERED", "BROWSING", "IN_QUEUE", "PURCHASED", "EXITED"]]
        browsing = [s for s in sessions if s.state in ["BROWSING", "IN_QUEUE", "PURCHASED", "EXITED"]]
        in_queue = [s for s in sessions if s.state in ["IN_QUEUE", "PURCHASED"]]
        purchased = [s for s in sessions if s.state == "PURCHASED" or s.has_purchased]

        n_entry = len(entry)
        n_browsing = len(browsing)
        n_queue = len(in_queue)
        n_purchased = len(purchased)

        return {
            "store_id": store_id,
            "entry": n_entry,
            "browsing": n_browsing,
            "billing_queue": n_queue,
            "purchase": n_purchased,
            "conversion": {
                "entry_to_browsing_pct": round(n_browsing / n_entry * 100, 2) if n_entry > 0 else 0.0,
                "browsing_to_queue_pct": round(n_queue / n_browsing * 100, 2) if n_browsing > 0 else 0.0,
                "queue_to_purchase_pct": round(n_purchased / n_queue * 100, 2) if n_queue > 0 else 0.0,
                "overall_conversion_pct": round(n_purchased / n_entry * 100, 2) if n_entry > 0 else 0.0
            }
        }
    finally:
        db.close()
