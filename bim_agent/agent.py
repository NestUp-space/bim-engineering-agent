"""BIM Engineering Agent - Main Graph Definition.

This module defines the LangGraph workflow for the BIM Engineering Agent.
The agent follows a four-phase pipeline: Analyze → Calculate → Validate → Generate

Usage:
    from bim_agent.agent import graph
    
    result = graph.invoke({
        "project_id": "BIM-2025-001",
        "building_specs": {"floors": 10, "floor_area": 500},
        "messages": [],
        "errors": [],
        "validation_status": "",
        "current_phase": "initialized"
    })
    print(result["final_report"])
"""

from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

# Import state schema
from bim_agent.state.schemas import BIMAgentState

# Import nodes
from bim_agent.nodes.analyze import analyze_node
from bim_agent.nodes.calculate import calculate_node
from bim_agent.nodes.validate import validate_node
from bim_agent.nodes.generate import generate_report_node, error_handler_node

# Import routing
from bim_agent.utils.routing import route_validation


def create_bim_agent(use_checkpointer: bool = True) -> StateGraph:
    """Create and compile the BIM Engineering Agent graph.
    
    Args:
        use_checkpointer: Whether to use MemorySaver for state persistence
        
    Returns:
        Compiled StateGraph ready for invocation
    """
    # Initialize the graph builder with our state schema
    builder = StateGraph(BIMAgentState)
    
    # ========== ADD NODES ==========
    # Each node is a function that transforms state
    builder.add_node("analyze", analyze_node)
    builder.add_node("calculate", calculate_node)
    builder.add_node("validate", validate_node)
    builder.add_node("generate_report", generate_report_node)
    builder.add_node("error_handler", error_handler_node)
    
    # ========== DEFINE EDGES ==========
    # Linear flow: START → Analyze → Calculate → Validate
    builder.add_edge(START, "analyze")
    builder.add_edge("analyze", "calculate")
    builder.add_edge("calculate", "validate")
    
    # Conditional edge: Validate → Report (if passed) or Error (if failed)
    builder.add_conditional_edges(
        "validate",
        route_validation,
        {
            "generate_report": "generate_report",
            "error_handler": "error_handler"
        }
    )
    
    # Terminal edges
    builder.add_edge("generate_report", END)
    builder.add_edge("error_handler", END)
    
    # ========== COMPILE ==========
    if use_checkpointer:
        # MemorySaver enables conversation persistence and state recovery
        checkpointer = MemorySaver()
        return builder.compile(checkpointer=checkpointer)
    else:
        return builder.compile()


# Create the default graph instance
graph = create_bim_agent()


def run_analysis(
    project_id: str,
    building_specs: dict,
    thread_id: str = None
) -> dict:
    """Run a complete BIM analysis.
    
    Convenience function for running the agent with standard input.
    
    Args:
        project_id: Unique project identifier
        building_specs: Building specifications dictionary
        thread_id: Optional thread ID for conversation persistence
        
    Returns:
        Complete state after workflow execution
    """
    input_state = {
        "project_id": project_id,
        "building_specs": building_specs,
        "messages": [],
        "errors": [],
        "validation_status": "",
        "current_phase": "initialized",
        "analysis_results": None,
        "calculations": None,
        "final_report": None
    }
    
    config = {}
    if thread_id:
        config["configurable"] = {"thread_id": thread_id}
    
    return graph.invoke(input_state, config)


async def run_analysis_async(
    project_id: str,
    building_specs: dict,
    thread_id: str = None
) -> dict:
    """Run a complete BIM analysis asynchronously.
    
    Args:
        project_id: Unique project identifier
        building_specs: Building specifications dictionary
        thread_id: Optional thread ID for conversation persistence
        
    Returns:
        Complete state after workflow execution
    """
    input_state = {
        "project_id": project_id,
        "building_specs": building_specs,
        "messages": [],
        "errors": [],
        "validation_status": "",
        "current_phase": "initialized",
        "analysis_results": None,
        "calculations": None,
        "final_report": None
    }
    
    config = {}
    if thread_id:
        config["configurable"] = {"thread_id": thread_id}
    
    return await graph.ainvoke(input_state, config)


async def stream_analysis(
    project_id: str,
    building_specs: dict
):
    """Stream analysis results as they're generated.
    
    Yields state updates after each node execution.
    
    Args:
        project_id: Unique project identifier
        building_specs: Building specifications dictionary
        
    Yields:
        State updates from each node
    """
    input_state = {
        "project_id": project_id,
        "building_specs": building_specs,
        "messages": [],
        "errors": [],
        "validation_status": "",
        "current_phase": "initialized",
        "analysis_results": None,
        "calculations": None,
        "final_report": None
    }
    
    async for event in graph.astream(input_state):
        yield event


# ========== MAIN ENTRY POINT ==========
if __name__ == "__main__":
    # Example usage
    print("=" * 60)
    print("BIM ENGINEERING AGENT - Example Run")
    print("=" * 60)
    
    # Test case 1: Valid building (should pass)
    print("\n--- Test 1: Standard Commercial Building ---")
    result = run_analysis(
        project_id="BIM-2025-001",
        building_specs={
            "floors": 10,
            "floor_area": 500,
            "system": "steel_frame"
        }
    )
    print(result["final_report"])
    
    # Test case 2: Building that exceeds limits (should fail)
    print("\n--- Test 2: Oversized Building (Should Fail) ---")
    result = run_analysis(
        project_id="BIM-2025-002",
        building_specs={
            "floors": 60,
            "floor_area": 1000,
            "system": "reinforced_concrete"
        }
    )
    print(result["final_report"])
    
    # Test case 3: Small residential building
    print("\n--- Test 3: Small Residential Building ---")
    result = run_analysis(
        project_id="BIM-2025-003",
        building_specs={
            "floors": 3,
            "floor_area": 150,
            "system": "timber"
        }
    )
    print(result["final_report"])
