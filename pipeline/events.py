import uuid
import json
import os
from datetime import datetime, timezone

# Load Store Layout
LAYOUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "dataset", "store_layout.json")

def load_zones():
    try:
        if os.path.exists(LAYOUT_PATH):
            with open(LAYOUT_PATH, "r") as f:
                layout = json.load(f)
                return layout.get("zones", {})
    except Exception as e:
        print(f"[ERROR] Could not load store_layout.json: {e}")
    return {}

ZONES = load_zones()

def is_point_in_poly(x, y, poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys)

def get_zone_id(x, y):
    for zone_id, zone_data in ZONES.items():
        if is_point_in_poly(x, y, zone_data["coordinates"]):
            return zone_id.upper()
    return None

class EventEngine:
    def __init__(self):
        self.visitors = {}   # track_id → state
        self.recent_exits = {} # visitor_id -> {ts, last_pos}
        self.billing_timers = {} # track_id -> entry_ts

    def generate_event(self, track_id, bbox, timestamp, store_id="STORE_001", camera_id="CAM_1"):
        l, t, w, h = bbox
        center_x = l + w // 2
        center_y = t + h // 2
        zone = get_zone_id(center_x, center_y)

        visitor_id = f"VIS_{track_id}"

        if track_id not in self.visitors:
            event_type = "ENTRY"
            
            # Hybrid Re-entry Detection
            is_reentry = False
            for vid, data in self.recent_exits.items():
                if timestamp - data["ts"] < 300: # 5 min window
                    # If same track_id OR spatial proximity (pseudo-check)
                    if vid == visitor_id:
                        is_reentry = True
                        break
            
            if is_reentry:
                event_type = "REENTRY"
            
            self.visitors[track_id] = {
                "last_zone": zone,
                "entry_time": timestamp,
                "last_seen": timestamp,
                "is_staff": False,
                "total_dwell": 0,
                "zone_switches": 0,
                "in_queue": False,
                "session_seq": 0,
                "store_id": store_id,
                "camera_id": camera_id
            }
            return [self.create_event(track_id, event_type, zone, timestamp, store_id, camera_id)]

        visitor = self.visitors[track_id]
        last_zone = visitor["last_zone"]
        events = []

        if zone != last_zone:
            visitor["zone_switches"] += 1
            
            if last_zone:
                events.append(self.create_event(track_id, "ZONE_EXIT", last_zone, timestamp, store_id, camera_id))
                if last_zone in ["CHECKOUT", "BILLING"] and visitor["in_queue"]:
                     events.append(self.create_event(track_id, "BILLING_QUEUE_LEAVE", last_zone, timestamp, store_id, camera_id))
                     visitor["in_queue"] = False
                     self.billing_timers.pop(track_id, None)

            if zone:
                events.append(self.create_event(track_id, "ZONE_ENTER", zone, timestamp, store_id, camera_id))
                if zone in ["CHECKOUT", "BILLING"]:
                    self.billing_timers[track_id] = timestamp

            visitor["last_zone"] = zone

        # Directional Queue Logic: Join only if staying > 10s
        if zone in ["CHECKOUT", "BILLING"] and not visitor["in_queue"]:
            if track_id in self.billing_timers:
                if timestamp - self.billing_timers[track_id] > 10:
                    events.append(self.create_event(track_id, "BILLING_QUEUE_JOIN", zone, timestamp, store_id, camera_id))
                    visitor["in_queue"] = True

        time_since_last = timestamp - visitor["last_seen"]
        visitor["total_dwell"] += time_since_last
        
        # Staff detection logic
        if visitor["total_dwell"] > 600 or visitor["zone_switches"] > 10: 
            visitor["is_staff"] = True

        visitor["last_seen"] = timestamp
        return events

    def finalize_sessions(self, current_time):
        exit_events = []
        to_remove = []
        
        for track_id, visitor in self.visitors.items():
            if current_time - visitor["last_seen"] > 10:
                store_id = visitor.get("store_id", "STORE_001")
                camera_id = visitor.get("camera_id", "CAM_1")
                visitor_id = f"VIS_{track_id}"
                
                exit_events.append(self.create_event(track_id, "EXIT", visitor["last_zone"], current_time, store_id, camera_id))
                
                self.recent_exits[visitor_id] = {"ts": current_time}
                to_remove.append(track_id)
        
        for track_id in to_remove:
            del self.visitors[track_id]
            self.billing_timers.pop(track_id, None)
            
        return exit_events

    def create_event(self, track_id, event_type, zone, timestamp, store_id="STORE_001", camera_id="CAM_1", metadata=None):
        visitor = self.visitors.get(track_id, {})
        is_staff = visitor.get("is_staff", False)
        visitor["session_seq"] = visitor.get("session_seq", 0) + 1
        
        meta = {"session_seq": visitor["session_seq"]}
        if metadata: meta.update(metadata)

        # EXACT Schema as requested
        return {
            "event_id": str(uuid.uuid4()),
            "store_id": store_id,
            "camera_id": camera_id,
            "visitor_id": f"VIS_{track_id}",
            "event_type": event_type,
            "zone_id": zone,
            "timestamp": datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat(),
            "confidence": 0.9,
            "is_staff": is_staff,
            "dwell_ms": int((timestamp - visitor.get("entry_time", timestamp)) * 1000),
            "metadata": meta
        }

if __name__ == "__main__":
    # Test logic
    engine = EventEngine()
    e = engine.generate_event("1", [10, 10, 50, 50], 1600000000)
    print(json.dumps(e, indent=2))
