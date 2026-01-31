"""Engineering calculator tools for BIM Agent.

This module provides safe mathematical calculation tools that execute
actual Python code rather than relying on LLM estimation.
"""

import math
from langchain_core.tools import tool


@tool
def engineering_calculator(expression: str) -> dict:
    """Execute engineering calculations safely.
    
    Evaluates mathematical expressions using a restricted set of
    safe operations. No arbitrary code execution.
    
    Args:
        expression: Mathematical expression (e.g., "1.4 * 500 + 1.6 * 300")
    
    Supports:
        - Basic: +, -, *, /, **, %
        - Functions: sqrt, sin, cos, tan, asin, acos, atan, log, log10, exp
        - Constants: pi, e
        - Utilities: abs, round, min, max, ceil, floor
    
    Returns:
        Dictionary with expression, result, and status
    """
    # Define safe operations
    safe_dict = {
        # Math functions
        'sqrt': math.sqrt,
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'asin': math.asin,
        'acos': math.acos,
        'atan': math.atan,
        'atan2': math.atan2,
        'log': math.log,
        'log10': math.log10,
        'exp': math.exp,
        'pow': pow,
        
        # Constants
        'pi': math.pi,
        'e': math.e,
        
        # Utilities
        'abs': abs,
        'round': round,
        'min': min,
        'max': max,
        'ceil': math.ceil,
        'floor': math.floor,
        
        # Hyperbolic functions
        'sinh': math.sinh,
        'cosh': math.cosh,
        'tanh': math.tanh,
        
        # Degree/radian conversion
        'radians': math.radians,
        'degrees': math.degrees,
    }
    
    try:
        # Parse and evaluate safely (no builtins)
        result = eval(expression, {"__builtins__": {}}, safe_dict)
        
        # Format result
        if isinstance(result, float):
            # Avoid floating point display issues
            formatted = round(result, 10)
            # Remove trailing zeros for cleaner display
            if formatted == int(formatted):
                formatted = int(formatted)
        else:
            formatted = result
        
        return {
            "expression": expression,
            "result": formatted,
            "status": "success"
        }
    except ZeroDivisionError:
        return {
            "expression": expression,
            "error": "Division by zero",
            "status": "failed"
        }
    except ValueError as e:
        return {
            "expression": expression,
            "error": f"Math domain error: {str(e)}",
            "status": "failed"
        }
    except SyntaxError:
        return {
            "expression": expression,
            "error": "Invalid expression syntax",
            "status": "failed"
        }
    except Exception as e:
        return {
            "expression": expression,
            "error": str(e),
            "status": "failed"
        }


