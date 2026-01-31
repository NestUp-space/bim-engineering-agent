"""Phase 3: Validation Node for BIM Agent.

This node validates calculations against building codes and engineering limits.
It checks for compliance and flags any issues that require attention.
"""

from typing import Any
from bim_agent.state.schemas import BIMAgentState


# Engineering limits and thresholds
MAX_LOAD_PER_FLOOR_KN = 5000  # Maximum load per floor in kN
MAX_FLOORS_STANDARD = 50  # Floors above this require special analysis
MAX_HEIGHT_M = 200  # Maximum building height in meters
MIN_FOUNDATION_RATIO = 0.8  # Minimum foundation area ratio
MAX_CONCRETE_VOLUME_PER_FLOOR = 500  # m³ per floor threshold


def validate_node(state: BIMAgentState) -> dict[str, Any]:
    """Phase 3: Validate calculations against building codes.
    
    This node performs comprehensive validation checks against
    engineering standards and building code requirements.
    
    Args:
        state: Current BIMAgentState containing analysis_results and calculations
        
    Returns:
        Partial state update with validation_status, errors, and current_phase
    """
    calcs = state["calculations"]
    analysis = state["analysis_results"]
    
    # Collect validation issues
    issues = []
    warnings = []
    
    # === CHECK 1: Load per floor limits ===
    load_per_floor = calcs["loads"]["factored_total_kN"] / analysis["total_floors"]
    if load_per_floor > MAX_LOAD_PER_FLOOR_KN:
        issues.append(
            f"Load per floor ({load_per_floor:.0f} kN) exceeds maximum limit "
            f"of {MAX_LOAD_PER_FLOOR_KN} kN"
        )
    elif load_per_floor > MAX_LOAD_PER_FLOOR_KN * 0.9:
        warnings.append(
            f"Load per floor ({load_per_floor:.0f} kN) is approaching limit"
        )
    
    # === CHECK 2: Building height limits ===
    if analysis["total_floors"] > MAX_FLOORS_STANDARD:
        issues.append(
            f"Building exceeds {MAX_FLOORS_STANDARD} floors - "
            "requires special structural analysis and wind load considerations"
        )
    
    total_height = analysis.get("total_height_m", analysis["total_floors"] * 3.0)
    if total_height > MAX_HEIGHT_M:
        issues.append(
            f"Building height ({total_height:.0f}m) exceeds {MAX_HEIGHT_M}m - "
            "requires advanced structural analysis"
        )
    
    # === CHECK 3: Foundation adequacy ===
    foundation_area = calcs["foundation_area_required_m2"]
    building_footprint = analysis["floor_area_m2"]
    foundation_ratio = building_footprint / foundation_area if foundation_area > 0 else 0
    
    if foundation_ratio < MIN_FOUNDATION_RATIO:
        issues.append(
            f"Foundation area ratio ({foundation_ratio:.2f}) below minimum "
            f"({MIN_FOUNDATION_RATIO}) - consider deeper foundations or soil improvement"
        )
    
    # === CHECK 4: Structural system appropriateness ===
    system = analysis["structural_system"]
    floors = analysis["total_floors"]
    
    if system == "timber" and floors > 6:
        issues.append(
            f"Timber structure ({floors} floors) exceeds typical limit - "
            "consider mass timber with special engineering"
        )
    elif system == "reinforced_concrete" and floors > 60:
        warnings.append(
            "High-rise concrete structure - consider composite design"
        )
    
    # === CHECK 5: Material volume reasonableness ===
    concrete_per_floor = calcs["concrete_volume_m3"] / analysis["total_floors"]
    if concrete_per_floor > MAX_CONCRETE_VOLUME_PER_FLOOR:
        warnings.append(
            f"High concrete volume per floor ({concrete_per_floor:.0f} m³) - "
            "verify structural efficiency"
        )
    
    # Determine final status
    if len(issues) > 0:
        status = "failed"
    elif len(warnings) > 0:
        status = "passed_with_warnings"
    else:
        status = "passed"
    
    # Add warnings to errors list for tracking (prefixed)
    all_notes = issues + [f"WARNING: {w}" for w in warnings]
    
    return {
        "validation_status": status,
        "errors": all_notes if all_notes else [],
        "current_phase": "validated"
    }
