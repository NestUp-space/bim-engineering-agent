"""Routing utilities for BIM Agent workflow.

This module contains conditional edge functions that control the flow
between nodes based on state values.
"""

from typing import Literal
from bim_agent.state.schemas import BIMAgentState


def route_validation(state: BIMAgentState) -> Literal["generate_report", "error_handler"]:
    """Route based on validation results.
    
    After validation, determine whether to generate a success report
    or route to error handling based on validation status.
    
    Args:
        state: Current BIMAgentState with validation_status
        
    Returns:
        Next node name: 'generate_report' or 'error_handler'
    """
    if state["validation_status"] in ["passed", "passed_with_warnings"]:
        return "generate_report"
    return "error_handler"


def route_after_analysis(state: BIMAgentState) -> Literal["calculate", "error_handler"]:
    """Route based on analysis results.
    
    Check if analysis was successful before proceeding to calculations.
    
    Args:
        state: Current BIMAgentState with analysis_results
        
    Returns:
        Next node name: 'calculate' or 'error_handler'
    """
    analysis = state.get("analysis_results")
    
    if analysis is None:
        return "error_handler"
    
    if analysis.get("analyzed", False):
        return "calculate"
    
    return "error_handler"


def should_continue(state: BIMAgentState) -> bool:
    """Determine if the workflow should continue or stop.
    
    Used for potential human-in-the-loop interruptions.
    
    Args:
        state: Current BIMAgentState
        
    Returns:
        True if workflow should continue, False otherwise
    """
    # Check for critical errors that should stop processing
    errors = state.get("errors", [])
    critical_keywords = ["fatal", "critical", "cannot proceed"]
    
    for error in errors:
        if any(keyword in error.lower() for keyword in critical_keywords):
            return False
    
    return True