@tool
def beam_moment_calculator(
    span_m: float,
    load_kn_per_m: float,
    support_type: str = "simply_supported"
) -> dict:
    """Calculate maximum bending moment and shear for a beam.
    
    Uses standard structural engineering formulas for uniformly
    distributed loads on different support conditions.
    
    Args:
        span_m: Beam span length in meters
        load_kn_per_m: Uniformly distributed load in kN/m
        support_type: Support condition:
            - 'simply_supported': Pin-roller supports
            - 'cantilever': Fixed at one end, free at other
            - 'fixed_both_ends': Fixed at both ends
            - 'propped_cantilever': Fixed one end, pin other
    
    Returns:
        Dictionary with moment, shear, and deflection calculations
    """
    w = load_kn_per_m  # Load
    L = span_m         # Span
    
    # Assume E*I for deflection (typical concrete beam)
    # E = 25 GPa (concrete), I estimated for typical section
    EI = 25e6 * 0.001  # kN·m² (approximate for 300×500 beam)
    
    if support_type == "simply_supported":
        max_moment = (w * L**2) / 8
        max_shear = (w * L) / 2
        max_deflection = (5 * w * L**4) / (384 * EI)
        formula_moment = "M_max = wL²/8"
        formula_shear = "V_max = wL/2"
        moment_location = "at midspan"
        
    elif support_type == "cantilever":
        max_moment = (w * L**2) / 2
        max_shear = w * L
        max_deflection = (w * L**4) / (8 * EI)
        formula_moment = "M_max = wL²/2"
        formula_shear = "V_max = wL"
        moment_location = "at fixed support"
        
    elif support_type == "fixed_both_ends":
        max_moment = (w * L**2) / 12  # At supports
        midspan_moment = (w * L**2) / 24  # At midspan (positive)
        max_shear = (w * L) / 2
        max_deflection = (w * L**4) / (384 * EI)
        formula_moment = "M_max = wL²/12 (at supports)"
        formula_shear = "V_max = wL/2"
        moment_location = "at supports (negative)"
        
        return {
            "span_m": span_m,
            "load_kn_per_m": load_kn_per_m,
            "support_type": support_type,
            "max_moment_kNm": round(max_moment, 2),
            "midspan_moment_kNm": round(midspan_moment, 2),
            "max_shear_kN": round(max_shear, 2),
            "max_deflection_mm": round(max_deflection * 1000, 2),
            "formula_moment": formula_moment,
            "formula_shear": formula_shear,
            "moment_location": moment_location
        }
        
    elif support_type == "propped_cantilever":
        max_moment = (w * L**2) / 8  # At fixed end (approximate)
        max_shear = (5 * w * L) / 8  # At fixed end
        max_deflection = (w * L**4) / (185 * EI)
        formula_moment = "M_max ≈ wL²/8"
        formula_shear = "V_max = 5wL/8"
        moment_location = "at fixed support"
        
    else:
        return {"error": f"Unknown support type: {support_type}"}
    
    # Deflection limit check (L/360 for typical floors)
    deflection_limit = L * 1000 / 360  # mm
    deflection_ok = max_deflection * 1000 <= deflection_limit
    
    return {
        "span_m": span_m,
        "load_kn_per_m": load_kn_per_m,
        "support_type": support_type,
        "max_moment_kNm": round(max_moment, 2),
        "max_shear_kN": round(max_shear, 2),
        "max_deflection_mm": round(max_deflection * 1000, 2),
        "deflection_limit_mm": round(deflection_limit, 2),
        "deflection_check": "OK" if deflection_ok else "EXCEEDS L/360",
        "formula_moment": formula_moment,
        "formula_shear": formula_shear,
        "moment_location": moment_location
    }


@tool
def concrete_beam_design(
    moment_kNm: float,
    beam_width_mm: float = 300,
    beam_depth_mm: float = 500,
    concrete_grade: str = "C30",
    steel_grade: str = "500"
) -> dict:
    """Design reinforced concrete beam for given moment.
    
    Simplified design per ACI 318 or similar codes.
    
    Args:
        moment_kNm: Design moment in kN·m
        beam_width_mm: Beam width in mm
        beam_depth_mm: Beam total depth in mm
        concrete_grade: Concrete grade (C20, C25, C30, C35, C40)
        steel_grade: Steel yield strength in MPa (400, 500, 600)
    
    Returns:
        Dictionary with reinforcement requirements
    """
    # Material properties
    fc_values = {"C20": 20, "C25": 25, "C30": 30, "C35": 35, "C40": 40}
    fc = fc_values.get(concrete_grade, 30)  # MPa
    fy = int(steel_grade)  # MPa
    
    # Dimensions in meters
    b = beam_width_mm / 1000  # m
    h = beam_depth_mm / 1000  # m
    d = h - 0.05  # Effective depth (50mm cover assumed)
    
    # Design moment in N·m
    Mu = moment_kNm * 1000  # N·m -> kN·mm conversion handled
    
    # Simplified rectangular stress block (ACI 318)
    # Mu = 0.9 * As * fy * (d - a/2)
    # a = As * fy / (0.85 * fc * b)
    
    # Solve for required steel area (iterative simplified)
    # First estimate: assume lever arm ≈ 0.9d
    As_estimate = Mu * 1e6 / (0.9 * fy * 0.9 * d * 1000)  # mm²
    
    # Refine
    a = As_estimate * fy / (0.85 * fc * b * 1000)  # mm
    As_required = Mu * 1e6 / (0.9 * fy * (d * 1000 - a/2))  # mm²
    
    # Minimum steel (ACI 318)
    As_min = max(
        0.25 * math.sqrt(fc) / fy * b * d * 1e6,
        1.4 / fy * b * d * 1e6
    )
    
    # Maximum steel (tension-controlled limit)
    rho_max = 0.85 * 0.85 * fc / fy * 0.375  # Simplified
    As_max = rho_max * b * d * 1e6
    
    # Final required area
    As_final = max(As_required, As_min)
    
    # Suggest bar configuration
    bar_areas = {10: 78.5, 12: 113, 16: 201, 20: 314, 25: 491, 32: 804}
    
    suggested_bars = []
    for bar_dia, bar_area in sorted(bar_areas.items(), reverse=True):
        num_bars = math.ceil(As_final / bar_area)
        if num_bars >= 2 and num_bars <= 6:
            total_area = num_bars * bar_area
            suggested_bars.append({
                "configuration": f"{num_bars}Ø{bar_dia}",
                "area_provided_mm2": round(total_area, 1),
                "utilization_percent": round(As_final / total_area * 100, 1)
            })
    
    return {
        "design_moment_kNm": moment_kNm,
        "beam_dimensions_mm": f"{beam_width_mm} × {beam_depth_mm}",
        "effective_depth_mm": round(d * 1000, 1),
        "concrete_grade": concrete_grade,
        "steel_grade": f"fy = {fy} MPa",
        "As_required_mm2": round(As_final, 1),
        "As_minimum_mm2": round(As_min, 1),
        "As_maximum_mm2": round(As_max, 1),
        "reinforcement_ratio_percent": round(As_final / (b * d * 1e6) * 100, 3),
        "suggested_configurations": suggested_bars[:3],
        "design_code": "ACI 318 (simplified)"
    }


