"""State schemas for BIM Engineering Agent.

This module defines the TypedDict state schema that flows through the LangGraph workflow.
State is the single source of truth - each node receives it and returns partial updates.
"""

from typing import TypedDict, Annotated, List, Optional
from langgraph.graph.message import add_messages


class BIMAgentState(TypedDict):
    """State schema for BIM Engineering Agent.
    
    This state flows through all nodes in the workflow:
    - Input data (project_id, building_specs)
    - Phase tracking (current_phase)
    - Results from each phase (analysis_results, calculations, validation_status)
    - Output (final_report)
    - Message history and error tracking
    
    The Annotated type with a reducer function specifies how values merge.
    Without a reducer, values simply overwrite.
    With add_messages, new messages append to existing ones.
    """
    
    # ========== INPUT DATA ==========
    project_id: str
    """Unique identifier for the project"""
    
    building_specs: dict
    """Building specifications including floors, floor_area, system type, etc."""
    
    # ========== PHASE TRACKING ==========
    current_phase: str
    """Current phase: 'initialized', 'analyzed', 'calculated', 'validated', 'completed', 'error'"""
    
    # ========== RESULTS FROM EACH PHASE ==========
    analysis_results: Optional[dict]
    """Results from Phase 1 (Analysis): total_floors, floor_area_m2, total_area_m2, etc."""
    
    calculations: Optional[dict]
    """Results from Phase 2 (Calculation): loads, foundation_area_required_m2, etc."""
    
    validation_status: str
    """Validation result: 'passed' or 'failed'"""
    
    final_report: Optional[str]
    """Final engineering report generated in Phase 4"""
    
    # ========== MESSAGE HISTORY & ERRORS ==========
    messages: Annotated[list, add_messages]
    """Conversation history - messages append via add_messages reducer"""
    
    errors: Annotated[List[str], lambda x, y: x + y]
    """Error tracking - errors accumulate via custom reducer"""


class BuildingSpecs(TypedDict, total=False):
    """Type definition for building specifications input.
    
    All fields are optional (total=False) with sensible defaults in processing.
    """
    
    floors: int
    """Number of floors (default: 1)"""
    
    floor_area: float
    """Floor area in square meters (default: 100)"""
    
    system: str
    """Structural system: 'reinforced_concrete', 'steel_frame', 'timber' (default: 'reinforced_concrete')"""
    
    building_type: str
    """Building type: 'residential', 'commercial', 'industrial' (default: auto-determined by area)"""
    
    height_per_floor: float
    """Height per floor in meters (default: 3.0)"""


class LoadCalculationResult(TypedDict):
    """Type definition for load calculation results."""
    
    dead_load_kN: float
    """Dead load in kilonewtons"""
    
    live_load_kN: float
    """Live load in kilonewtons"""
    
    factored_total_kN: float
    """Factored total load in kilonewtons (combined with safety factors)"""
    
    type: str
    """Load type: 'dead', 'live', or 'combined'"""


class AnalysisResult(TypedDict):
    """Type definition for analysis phase results."""
    
    total_floors: int
    """Total number of floors"""
    
    floor_area_m2: float
    """Floor area in square meters"""
    
    total_area_m2: float
    """Total building area in square meters"""
    
    structural_system: str
    """Structural system type"""
    
    building_class: str
    """Building classification"""


class CalculationResult(TypedDict):
    """Type definition for calculation phase results."""
    
    loads: LoadCalculationResult
    """Load calculation results"""
    
    foundation_area_required_m2: float
    """Required foundation area in square meters"""
    
    calculation_method: str
    """Calculation method used (e.g., 'ACI 318 simplified')"""
