import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os

# --- Page Config ---
st.set_page_config(
    page_title="RetailVision CCTV Intelligence",
    page_icon="📷",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Constants ---
API_URL = os.getenv("API_URL", "http://localhost:9005")
CAMERAS = ["CAM 1", "CAM 2", "CAM 3", "CAM 4", "CAM 5"]

# --- CSS Styling ---
st.markdown("""
<style>
    .metric-card { background: #1e1e2e; border-radius: 10px; padding: 16px; margin: 4px; border: 1px solid #313244; }
    .cam-badge { display: inline-block; background: #6c63ff; color: white; border-radius: 6px; padding: 2px 10px; font-size: 12px; font-weight: bold; margin: 2px; }
    .cam-badge.inactive { background: #444; }
    .stMetric label { font-size: 12px !important; }
</style>
""", unsafe_allow_html=True)

# --- Helper ---
def fetch(endpoint):
    try:
        r = requests.get(f"{API_URL}{endpoint}", timeout=10)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None

def fetch_camera_events(store_id, camera_id):
    """Get event count per camera from DB via custom query."""
    try:
        r = requests.get(f"{API_URL}/stores/{store_id}/heatmap", timeout=10)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None

# --- Sidebar ---
st.sidebar.image("https://via.placeholder.com/200x60/6c63ff/ffffff?text=RetailVision", use_column_width=True)
st.sidebar.markdown("---")
store_id = st.sidebar.text_input("🏪 Store ID", value="STORE_001")
st.sidebar.markdown("---")
st.sidebar.markdown("**📷 CCTV Feeds**")

# Fetch metrics to get active cameras
metrics = fetch(f"/stores/{store_id}/metrics")
active_cameras = metrics.get("active_cameras", []) if metrics else []

# Camera status badges
cam_html = ""
for cam in CAMERAS:
    is_active = cam in active_cameras
    badge_class = "cam-badge" if is_active else "cam-badge inactive"
    icon = "🟢" if is_active else "⚫"
    cam_html += f'<span class="{badge_class}">{icon} {cam}</span><br>'
st.sidebar.markdown(cam_html, unsafe_allow_html=True)

st.sidebar.markdown("---")
auto_refresh = st.sidebar.checkbox("⚡ Auto-Refresh (30s)", value=False)
refresh = st.sidebar.button("🔄 Refresh Now")

if auto_refresh:
    import time
    time.sleep(30)
    st.rerun()

# --- Header ---
st.title("📷 RetailVision — CCTV Store Intelligence")
health = fetch("/health")
status_icon = "🟢" if health and health.get("status") == "healthy" else "🟡"
st.markdown(
    f"**{status_icon} Monitoring:** `{store_id}` | "
    f"**Last Sync:** {datetime.now().strftime('%H:%M:%S')} | "
    f"**Active Cameras:** {len(active_cameras)}/5 | "
    f"**API:** {'✅ Online' if health else '❌ Offline'}"
)
st.markdown("---")

# --- CAMERA BREAKDOWN ROW ---
st.subheader("📷 Camera Feed Status")
camera_stats = fetch(f"/stores/{store_id}/cameras")
cam_data = {c["camera_id"]: c for c in camera_stats.get("cameras", [])} if camera_stats else {}

cam_cols = st.columns(5)
for i, cam in enumerate(CAMERAS):
    with cam_cols[i]:
        is_active = cam in active_cameras
        status = "🟢 ACTIVE" if is_active else "⚫ NO DATA"
        visitors = cam_data.get(cam, {}).get("unique_visitors", 0) if is_active else 0
        total_evs = cam_data.get(cam, {}).get("total_events", 0) if is_active else 0

        bg = "#1a3a2a" if is_active else "#2a1a1a"
        st.markdown(f"""
        <div style="background:{bg}; border-radius:10px; padding:12px; text-align:center; border:1px solid {'#00cc66' if is_active else '#cc3333'}; min-height:110px;">
            <div style="font-size:24px;">🎥</div>
            <div style="font-weight:bold; font-size:14px;">{cam}</div>
            <div style="font-size:11px; color:{'#00cc66' if is_active else '#cc4444'}; margin-top:4px;">{status}</div>
            <div style="font-size:10px; color:#aaaaaa; margin-top:2px;">{visitors} visitors • {total_evs} events</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("---")

# --- METRICS ROW ---
st.subheader("📊 Store KPIs")
col1, col2, col3, col4 = st.columns(4)

if metrics:
    prev_rate = 0.045
    curr_rate = metrics.get("conversion_rate", 0.0)
    delta_rate = f"{round((curr_rate - prev_rate)*100, 1)}%"
    col1.metric("👥 Unique Visitors", metrics.get("total_unique_visitors", 0))
    col2.metric("🛍️ Converted", metrics.get("converted_visitors", 0))
    col3.metric("📈 Conversion Rate", f"{round(curr_rate*100, 1)}%", delta=delta_rate)
    col4.metric("⏱️ Avg Dwell Time", f"{metrics.get('avg_dwell_sec', 0)}s")
else:
    st.error("⚠️ Cannot connect to API at `" + API_URL + "`. Ensure the server is running.")

st.markdown("---")

# --- FUNNEL + QUEUE + ANOMALIES ---
anomalies = fetch(f"/stores/{store_id}/anomalies")
left_col, mid_col, right_col = st.columns([2, 1, 1.2])

with left_col:
    st.subheader("🛒 Customer Conversion Funnel")
    funnel_data = fetch(f"/stores/{store_id}/funnel")
    if funnel_data:
        stages = ["Entry", "Browsing", "In Queue", "Purchase"]
        counts = [
            funnel_data.get("entry", 0),
            funnel_data.get("browsing", 0),
            funnel_data.get("billing_queue", 0),
            funnel_data.get("purchase", 0)
        ]
        fig = go.Figure(go.Funnel(
            y=stages, x=counts,
            textinfo="value+percent initial",
            marker=dict(color=["#6c63ff", "#4ecdc4", "#45b7d1", "#96ceb4"])
        ))
        fig.update_layout(height=360, margin=dict(t=20, b=20, l=10, r=10),
                         paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                         font=dict(color='white'))
        st.plotly_chart(fig, use_container_width=True)

        # Conversion %s below funnel
        conv = funnel_data.get("conversion", {})
        c1, c2, c3 = st.columns(3)
        c1.metric("Entry→Browse", f"{conv.get('entry_to_browsing_pct', 0)}%")
        c2.metric("Browse→Queue", f"{conv.get('browsing_to_queue_pct', 0)}%")
        c3.metric("Queue→Purchase", f"{conv.get('queue_to_purchase_pct', 0)}%")

with mid_col:
    st.subheader("🚶 Queue Depth")
    q_depth = anomalies.get("current_queue_depth", 0) if anomalies else 0
    fig_q = go.Figure(go.Indicator(
        mode="gauge+number",
        value=q_depth,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': "Checkout Queue", 'font': {'color': 'white'}},
        number={'font': {'color': 'white', 'size': 40}},
        gauge={
            'axis': {'range': [None, 10], 'tickcolor': 'white'},
            'bar': {'color': "#EF553B" if q_depth > 5 else "#00CC96"},
            'bgcolor': '#1e1e2e',
            'steps': [
                {'range': [0, 5], 'color': '#2a2a3e'},
                {'range': [5, 10], 'color': '#3a2020'}
            ],
            'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 5}
        }
    ))
    fig_q.update_layout(height=280, margin=dict(t=50, b=0, l=20, r=20),
                        paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
    st.plotly_chart(fig_q, use_container_width=True)
    if q_depth > 5:
        st.error(f"⚠️ Queue depth {q_depth} — open extra counter!")

with right_col:
    st.subheader("🚨 Detected Anomalies")
    if anomalies and anomalies.get("anomalies"):
        for a in anomalies["anomalies"]:
            if a["severity"] == "CRITICAL":
                st.error(f"**{a['type']}**: {a['message']}\n\n💡 {a['suggested_action']}")
            else:
                st.warning(f"**{a['type']}**: {a['message']}\n\n💡 {a['suggested_action']}")
    else:
        st.success("✅ System stable. No anomalies detected.")

st.markdown("---")

# --- HEATMAP ---
st.subheader("🗺️ Store Zone Heatmap (All Cameras Combined)")
heatmap_data = fetch(f"/stores/{store_id}/heatmap")
if heatmap_data and heatmap_data.get("heatmap"):
    h_df = pd.DataFrame.from_dict(heatmap_data["heatmap"], orient="index").reset_index()
    h_df.columns = ["Zone", "Frequency Score", "Dwell Score", "Combined Score"]
    
    col_h1, col_h2 = st.columns(2)
    with col_h1:
        fig_h = px.bar(
            h_df, x="Zone", y="Combined Score",
            color="Combined Score", color_continuous_scale="Viridis",
            title="Zone Activity (Combined Score %)",
            labels={"Combined Score": "Activity Score (%)"}
        )
        fig_h.update_layout(height=320, paper_bgcolor='rgba(0,0,0,0)',
                            plot_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
        st.plotly_chart(fig_h, use_container_width=True)

    with col_h2:
        fig_dwell = px.bar(
            h_df, x="Zone", y=["Frequency Score", "Dwell Score"],
            barmode="group", title="Frequency vs Dwell Time by Zone",
            color_discrete_map={"Frequency Score": "#6c63ff", "Dwell Score": "#4ecdc4"}
        )
        fig_dwell.update_layout(height=320, paper_bgcolor='rgba(0,0,0,0)',
                                plot_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
        st.plotly_chart(fig_dwell, use_container_width=True)
else:
    st.info("No heatmap data available yet. Run the CCTV pipeline to generate zone activity data.")

st.markdown("---")

# --- HEALTH STATUS ---
st.subheader("🔧 System Health")
if health:
    h1, h2, h3 = st.columns(3)
    status_color = "green" if health.get("status") == "healthy" else "orange"
    h1.metric("API Status", health.get("status", "UNKNOWN"))
    h2.metric("Active Stores", len(health.get("active_stores", [])))
    h3.metric("Last Event", health.get("last_event_timestamp", "N/A"))
    if health.get("warning"):
        st.warning(f"⚠️ {health['warning']}")
else:
    st.error("Cannot reach health endpoint.")

st.markdown("---")
st.caption("RetailVision CCTV Intelligence | Purplle Tech Challenge | Powered by YOLOv8 + ByteTrack")
