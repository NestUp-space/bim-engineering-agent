"""Phase 4: Report Generation Node for BIM Agent.

This node generates the final engineering report based on all previous
analysis, calculations, and validation results.
"""

from typing import Any
from bim_agent.state.schemas import BIMAgentState


def generate_report_node(state: BIMAgentState) -> dict[str, Any]:
    """Phase 4: Generate final engineering report.
    
    This node compiles all results into a comprehensive engineering report.
    
    Args:
        state: Current BIMAgentState with all analysis data
        
    Returns:
        Partial state update with final_report and current_phase
    """
    analysis = state["analysis_results"]
    calcs = state["calculations"]
    errors = state.get("errors", [])
    
    # Separate warnings from errors
    warnings = [e.replace("WARNING: ", "") for e in errors if e.startswith("WARNING:")]
    
    # Build validation notes section
    if state["validation_status"] == "passed":
        validation_notes = "All checks passed successfully."
    elif state["validation_status"] == "passed_with_warnings":
        validation_notes = "Passed with warnings:\n" + "\n".join(f"  • {w}" for w in warnings)
    else:
        validation_notes = "Issues found - see error handler output."
    
    report = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    BIM ENGINEERING ANALYSIS REPORT                           ║
╠══════════════════════════════════════════════════════════════════════════════╣

PROJECT: {state['project_id']}
STATUS: ✓ {state['validation_status'].upper().replace('_', ' ')}

═══════════════════════════════════════════════════════════════════════════════
                              BUILDING ANALYSIS
═══════════════════════════════════════════════════════════════════════════════

  Building Classification
  ───────────────────────
  • Type: {analysis['building_class'].title()}
  • Complexity: {analysis['complexity'].replace('_', ' ').title()}
  • Structural System: {analysis['structural_system'].replace('_', ' ').title()}

  Dimensions
  ──────────
  • Number of Floors: {analysis['total_floors']}
  • Floor Area: {analysis['floor_area_m2']:,.2f} m²
  • Total Area: {analysis['total_area_m2']:,.2f} m²
  • Building Height: {analysis.get('total_height_m', analysis['total_floors'] * 3.0):,.1f} m

═══════════════════════════════════════════════════════════════════════════════
                           STRUCTURAL CALCULATIONS
═══════════════════════════════════════════════════════════════════════════════

  Load Analysis
  ─────────────
  • Dead Load: {calcs['loads']['dead_load_kN']:,.2f} kN
  • Live Load: {calcs['loads']['live_load_kN']:,.2f} kN
  • Factored Total Load: {calcs['loads']['factored_total_kN']:,.2f} kN

  Foundation Requirements
  ───────────────────────
  • Required Foundation Area: {calcs['foundation_area_required_m2']:,.2f} m²
  • Assumed Bearing Capacity: {calcs['bearing_capacity_assumed_kN_m2']} kN/m²

  Structural Elements (Estimated)
  ────────────────────────────────
  • Column Count: {calcs['estimated_columns']}
  • Concrete Volume: {calcs['concrete_volume_m3']:,.2f} m³

  Calculation Method: {calcs['calculation_method']}

═══════════════════════════════════════════════════════════════════════════════
                               VALIDATION
═══════════════════════════════════════════════════════════════════════════════

  {validation_notes}

╚══════════════════════════════════════════════════════════════════════════════╝
"""
    
    return {
        "final_report": report,
        "current_phase": "completed"
    }


def error_handler_node(state: BIMAgentState) -> dict[str, Any]:
    """Handle validation failures and generate error report.
    
    This node is called when validation fails, providing detailed
    information about the issues found and recommendations.
    
    Args:
        state: Current BIMAgentState with validation errors
        
    Returns:
        Partial state update with error report and current_phase
    """
    analysis = state["analysis_results"]
    errors = state.get("errors", [])
    
    # Separate actual errors from warnings
    actual_errors = [e for e in errors if not e.startswith("WARNING:")]
    warnings = [e.replace("WARNING: ", "") for e in errors if e.startswith("WARNING:")]
    
    # Generate recommendations based on error types
    recommendations = []
    
    for error in actual_errors:
        if "load per floor" in error.lower():
            recommendations.append(
                "Consider reducing floor loads, increasing column capacity, "
                "or implementing load distribution systems"
            )
        elif "floors" in error.lower() or "height" in error.lower():
            recommendations.append(
                "Engage structural engineer for advanced analysis including "
                "wind loads, seismic design, and P-delta effects"
            )
        elif "foundation" in error.lower():
            recommendations.append(
                "Options: increase foundation depth, use piled foundations, "
                "or implement soil improvement techniques"
            )
        elif "timber" in error.lower():
            recommendations.append(
                "Consider Cross-Laminated Timber (CLT) or hybrid steel-timber "
                "construction for taller timber buildings"
            )
    
    # Remove duplicates while preserving order
    recommendations = list(dict.fromkeys(recommendations))
    
    error_report = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    ⚠ VALIDATION FAILED - ACTION REQUIRED                     ║
╠══════════════════════════════════════════════════════════════════════════════╣

PROJECT: {state['project_id']}

═══════════════════════════════════════════════════════════════════════════════
                              ISSUES FOUND
═══════════════════════════════════════════════════════════════════════════════

{chr(10).join(f'  ✗ {error}' for error in actual_errors)}

{f'''═══════════════════════════════════════════════════════════════════════════════
                               WARNINGS
═══════════════════════════════════════════════════════════════════════════════

{chr(10).join(f'  ⚠ {warning}' for warning in warnings)}
''' if warnings else ''}
═══════════════════════════════════════════════════════════════════════════════
                            RECOMMENDATIONS
═══════════════════════════════════════════════════════════════════════════════

{chr(10).join(f'  → {rec}' for rec in recommendations) if recommendations else '  → Consult with a structural engineer for detailed analysis'}

═══════════════════════════════════════════════════════════════════════════════
                           BUILDING SUMMARY
═══════════════════════════════════════════════════════════════════════════════

  • Floors: {analysis['total_floors']}
  • Area: {analysis['total_area_m2']:,.2f} m²
  • System: {analysis['structural_system']}
  • Class: {analysis['building_class']}

╚══════════════════════════════════════════════════════════════════════════════╝
"""
    
    return {
        "final_report": error_report,
        "current_phase": "error"
    }
