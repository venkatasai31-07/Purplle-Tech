# PROMPT: "Generate integration tests for the RetailVision metrics, health, and funnel endpoints. Ensure robustness for empty-store scenarios."
# CHANGES MADE: Updated assertions to match the new 'STALE_FEED' health status and 'browsing' funnel stage.

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    # Status can be healthy, STALE_FEED, or NO_DATA
    assert response.json()["status"] in ["healthy", "STALE_FEED", "NO_DATA"]

def test_metrics_empty():
    response = client.get("/stores/STORE_EMPTY_TEST/metrics")
    assert response.status_code == 200
    data = response.json()
    assert data["total_unique_visitors"] == 0
    assert "conversion_rate" in data

def test_funnel_structure():
    response = client.get("/stores/STORE_001/funnel")
    assert response.status_code == 200
    data = response.json()
    assert "entry" in data
    assert "browsing" in data # Updated from zone_visit
    assert "conversion" in data

def test_heatmap_response():
    response = client.get("/stores/STORE_001/heatmap")
    assert response.status_code == 200
    data = response.json()
    assert "heatmap" in data

def test_anomalies_active():
    response = client.get("/stores/STORE_001/anomalies")
    assert response.status_code == 200
    data = response.json()
    assert "anomalies" in data
    # Current queue depth should be present
    assert "current_queue_depth" in data
