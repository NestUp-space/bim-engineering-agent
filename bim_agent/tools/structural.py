"""Structural calculation tools for BIM Agent.

This module provides engineering calculation tools for structural analysis.
All calculations use actual Python arithmetic to ensure accuracy.
"""

from langchain_core.tools import tool


@tool
def calculate_structural_load(area_m2: float, floors: int, load_type: str) -> dict:
    """Calculate structural loads using engineering formulas.
    
    Uses standard load factors per building codes (ACI 318, ASCE 7).
    
    Args:
        area_m2: Total floor area in square meters
        floors: Number of floors
        load_type: Type of load - 'dead', 'live', or 'combined'
        
    Returns:
        Dictionary with calculated loads in kilonewtons
    """
    # Standard load factors (kN/m²)
    # Dead load: self-weight of structure, finishes, permanent fixtures
    dead_load_factor = 1.4  # kN/m² typical for reinforced concrete
    
    # Live load: occupancy loads based on building type
    # Commercial/office buildings typically use 2.0-2.4 kN/m²
    live_load_factor = 2.0  # kN/m² for office buildings
    
    # Calculate total area
    total_area = area_m2 * floors
    
    # Calculate unfactored loads
    dead_load = total_area * dead_load_factor
    live_load = total_area * live_load_factor
    
    if load_type == "dead":
        return {
            "load_kN": round(dead_load, 2),
            "type": "dead",
            "load_factor_used": dead_load_factor,
            "total_area_m2": total_area
        }
    elif load_type == "live":
        return {
            "load_kN": round(live_load, 2),
            "type": "live",
            "load_factor_used": live_load_factor,
            "total_area_m2": total_area
        }
    else:  # combined with safety factors per ACI 318
        # U = 1.2D + 1.6L (primary load combination)
        factored_load = 1.2 * dead_load + 1.6 * live_load
        return {
            "dead_load_kN": round(dead_load, 2),
            "live_load_kN": round(live_load, 2),
            "factored_total_kN": round(factored_load, 2),
            "type": "combined",
            "load_combination": "1.2D + 1.6L",
            "total_area_m2": total_area
        }


@tool
def calculate_column_load(
    tributary_area_m2: float,
    floors_above: int,
    dead_load_kN_m2: float = 1.4,
    live_load_kN_m2: float = 2.0
) -> dict:
    """Calculate axial load on a column.
    
    Args:
        tributary_area_m2: Tributary area supported by the column
        floors_above: Number of floors supported
        dead_load_kN_m2: Dead load per square meter (default: 1.4)
        live_load_kN_m2: Live load per square meter (default: 2.0)
        
    Returns:
        Dictionary with column load calculations
    """
    # Calculate loads
    total_tributary = tributary_area_m2 * floors_above
    dead_load = total_tributary * dead_load_kN_m2
    live_load = total_tributary * live_load_kN_m2
    
    # Apply live load reduction for multiple floors (ASCE 7)
    # KLL = 4 for interior columns
    influence_area = tributary_area_m2 * 4
    if influence_area > 37.2:  # 400 sq ft threshold
        reduction_factor = max(0.5, 0.25 + 4.57 / (influence_area ** 0.5))
        reduced_live_load = live_load * reduction_factor
    else:
        reduction_factor = 1.0
        reduced_live_load = live_load
    
    # Factored load
    factored_load = 1.2 * dead_load + 1.6 * reduced_live_load
    
    return {
        "tributary_area_m2": tributary_area_m2,
        "floors_supported": floors_above,
        "dead_load_kN": round(dead_load, 2),
        "live_load_unreduced_kN": round(live_load, 2),
        "live_load_reduced_kN": round(reduced_live_load, 2),
        "live_load_reduction_factor": round(reduction_factor, 3),
        "factored_axial_load_kN": round(factored_load, 2)
    }


