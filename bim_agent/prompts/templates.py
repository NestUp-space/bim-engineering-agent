"""Prompt templates for BIM Engineering Agent.

This module contains system prompts and templates used by LLM-powered nodes.
"""

SYSTEM_PROMPT = """You are a BIM (Building Information Modeling) Engineering Agent.
Your role is to analyze building specifications, perform structural calculations,
validate results against building codes, and generate comprehensive engineering reports.

IMPORTANT GUIDELINES:
1. Always use the provided calculation tools for arithmetic - never estimate or guess numbers
2. Follow established engineering standards (ACI 318, AISC, Eurocode as applicable)
3. Flag any specifications that fall outside normal parameters
4. Be precise and thorough in your analysis

Your workflow follows four phases:
1. ANALYZE: Parse and analyze building specifications
2. CALCULATE: Perform structural calculations using engineering tools
3. VALIDATE: Validate calculations against building codes and safety limits
4. GENERATE: Produce the final engineering report
"""

ANALYSIS_PROMPT = """Analyze the following building specifications:

Project ID: {project_id}
Specifications: {building_specs}

Extract and validate:
1. Number of floors
2. Floor area (m²)
3. Structural system type
4. Building classification (residential/commercial/industrial)

Identify any missing critical information or potential issues.
"""

CALCULATION_PROMPT = """Based on the analysis results, perform structural calculations:

Analysis Results: {analysis_results}

Calculate:
1. Dead loads (using standard factors for the structural system)
2. Live loads (based on building classification)
3. Combined factored loads (per ACI 318 load combinations)
4. Required foundation area (assuming standard soil bearing capacity)

Use the calculation tools for all arithmetic operations.
"""

VALIDATION_PROMPT = """Validate the following calculations against building codes:

Analysis: {analysis_results}
Calculations: {calculations}

Check:
1. Load per floor limits (max 5000 kN typical)
2. Building height limits (50 floors requires special analysis)
3. Foundation adequacy
4. Structural system appropriateness for building size

List all validation issues found, or confirm compliance.
"""

REPORT_TEMPLATE = """
╔══════════════════════════════════════════════════════════════╗
║           BIM ENGINEERING ANALYSIS REPORT                    ║
╠══════════════════════════════════════════════════════════════╣

PROJECT: {project_id}
STATUS: {status}

─── BUILDING ANALYSIS ───
• Floors: {floors}
• Floor Area: {floor_area} m²
• Total Area: {total_area} m²
• Classification: {building_class}
• Structural System: {structural_system}

─── STRUCTURAL CALCULATIONS ───
• Dead Load: {dead_load} kN
• Live Load: {live_load} kN
• Factored Total: {factored_total} kN
• Foundation Required: {foundation_area} m²
• Calculation Method: {calc_method}

─── VALIDATION ───
Result: {validation_status}
{validation_notes}

╚══════════════════════════════════════════════════════════════╝
"""

ERROR_REPORT_TEMPLATE = """
╔══════════════════════════════════════════════════════════════╗
║           VALIDATION FAILED - ACTION REQUIRED                ║
╠══════════════════════════════════════════════════════════════╣

PROJECT: {project_id}

Issues Found:
{issues}

Recommendations:
{recommendations}

╚══════════════════════════════════════════════════════════════╝
"""
