"""Phase 2: Calculation Node for BIM Agent.

This node performs structural calculations using dedicated tools to ensure
accuracy. LLMs can make arithmetic errors, so all calculations are done
through Python functions.
"""

from typing import Any
from bim_agent.state.schemas import BIMAgentState
from bim_agent.tools.structural import calculate_structural_load


def calculate_node(state: BIMAgentState) -> dict[str, Any]:
    """Phase 2: Perform structural calculations using tools.
    
    This node uses dedicated calculation tools rather than LLM estimation
    to ensure accurate engineering calculations.
    
    Args:
        state: Current BIMAgentState containing analysis_results
        
    Returns:
        Partial state update with calculations and current_phase
    """
    analysis = state["analysis_results"]
    
    # Use the calculation tool for strict arithmetic
    load_result = calculate_structural_load.invoke({
        "area_m2": analysis["floor_area_m2"],
        "floors": analysis["total_floors"],
        "load_type": "combined"
    })
    
    # Calculate foundation requirements
    # Assuming standard soil bearing capacity of 200 kN/m²
    bearing_capacity = 200  # kN/m²
    foundation_area = load_result["factored_total_kN"] / bearing_capacity
    
    # Calculate column requirements (simplified)
    # Assuming typical column spacing of 6m x 6m
    column_spacing = 6.0  # meters
    columns_per_floor = max(4, int((analysis["floor_area_m2"] ** 0.5 / column_spacing) ** 2))
    
    # Calculate concrete volume estimate (simplified)
    slab_thickness = 0.2  # meters
    concrete_volume = analysis["total_area_m2"] * slab_thickness
    
    # Compile calculation results
    calculations = {
        "loads": load_result,
        "foundation_area_required_m2": round(foundation_area, 2),
        "bearing_capacity_assumed_kN_m2": bearing_capacity,
        "estimated_columns": columns_per_floor,
        "concrete_volume_m3": round(concrete_volume, 2),
        "calculation_method": "ACI 318 simplified"
    }
    
    return {
        "calculations": calculations,
        "current_phase": "calculated"
    }
