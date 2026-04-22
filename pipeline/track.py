import cv2
import os
import json
import time
import requests
from datetime import datetime, timezone, timedelta
from ultralytics import YOLO
from events import EventEngine
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter

# Configuration
API_URL = os.getenv("API_URL", "http://localhost:9001") + "/events/ingest"
VIDEO_DIR = "data/dataset"
BATCH_SIZE = 50
RETRY_COUNT = 3

# Start time for simulation (aligned with pos_transactions.csv)
VIDEO_START_TIME = datetime(2024, 4, 19, 10, 25, 0, tzinfo=timezone.utc)

# Setup Requests with Retries
session = requests.Session()
retries = Retry(total=RETRY_COUNT, backoff_factor=1, status_forcelist=[502, 503, 504])
session.mount("http://", HTTPAdapter(max_retries=retries))

# Load YOLO model
model = YOLO("yolov8n.pt")

def emit_batch(events):
    """Robust batch emitter with retry logic."""
    if not events:
        return
    try:
        response = session.post(API_URL, json=events, timeout=5)
        if response.status_code != 200:
            print(f"[ERROR] API returned {response.status_code}: {response.text}")
    except Exception as e:
        print(f"[ERROR] Failed to stream events: {e}")

class IDStabilizer:
    """Helper to merge track IDs if a new one appears near a lost one's location."""
    def __init__(self):
        self.last_known_positions = {} # id -> (x, y, timestamp)
        self.id_map = {} # new_id -> old_id

    def stabilize(self, track_id, bbox, timestamp):
        # Resolve mapped IDs
        current_id = self.id_map.get(track_id, track_id)
        
        x, y = bbox[0] + bbox[2]//2, bbox[1] + bbox[3]//2
        
        # Check if this track_id is new and if it's near a recently lost one
        if track_id not in self.last_known_positions and track_id not in self.id_map:
            for old_id, (ox, oy, ots) in self.last_known_positions.items():
                if timestamp - ots < 2.0: # 2 second window
                    dist = ((x - ox)**2 + (y - oy)**2)**0.5
                    if dist < 50: # distance threshold
                        self.id_map[track_id] = old_id
                        print(f"[STABILIZER] Merged {track_id} -> {old_id}")
                        return old_id
        
        self.last_known_positions[current_id] = (x, y, timestamp)
        return current_id

def process_video(video_path, event_engine):
    print(f"\n[ENGINE] Processing: {video_path}")
    video_name = os.path.basename(video_path)
    store_id = "STORE_001" # Default matching POS data
    camera_id = video_name.split(".")[0]

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    
    stabilizer = IDStabilizer()
    batch = []
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Calculate logical timestamp (video time + offset)
        offset_seconds = frame_idx / fps
        current_ts_obj = VIDEO_START_TIME + timedelta(seconds=offset_seconds)
        timestamp = current_ts_obj.timestamp()

        # Run ByteTrack (built-in to YOLOv8)
        results = model.track(frame, persist=True, tracker="bytetrack.yaml", verbose=False, classes=[0])
        
        if results[0].boxes.id is not None:
            boxes = results[0].boxes.xywh.cpu().numpy()
            ids = results[0].boxes.id.int().cpu().numpy()
            confs = results[0].boxes.conf.cpu().numpy()

            for box, track_id, conf in zip(boxes, ids, confs):
                # ID Stabilization
                stable_id = stabilizer.stabilize(track_id, box, timestamp)
                
                # Generate events
                events = event_engine.generate_event(stable_id, box, timestamp, store_id, camera_id)
                if events:
                    for e in (events if isinstance(events, list) else [events]):
                        e["confidence"] = float(conf) # Inject actual detection confidence
                        batch.append(e)
                        
                        if len(batch) >= BATCH_SIZE:
                            emit_batch(batch)
                            batch = []

        frame_idx += 1

    # Finalize (Exit events)
    exit_events = event_engine.finalize_sessions(timestamp + 5)
    if exit_events:
        batch.extend(exit_events)
    
    emit_batch(batch)
    cap.release()

def run_engine():
    event_engine = EventEngine()
    
    # Process all .mp4 files in the dataset
    video_found = False
    for file in os.listdir(VIDEO_DIR):
        if file.endswith(".mp4"):
            video_found = True
            process_video(os.path.join(VIDEO_DIR, file), event_engine)
    
    if not video_found:
        print(f"[ERROR] No videos found in {VIDEO_DIR}")

if __name__ == "__main__":
    run_engine()