@tool
def calculate_wind_load(
    building_height_m: float,
    building_width_m: float,
    wind_speed_m_s: float = 40,
    exposure_category: str = "B"
) -> dict:
    """Calculate wind load on building face.
    
    Simplified calculation based on ASCE 7 principles.
    
    Args:
        building_height_m: Building height in meters
        building_width_m: Building width (perpendicular to wind) in meters
        wind_speed_m_s: Basic wind speed in m/s (default: 40 m/s)
        exposure_category: Terrain exposure - 'B' (urban), 'C' (open), 'D' (coastal)
        
    Returns:
        Dictionary with wind load calculations
    """
    # Exposure coefficients (simplified)
    exposure_coefficients = {
        "B": 0.85,  # Urban/suburban
        "C": 1.0,   # Open terrain
        "D": 1.15   # Coastal
    }
    
    Kz = exposure_coefficients.get(exposure_category, 1.0)
    
    # Velocity pressure: qz = 0.613 * Kz * V^2 (in Pa, with V in m/s)
    velocity_pressure_Pa = 0.613 * Kz * (wind_speed_m_s ** 2)
    velocity_pressure_kPa = velocity_pressure_Pa / 1000
    
    # Pressure coefficient for windward wall (simplified)
    Cp = 0.8
    
    # Wind pressure
    wind_pressure_kPa = velocity_pressure_kPa * Cp
    
    # Total wind force on building face
    facade_area = building_height_m * building_width_m
    total_force_kN = wind_pressure_kPa * facade_area
    
    # Base overturning moment
    centroid_height = building_height_m * 0.6  # Approximate
    overturning_moment_kNm = total_force_kN * centroid_height
    
    return {
        "building_height_m": building_height_m,
        "building_width_m": building_width_m,
        "wind_speed_m_s": wind_speed_m_s,
        "exposure_category": exposure_category,
        "velocity_pressure_kPa": round(velocity_pressure_kPa, 3),
        "wind_pressure_kPa": round(wind_pressure_kPa, 3),
        "facade_area_m2": round(facade_area, 2),
        "total_wind_force_kN": round(total_force_kN, 2),
        "base_overturning_moment_kNm": round(overturning_moment_kNm, 2)
    }


@tool
def calculate_seismic_base_shear(
    building_weight_kN: float,
    site_class: str = "D",
    seismic_design_category: str = "C",
    building_height_m: float = 30,
    structural_system: str = "moment_frame"
) -> dict:
    """Calculate seismic base shear (simplified equivalent lateral force method).
    
    Based on ASCE 7 equivalent lateral force procedure.
    
    Args:
        building_weight_kN: Total building seismic weight
        site_class: Soil site class - 'A' to 'F' (default: 'D')
        seismic_design_category: SDC - 'A' to 'F' (default: 'C')
        building_height_m: Building height
        structural_system: 'moment_frame', 'braced_frame', 'shear_wall'
        
    Returns:
        Dictionary with seismic calculations
    """
    # Response modification coefficients (R)
    r_factors = {
        "moment_frame": 8.0,
        "braced_frame": 6.0,
        "shear_wall": 5.0
    }
    R = r_factors.get(structural_system, 5.0)
    
    # Importance factor (assume normal occupancy)
    Ie = 1.0
    
    # Simplified spectral acceleration (site-dependent)
    # These are representative values - actual design requires site-specific data
    sds_values = {
        "A": 0.25, "B": 0.40, "C": 0.55, "D": 0.70, "E": 0.85, "F": 1.0
    }
    Sds = sds_values.get(site_class, 0.70)
    
    # Seismic response coefficient
    Cs = Sds / (R / Ie)
    
    # Minimum Cs
    Cs = max(Cs, 0.044 * Sds * Ie)
    Cs = max(Cs, 0.01)
    
    # Base shear
    base_shear_kN = Cs * building_weight_kN
    
    return {
        "building_weight_kN": building_weight_kN,
        "site_class": site_class,
        "R_factor": R,
        "importance_factor": Ie,
        "spectral_acceleration_Sds": Sds,
        "seismic_coefficient_Cs": round(Cs, 4),
        "base_shear_kN": round(base_shear_kN, 2),
        "base_shear_percent": round(Cs * 100, 2)
    }
