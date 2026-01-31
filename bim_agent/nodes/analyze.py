"""Phase 1: Analysis Node for BIM Agent.

This node parses and analyzes building specifications, extracting key parameters
and classifying the building for subsequent processing phases.
"""

from typing import Any
from bim_agent.state.schemas import BIMAgentState


def analyze_node(state: BIMAgentState) -> dict[str, Any]:
    """Phase 1: Parse and analyze building specifications.
    
    This node extracts and validates building specifications, calculating
    derived values and classifying the building type.
    
    Args:
        state: Current BIMAgentState containing building_specs
        
    Returns:
        Partial state update with analysis_results and current_phase
    """
    specs = state["building_specs"]
    
    # Extract specifications with defaults
    floors = specs.get("floors", 1)
    floor_area = specs.get("floor_area", 100)
    system = specs.get("system", "reinforced_concrete")
    height_per_floor = specs.get("height_per_floor", 3.0)
    
    # Calculate derived values
    total_area = floors * floor_area
    total_height = floors * height_per_floor
    
    # Classify building based on area and usage
    if specs.get("building_type"):
        building_class = specs["building_type"]
    elif floor_area > 500:
        building_class = "commercial"
    elif floor_area > 200:
        building_class = "mixed_use"
    else:
        building_class = "residential"
    
    # Determine structural complexity
    if floors > 30:
        complexity = "high_rise"
    elif floors > 10:
        complexity = "mid_rise"
    else:
        complexity = "low_rise"
    
    # Compile analysis results
    analysis = {
        "total_floors": floors,
        "floor_area_m2": floor_area,
        "total_area_m2": total_area,
        "total_height_m": total_height,
        "height_per_floor_m": height_per_floor,
        "structural_system": system,
        "building_class": building_class,
        "complexity": complexity,
        "analyzed": True
    }
    
    return {
        "analysis_results": analysis,
        "current_phase": "analyzed"
    }
