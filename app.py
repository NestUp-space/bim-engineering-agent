"""Streamlit Web Interface for BIM Engineering Agent.

A modern web UI for running BIM analysis.

Usage:
    streamlit run app.py
"""

import streamlit as st
import requests
import json
from datetime import datetime

# ========== PAGE CONFIGURATION ==========
st.set_page_config(
    page_title="BIM Engineering Agent",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========== CUSTOM CSS ==========
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .status-passed {
        color: #28a745;
        font-weight: bold;
    }
    .status-failed {
        color: #dc3545;
        font-weight: bold;
    }
    .status-warning {
        color: #ffc107;
        font-weight: bold;
    }
    .report-box {
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 1rem;
        border-radius: 0.5rem;
        font-family: 'Courier New', monospace;
        white-space: pre;
        overflow-x: auto;
    }
</style>
""", unsafe_allow_html=True)

# ========== API CONFIGURATION ==========
API_BASE_URL = "http://localhost:8000"

def check_api_health():
    """Check if the API server is running."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False

def run_analysis(project_id: str, specs: dict):
    """Call the analysis API."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/analyze",
            json={
                "project_id": project_id,
                "building_specs": specs
            },
            timeout=60
        )
        return response.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to API server. Please ensure the server is running."}
    except Exception as e:
        return {"error": str(e)}

# ========== SIDEBAR ==========
with st.sidebar:
    st.markdown("## 🏗️ Building Specifications")
    
    project_id = st.text_input(
        "Project ID",
        value=f"BIM-{datetime.now().strftime('%Y%m%d')}-001",
        help="Unique identifier for this analysis"
    )
    
    st.markdown("---")
    
    floors = st.number_input(
        "Number of Floors",
        min_value=1,
        max_value=200,
        value=10,
        help="Total number of floors in the building"
    )
    
    floor_area = st.number_input(
        "Floor Area (m²)",
        min_value=50,
        max_value=10000,
        value=500,
        help="Gross floor area per floor"
    )
    
    structural_system = st.selectbox(
        "Structural System",
        options=[
            "reinforced_concrete",
            "steel_frame",
            "timber",
            "composite"
        ],
        format_func=lambda x: {
            "reinforced_concrete": "🧱 Reinforced Concrete",
            "steel_frame": "🔩 Steel Frame",
            "timber": "🪵 Timber/Mass Timber",
            "composite": "🔗 Composite"
        }.get(x, x),
        help="Primary structural system"
    )
    
    height_per_floor = st.slider(
        "Floor Height (m)",
        min_value=2.5,
        max_value=6.0,
        value=3.0,
        step=0.1,
        help="Floor-to-floor height"
    )
    
    building_type = st.selectbox(
        "Building Type",
        options=["auto", "residential", "commercial", "industrial"],
        format_func=lambda x: {
            "auto": "🔄 Auto-detect",
            "residential": "🏠 Residential",
            "commercial": "🏢 Commercial",
            "industrial": "🏭 Industrial"
        }.get(x, x)
    )
    
    st.markdown("---")
    
    # Quick stats
    total_area = floors * floor_area
    total_height = floors * height_per_floor
    
    st.markdown("### 📊 Quick Stats")
    st.metric("Total Area", f"{total_area:,.0f} m²")
    st.metric("Building Height", f"{total_height:,.1f} m")
    
    # Warnings
    if floors > 50:
        st.warning("⚠️ High-rise building - requires special analysis")
    if structural_system == "timber" and floors > 6:
        st.error("❌ Timber typically limited to 6 floors")

# ========== MAIN CONTENT ==========
st.markdown('<p class="main-header">🏗️ BIM Engineering Agent</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">AI-Powered Building Analysis using LangGraph</p>', unsafe_allow_html=True)

# API Status
api_healthy = check_api_health()
if api_healthy:
    st.success("✅ API Server Connected")
else:
    st.error("❌ API Server Not Available - Start with: `python server.py`")

# Analysis Button
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    run_button = st.button(
        "🔍 Run Analysis",
        type="primary",
        use_container_width=True,
        disabled=not api_healthy
    )

# Run Analysis
if run_button:
    with st.spinner("Running BIM analysis pipeline..."):
        # Build specs
        specs = {
            "floors": floors,
            "floor_area": floor_area,
            "system": structural_system,
            "height_per_floor": height_per_floor
        }
        if building_type != "auto":
            specs["building_type"] = building_type
        
        # Call API
        result = run_analysis(project_id, specs)
        
        # Store result in session state
        st.session_state["last_result"] = result

# Display Results
if "last_result" in st.session_state:
    result = st.session_state["last_result"]
    
    if "error" in result:
        st.error(f"Error: {result['error']}")
    else:
        st.markdown("---")
        st.markdown("## 📋 Analysis Results")
        
        # Status Banner
        status = result.get("status", "unknown")
        if status == "passed":
            st.success("✅ VALIDATION PASSED")
        elif status == "passed_with_warnings":
            st.warning("⚠️ PASSED WITH WARNINGS")
        else:
            st.error("❌ VALIDATION FAILED")
        
        # Metrics Row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Project ID",
                result.get("project_id", "N/A")
            )
        
        with col2:
            analysis = result.get("analysis_results", {})
            st.metric(
                "Building Class",
                analysis.get("building_class", "N/A").title()
            )
        
        with col3:
            calcs = result.get("calculations", {})
            loads = calcs.get("loads", {})
            st.metric(
                "Total Load",
                f"{loads.get('factored_total_kN', 0):,.0f} kN"
            )
        
        with col4:
            st.metric(
                "Foundation Area",
                f"{calcs.get('foundation_area_required_m2', 0):,.1f} m²"
            )
        
        # Tabs for detailed info
        tab1, tab2, tab3 = st.tabs(["📄 Report", "📊 Analysis", "🔢 Calculations"])
        
        with tab1:
            report = result.get("report", "No report generated")
            st.code(report, language=None)
        
        with tab2:
            analysis = result.get("analysis_results", {})
            if analysis:
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("### Building Properties")
                    st.json(analysis)
                with col2:
                    st.markdown("### Summary")
                    st.write(f"**Floors:** {analysis.get('total_floors', 'N/A')}")
                    st.write(f"**Total Area:** {analysis.get('total_area_m2', 0):,.0f} m²")
                    st.write(f"**System:** {analysis.get('structural_system', 'N/A')}")
                    st.write(f"**Complexity:** {analysis.get('complexity', 'N/A')}")
        
        with tab3:
            calcs = result.get("calculations", {})
            if calcs:
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("### Load Calculations")
                    loads = calcs.get("loads", {})
                    st.write(f"**Dead Load:** {loads.get('dead_load_kN', 0):,.2f} kN")
                    st.write(f"**Live Load:** {loads.get('live_load_kN', 0):,.2f} kN")
                    st.write(f"**Factored Total:** {loads.get('factored_total_kN', 0):,.2f} kN")
                with col2:
                    st.markdown("### Structural Requirements")
                    st.write(f"**Foundation Area:** {calcs.get('foundation_area_required_m2', 0):,.2f} m²")
                    st.write(f"**Est. Columns:** {calcs.get('estimated_columns', 'N/A')}")
                    st.write(f"**Concrete Volume:** {calcs.get('concrete_volume_m3', 0):,.2f} m³")
        
        # Errors/Warnings
        errors = result.get("errors", [])
        if errors:
            st.markdown("### ⚠️ Issues & Warnings")
            for error in errors:
                if error.startswith("WARNING:"):
                    st.warning(error.replace("WARNING: ", ""))
                else:
                    st.error(error)

# Footer
st.markdown("---")
st.markdown(
    """
    <div style="text-align: center; color: #666; font-size: 0.8rem;">
        BIM Engineering Agent v1.0 | Powered by LangGraph | 
        <a href="http://localhost:8000/docs" target="_blank">API Docs</a>
    </div>
    """,
    unsafe_allow_html=True
)
