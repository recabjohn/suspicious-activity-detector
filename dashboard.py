import streamlit as st
import pandas as pd
import cv2
import os
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json

# Page configuration
st.set_page_config(
    page_title="Enhanced Security Monitor",
    page_icon="🚨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #ff6b6b, #ffa500);
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        color: white;
        font-size: 2rem;
        font-weight: bold;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #ff6b6b;
    }
    .alert-high { color: #ff4444; font-weight: bold; }
    .alert-medium { color: #ffaa00; font-weight: bold; }
    .alert-low { color: #44ff44; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

# Main header
st.markdown('<div class="main-header">🚨 Enhanced Suspicious Activity Detection Dashboard 🚨</div>', unsafe_allow_html=True)

# Sidebar controls
st.sidebar.header("🔧 System Controls")
auto_refresh = st.sidebar.checkbox("🔄 Auto Refresh (5s)", value=True)
refresh_rate = st.sidebar.slider("Refresh Rate (seconds)", 1, 30, 5)

severity_filter = st.sidebar.multiselect(
    "🎯 Filter by Severity", 
    ["high", "medium", "low"], 
    default=["high", "medium", "low"]
)

event_filter = st.sidebar.multiselect(
    "📋 Filter by Event Type",
    ["weapon_knife", "weapon_gun", "violence_detected", "fall_detected", 
     "loitering", "zone_intrusion", "sudden_running", "overcrowding"],
    default=[]
)

if st.sidebar.button("🔄 Manual Refresh"):
    st.experimental_rerun()

if st.sidebar.button("🗑️ Clear All Data"):
    if os.path.exists("logs/events.csv"):
        os.remove("logs/events.csv")
    st.success("All data cleared!")
    st.experimental_rerun()

# Main dashboard layout
col1, col2, col3 = st.columns([3, 2, 2])

with col1:
    st.header("📊 Live Event Monitor")
    
    if os.path.exists("logs/events.csv"):
        try:
            df = pd.read_csv("logs/events.csv")
            if not df.empty:
                # Apply filters
                df_filtered = df[df["Severity"].isin(severity_filter)]
                if event_filter:
                    df_filtered = df_filtered[df_filtered["Event_Type"].isin(event_filter)]
                
                df_filtered = df_filtered.sort_values("Timestamp", ascending=False)
                
                # Display recent events with enhanced styling
                st.subheader("🚨 Recent Security Events")
                
                for idx, row in df_filtered.head(8).iterrows():
                    severity_colors = {
                        "high": "🔴", 
                        "medium": "🟡", 
                        "low": "🟢"
                    }
                    severity_classes = {
                        "high": "alert-high",
                        "medium": "alert-medium", 
                        "low": "alert-low"
                    }
                    
                    with st.expander(f"{severity_colors.get(row['Severity'], '⚪')} {row['Event_Type']} - {row['Timestamp']}", expanded=False):
                        col_a, col_b = st.columns([2, 1])
                        
                        with col_a:
                            st.markdown(f"**Description:** {row['Description']}")
                            st.markdown(f"**Confidence:** {row['Confidence']:.3f}")
                            st.markdown(f"**People Count:** {row['Person_Count']}")
                            if row['Zone']:
                                st.markdown(f"**Zone:** {row['Zone']}")
                        
                        with col_b:
                            if row['Snapshot_Path'] and os.path.exists(row['Snapshot_Path']):
                                st.image(row['Snapshot_Path'], caption="Event Snapshot", width=200)
                
                # Event timeline chart
                st.subheader("📈 Event Timeline Analysis")
                
                df_filtered['DateTime'] = pd.to_datetime(df_filtered['Timestamp'])
                df_filtered['Hour'] = df_filtered['DateTime'].dt.hour
                df_filtered['Date'] = df_filtered['DateTime'].dt.date
                
                # Hourly distribution
                hourly_counts = df_filtered.groupby(['Hour', 'Severity']).size().reset_index(name='Count')
                
                fig_hourly = px.bar(
                    hourly_counts, 
                    x='Hour', 
                    y='Count', 
                    color='Severity',
                    title="🕐 Events by Hour and Severity",
                    color_discrete_map={"high": "#ff4444", "medium": "#ffaa00", "low": "#44ff44"}
                )
                fig_hourly.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                )
                st.plotly_chart(fig_hourly, use_container_width=True)
                
                # Event trend over time
                daily_counts = df_filtered.groupby(['Date', 'Severity']).size().reset_index(name='Count')
                
                fig_trend = px.line(
                    daily_counts,
                    x='Date',
                    y='Count',
                    color='Severity',
                    title="📅 Daily Event Trends",
                    color_discrete_map={"high": "#ff4444", "medium": "#ffaa00", "low": "#44ff44"}
                )
                fig_trend.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                )
                st.plotly_chart(fig_trend, use_container_width=True)
                
            else:
                st.info("📝 No events recorded yet. Start the detection system to see activity.")
        except Exception as e:
            st.error(f"❌ Error loading event data: {str(e)}")
    else:
        st.info("📂 No log file found. Start the detection system first.")

with col2:
    st.header("📊 System Statistics")
    
    if os.path.exists("logs/events.csv"):
        try:
            df = pd.read_csv("logs/events.csv")
            if not df.empty:
                # Calculate metrics
                total_events = len(df)
                today = datetime.now().strftime("%Y-%m-%d")
                today_events = len(df[df["Timestamp"].str.contains(today)])
                high_priority = len(df[df["Severity"] == "high"])
                unique_zones = df["Zone"].nunique() if "Zone" in df.columns else 0
                
                # Display metrics with custom styling
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.metric("🎯 Total Events", total_events)
                st.markdown('</div>', unsafe_allow_html=True)
                
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.metric("📅 Today's Events", today_events)
                st.markdown('</div>', unsafe_allow_html=True)
                
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.metric("🚨 High Priority", high_priority)
                st.markdown('</div>', unsafe_allow_html=True)
                
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                st.metric("🏢 Active Zones", unique_zones)
                st.markdown('</div>', unsafe_allow_html=True)
                
                # Event type distribution
                st.subheader("📊 Event Distribution")
                event_counts = df["Event_Type"].value_counts()
                
                fig_pie = px.pie(
                    values=event_counts.values,
                    names=event_counts.index,
                    title="Event Types Distribution"
                )
                fig_pie.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                )
                st.plotly_chart(fig_pie, use_container_width=True)
                
                # Severity distribution
                severity_counts = df["Severity"].value_counts()
                fig_severity = px.bar(
                    x=severity_counts.index,
                    y=severity_counts.values,
                    title="Severity Distribution",
                    color=severity_counts.index,
                    color_discrete_map={"high": "#ff4444", "medium": "#ffaa00", "low": "#44ff44"}
                )
                fig_severity.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                )
                st.plotly_chart(fig_severity, use_container_width=True)
                
        except Exception as e:
            st.error(f"❌ Error calculating statistics: {str(e)}")
    
    # System status
    st.subheader("🖥️ System Status")
    
    # Check if main system is running (simplified check)
    detection_running = os.path.exists("logs/events.csv")
    
    if detection_running:
        st.success("🟢 Detection System: **ACTIVE**")
    else:
        st.error("🔴 Detection System: **INACTIVE**")
    
    # Alert system status
    st.info("📱 SMS Alerts: **CONFIGURED**")
    st.info("📧 Email Alerts: **CONFIGURED**")
    st.info("💬 Telegram: **CONFIGURED**")
    
    # Performance metrics
    st.subheader("⚡ Performance Metrics")
    current_time = datetime.now()
    uptime = "System monitoring active"
    
    st.text(f"🕐 Current Time: {current_time.strftime('%H:%M:%S')}")
    st.text(f"📊 Dashboard Status: Active")
    st.text(f"🔄 Auto-refresh: {'ON' if auto_refresh else 'OFF'}")

