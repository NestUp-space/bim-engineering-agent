"""FastAPI Server for BIM Engineering Agent.

This module provides a production-ready REST API for the BIM Agent.

Usage:
    python server.py
    
    Or with uvicorn:
    uvicorn server:app --host 0.0.0.0 --port 8000 --reload
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import json
import uuid
from datetime import datetime

from bim_agent.agent import graph, run_analysis, stream_analysis

# ========== APP CONFIGURATION ==========
app = FastAPI(
    title="BIM Engineering Agent API",
    description="AI-powered Building Information Modeling analysis using LangGraph",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== REQUEST/RESPONSE MODELS ==========
class BuildingSpecs(BaseModel):
    """Building specifications input model."""
    floors: int = Field(ge=1, le=200, description="Number of floors")
    floor_area: float = Field(ge=10, le=100000, description="Floor area in m²")
    system: str = Field(
        default="reinforced_concrete",
        description="Structural system type"
    )
    height_per_floor: Optional[float] = Field(
        default=3.0,
        ge=2.5,
        le=6.0,
        description="Height per floor in meters"
    )
    building_type: Optional[str] = Field(
        default=None,
        description="Building type (residential, commercial, industrial)"
    )

class AnalysisRequest(BaseModel):
    """Request model for building analysis."""
    project_id: Optional[str] = Field(
        default=None,
        description="Project identifier (auto-generated if not provided)"
    )
    building_specs: BuildingSpecs

class AnalysisResponse(BaseModel):
    """Response model for analysis results."""
    project_id: str
    status: str
    current_phase: str
    report: Optional[str]
    analysis_results: Optional[Dict[str, Any]]
    calculations: Optional[Dict[str, Any]]
    errors: list
    timestamp: str

class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    version: str
    timestamp: str

# ========== ENDPOINTS ==========
@app.get("/", tags=["Info"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": "BIM Engineering Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthResponse, tags=["Info"])
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.utcnow().isoformat()
    )

@app.post("/analyze", response_model=AnalysisResponse, tags=["Analysis"])
async def analyze_building(request: AnalysisRequest):
    """Run full BIM analysis pipeline.
    
    Analyzes building specifications through the four-phase workflow:
    1. Analyze: Parse and classify building specs
    2. Calculate: Perform structural calculations
    3. Validate: Check against building codes
    4. Generate: Create engineering report
    """
    try:
        # Generate project ID if not provided
        project_id = request.project_id or f"BIM-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        
        # Run analysis
        result = run_analysis(
            project_id=project_id,
            building_specs=request.building_specs.model_dump()
        )
        
        return AnalysisResponse(
            project_id=result["project_id"],
            status=result["validation_status"],
            current_phase=result["current_phase"],
            report=result["final_report"],
            analysis_results=result["analysis_results"],
            calculations=result["calculations"],
            errors=result.get("errors", []),
            timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/stream", tags=["Analysis"])
async def stream_building_analysis(request: AnalysisRequest):
    """Stream analysis results as Server-Sent Events.
    
    Returns real-time updates as each phase completes.
    Useful for showing progress in web applications.
    """
    project_id = request.project_id or f"BIM-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    
    async def event_generator():
        try:
            async for event in stream_analysis(
                project_id=project_id,
                building_specs=request.building_specs.model_dump()
            ):
                # Send each state update as SSE
                yield f"data: {json.dumps(event, default=str)}\n\n"
            
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive"
        }
    )

@app.post("/validate-specs", tags=["Utilities"])
async def validate_specs(specs: BuildingSpecs):
    """Validate building specifications without running full analysis.
    
    Quick check for specification validity.
    """
    issues = []
    warnings = []
    
    # Check for potential issues
    if specs.floors > 50:
        warnings.append("Building exceeds 50 floors - will require special analysis")
    
    if specs.floor_area > 5000:
        warnings.append("Large floor area - verify structural grid layout")
    
    if specs.system == "timber" and specs.floors > 6:
        issues.append("Timber structures typically limited to 6 floors")
    
    total_area = specs.floors * specs.floor_area
    if total_area > 50000:
        warnings.append(f"Large total area ({total_area:,.0f} m²) - consider phased construction")
    
    return {
        "valid": len(issues) == 0,
        "specs": specs.model_dump(),
        "issues": issues,
        "warnings": warnings,
        "calculated": {
            "total_area_m2": total_area,
            "estimated_height_m": specs.floors * (specs.height_per_floor or 3.0)
        }
    }

@app.get("/systems", tags=["Utilities"])
async def get_structural_systems():
    """Get list of supported structural systems."""
    return {
        "systems": [
            {
                "id": "reinforced_concrete",
                "name": "Reinforced Concrete",
                "description": "Traditional concrete frame with steel reinforcement",
                "typical_floors": "1-60",
                "pros": ["Fire resistant", "Durable", "Versatile"],
                "cons": ["Heavy", "Longer construction time"]
            },
            {
                "id": "steel_frame",
                "name": "Steel Frame",
                "description": "Structural steel columns and beams",
                "typical_floors": "1-100+",
                "pros": ["Fast construction", "Long spans", "Lightweight"],
                "cons": ["Fire protection needed", "Corrosion protection"]
            },
            {
                "id": "timber",
                "name": "Timber/Mass Timber",
                "description": "Wood-based structural system including CLT",
                "typical_floors": "1-18",
                "pros": ["Sustainable", "Fast assembly", "Aesthetic"],
                "cons": ["Fire concerns", "Height limitations"]
            },
            {
                "id": "composite",
                "name": "Composite",
                "description": "Combined steel and concrete systems",
                "typical_floors": "1-80",
                "pros": ["Efficient", "Reduced material use"],
                "cons": ["Complex connections"]
            }
        ]
    }

# ========== MAIN ==========
if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("Starting BIM Engineering Agent API Server")
    print("=" * 60)
    print("\nAccess the API at:")
    print("  - API: http://localhost:8000")
    print("  - Docs: http://localhost:8000/docs")
    print("  - ReDoc: http://localhost:8000/redoc")
    print("=" * 60)
    
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