@tool
def unit_converter(
    value: float,
    from_unit: str,
    to_unit: str
) -> dict:
    """Convert between common engineering units.
    
    Args:
        value: Numeric value to convert
        from_unit: Source unit
        to_unit: Target unit
    
    Supported conversions:
        - Length: m, cm, mm, in, ft, yd
        - Area: m2, cm2, mm2, ft2, in2
        - Volume: m3, cm3, L, gal, ft3
        - Force: N, kN, MN, lbf, kip
        - Pressure: Pa, kPa, MPa, psi, psf
        - Mass: kg, g, lb, ton
    
    Returns:
        Dictionary with converted value
    """
    # Conversion factors to SI base units
    conversions = {
        # Length -> meters
        "m": 1.0, "cm": 0.01, "mm": 0.001,
        "in": 0.0254, "ft": 0.3048, "yd": 0.9144,
        
        # Area -> m²
        "m2": 1.0, "cm2": 1e-4, "mm2": 1e-6,
        "ft2": 0.0929, "in2": 6.452e-4,
        
        # Volume -> m³
        "m3": 1.0, "cm3": 1e-6, "L": 0.001,
        "gal": 0.00379, "ft3": 0.0283,
        
        # Force -> N
        "N": 1.0, "kN": 1000, "MN": 1e6,
        "lbf": 4.448, "kip": 4448,
        
        # Pressure -> Pa
        "Pa": 1.0, "kPa": 1000, "MPa": 1e6,
        "psi": 6895, "psf": 47.88,
        
        # Mass -> kg
        "kg": 1.0, "g": 0.001, "lb": 0.4536,
        "ton": 1000, "tonne": 1000,
    }
    
    # Determine unit categories
    length_units = {"m", "cm", "mm", "in", "ft", "yd"}
    area_units = {"m2", "cm2", "mm2", "ft2", "in2"}
    volume_units = {"m3", "cm3", "L", "gal", "ft3"}
    force_units = {"N", "kN", "MN", "lbf", "kip"}
    pressure_units = {"Pa", "kPa", "MPa", "psi", "psf"}
    mass_units = {"kg", "g", "lb", "ton", "tonne"}
    
    def get_category(unit):
        if unit in length_units: return "length"
        if unit in area_units: return "area"
        if unit in volume_units: return "volume"
        if unit in force_units: return "force"
        if unit in pressure_units: return "pressure"
        if unit in mass_units: return "mass"
        return None
    
    from_cat = get_category(from_unit)
    to_cat = get_category(to_unit)
    
    if from_cat is None:
        return {"error": f"Unknown unit: {from_unit}"}
    if to_cat is None:
        return {"error": f"Unknown unit: {to_unit}"}
    if from_cat != to_cat:
        return {"error": f"Cannot convert {from_cat} ({from_unit}) to {to_cat} ({to_unit})"}
    
    # Convert: value -> SI -> target
    si_value = value * conversions[from_unit]
    result = si_value / conversions[to_unit]
    
    return {
        "original": f"{value} {from_unit}",
        "converted": f"{round(result, 6)} {to_unit}",
        "value": round(result, 6),
        "conversion_factor": round(conversions[from_unit] / conversions[to_unit], 6)
    }