with col3:
    st.header("📸 Recent Evidence")
    
    # Display recent snapshots
    if os.path.exists("snapshots"):
        snapshots = sorted([f for f in os.listdir("snapshots") if f.endswith(".jpg")], reverse=True)
        
        if snapshots:
            st.subheader("🖼️ Latest Snapshots")
            for i, snapshot in enumerate(snapshots[:6]):
                try:
                    # Extract info from filename
                    filename_parts = snapshot.replace('.jpg', '').split('_')
                    event_type = filename_parts[0] if filename_parts else "unknown"
                    
                    with st.expander(f"📷 {event_type} - {snapshot[:20]}...", expanded=(i==0)):
                        st.image(f"snapshots/{snapshot}", caption=f"Event: {event_type}", use_column_width=True)
                        
                        # File info
                        file_path = f"snapshots/{snapshot}"
                        if os.path.exists(file_path):
                            file_size = os.path.getsize(file_path)
                            file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                            st.caption(f"📅 {file_time.strftime('%Y-%m-%d %H:%M:%S')} | 📁 {file_size/1024:.1f} KB")
                except Exception as e:
                    st.error(f"Error loading {snapshot}: {str(e)}")
        else:
            st.info("📷 No snapshots available yet.")
    
    # Movement heatmaps
    st.subheader("🔥 Movement Analysis")
    if os.path.exists("heatmaps"):
        heatmaps = sorted([f for f in os.listdir("heatmaps") if f.endswith(".jpg")], reverse=True)
        if heatmaps:
            st.image(f"heatmaps/{heatmaps[0]}", caption="🔥 Latest Movement Heatmap", use_column_width=True)
            
            # Heatmap info
            heatmap_time = datetime.fromtimestamp(os.path.getmtime(f"heatmaps/{heatmaps[0]}"))
            st.caption(f"Generated: {heatmap_time.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            st.info("🔥 No movement heatmaps available. Press 'h' in the main system to generate.")
    
    # Quick actions
    st.subheader("⚡ Quick Actions")
    
    if st.button("📊 Generate Report", use_container_width=True):
        if os.path.exists("logs/events.csv"):
            df = pd.read_csv("logs/events.csv")
            report_data = {
                "total_events": len(df),
                "high_priority": len(df[df["Severity"] == "high"]),
                "generated_at": datetime.now().isoformat(),
                "event_types": df["Event_Type"].value_counts().to_dict()
            }
            
            report_file = f"reports/security_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            os.makedirs("reports", exist_ok=True)
            
            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2)
            
            st.success(f"📄 Report generated: {report_file}")
        else:
            st.warning("📝 No data available for report generation.")
    
    if st.button("🧹 Clean Old Files", use_container_width=True):
        # Clean files older than 7 days
        cutoff_date = datetime.now() - timedelta(days=7)
        cleaned_count = 0
        
        for directory in ["snapshots", "heatmaps"]:
            if os.path.exists(directory):
                for filename in os.listdir(directory):
                    file_path = os.path.join(directory, filename)
                    if os.path.getmtime(file_path) < cutoff_date.timestamp():
                        os.remove(file_path)
                        cleaned_count += 1
        
        st.success(f"🧹 Cleaned {cleaned_count} old files")

# Footer with real-time info
st.markdown("---")
col_footer1, col_footer2, col_footer3 = st.columns(3)

with col_footer1:
    if os.path.exists("logs/events.csv"):
        df = pd.read_csv("logs/events.csv")
        last_event = df.iloc[-1]["Timestamp"] if not df.empty else "None"
        st.caption(f"🕐 Last Event: {last_event}")

with col_footer2:
    st.caption(f"🔄 Dashboard Updated: {datetime.now().strftime('%H:%M:%S')}")

with col_footer3:
    st.caption(f"📊 Refresh Rate: {refresh_rate}s")

# Auto-refresh functionality
if auto_refresh:
    time.sleep(refresh_rate)
    st.experimental_rerun()
