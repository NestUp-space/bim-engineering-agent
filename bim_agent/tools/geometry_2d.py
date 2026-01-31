"""2D geometry tools for BIM Agent using Shapely.

This module provides 2D geometry operations for floor plans, 
collision detection, and spatial analysis.
"""

from langchain_core.tools import tool
from shapely import Polygon, Point, box, LineString
from shapely.validation import explain_validity
from shapely.ops import unary_union
from typing import List


@tool
def calculate_room_area(coordinates: list) -> dict:
    """Calculate area and perimeter of a room from corner coordinates.
    
    Args:
        coordinates: List of [x, y] coordinate pairs defining room corners
                    e.g., [[0, 0], [10, 0], [10, 8], [0, 8]]
    
    Returns:
        Dictionary with area, perimeter, and centroid
    """
    if len(coordinates) < 3:
        return {"error": "At least 3 coordinates required to form a polygon"}
    
    polygon = Polygon(coordinates)
    
    if not polygon.is_valid:
        return {"error": f"Invalid polygon: {explain_validity(polygon)}"}
    
    return {
        "area_m2": round(polygon.area, 2),
        "perimeter_m": round(polygon.length, 2),
        "centroid": [round(polygon.centroid.x, 2), round(polygon.centroid.y, 2)],
        "is_convex": polygon.convex_hull.area == polygon.area,
        "bounds": {
            "min_x": round(polygon.bounds[0], 2),
            "min_y": round(polygon.bounds[1], 2),
            "max_x": round(polygon.bounds[2], 2),
            "max_y": round(polygon.bounds[3], 2)
        }
    }


@tool
def check_element_collision(element1_coords: list, element2_coords: list) -> dict:
    """Check if two building elements collide or overlap.
    
    Args:
        element1_coords: Coordinates of first element (polygon corners)
        element2_coords: Coordinates of second element (polygon corners)
    
    Returns:
        Dictionary with collision status and overlap details
    """
    poly1 = Polygon(element1_coords)
    poly2 = Polygon(element2_coords)
    
    if not poly1.is_valid:
        return {"error": f"Element 1 invalid: {explain_validity(poly1)}"}
    if not poly2.is_valid:
        return {"error": f"Element 2 invalid: {explain_validity(poly2)}"}
    
    if poly1.intersects(poly2):
        intersection = poly1.intersection(poly2)
        
        # Determine collision type
        if poly1.contains(poly2) or poly2.contains(poly1):
            collision_type = "containment"
        elif intersection.area > 0:
            collision_type = "overlap"
        else:
            collision_type = "touching"
        
        return {
            "collision": True,
            "collision_type": collision_type,
            "overlap_area_m2": round(intersection.area, 4),
            "overlap_percentage": round(intersection.area / min(poly1.area, poly2.area) * 100, 2),
            "recommendation": "Adjust element positions to resolve clash"
        }
    
    return {
        "collision": False,
        "clearance_m": round(poly1.distance(poly2), 4),
        "closest_points": {
            "element1": list(poly1.centroid.coords[0]),
            "element2": list(poly2.centroid.coords[0])
        }
    }


@tool
def create_setback_zone(building_coords: list, setback_distance: float) -> dict:
    """Create a setback/buffer zone around a building footprint.
    
    Used for zoning compliance and site planning.
    
    Args:
        building_coords: Building footprint coordinates
        setback_distance: Required setback distance in meters
    
    Returns:
        Dictionary with setback zone calculations
    """
    building = Polygon(building_coords)
    
    if not building.is_valid:
        return {"error": f"Invalid building polygon: {explain_validity(building)}"}
    
    # Create outer setback zone (buffer outward)
    setback_zone = building.buffer(setback_distance)
    
    # Create buildable area (buffer inward)
    buildable_area = building.buffer(-setback_distance)
    
    result = {
        "original_area_m2": round(building.area, 2),
        "with_setback_area_m2": round(setback_zone.area, 2),
        "setback_zone_area_m2": round(setback_zone.area - building.area, 2),
        "setback_distance_m": setback_distance
    }
    
    # Check if buildable area exists (setback might consume entire footprint)
    if buildable_area.is_valid and not buildable_area.is_empty:
        result["buildable_area_m2"] = round(buildable_area.area, 2)
        result["buildable_percentage"] = round(buildable_area.area / building.area * 100, 2)
    else:
        result["buildable_area_m2"] = 0
        result["buildable_percentage"] = 0
        result["warning"] = "Setback distance too large - no buildable area remains"
    
    return result


@tool
def calculate_floor_plan_metrics(
    rooms: List[dict],
    building_boundary: list
) -> dict:
    """Calculate floor plan efficiency and metrics.
    
    Args:
        rooms: List of room dictionaries with 'name' and 'coordinates' keys
        building_boundary: Coordinates of the building perimeter
    
    Returns:
        Dictionary with floor plan metrics
    """
    building = Polygon(building_boundary)
    
    if not building.is_valid:
        return {"error": f"Invalid building boundary: {explain_validity(building)}"}
    
    room_polygons = []
    room_metrics = []
    
    for room in rooms:
        try:
            room_poly = Polygon(room["coordinates"])
            if room_poly.is_valid:
                room_polygons.append(room_poly)
                room_metrics.append({
                    "name": room.get("name", "unnamed"),
                    "area_m2": round(room_poly.area, 2),
                    "perimeter_m": round(room_poly.length, 2)
                })
        except Exception as e:
            room_metrics.append({
                "name": room.get("name", "unnamed"),
                "error": str(e)
            })
    
    # Calculate total programmed area
    if room_polygons:
        total_room_area = sum(p.area for p in room_polygons)
        combined_rooms = unary_union(room_polygons)
        actual_used_area = combined_rooms.area
    else:
        total_room_area = 0
        actual_used_area = 0
    
    gross_area = building.area
    circulation_area = gross_area - actual_used_area
    
    return {
        "gross_floor_area_m2": round(gross_area, 2),
        "net_usable_area_m2": round(actual_used_area, 2),
        "circulation_area_m2": round(circulation_area, 2),
        "efficiency_ratio": round(actual_used_area / gross_area * 100, 2) if gross_area > 0 else 0,
        "room_count": len(room_polygons),
        "rooms": room_metrics
    }


@tool
def create_grid_layout(
    boundary_coords: list,
    grid_spacing_x: float,
    grid_spacing_y: float
) -> dict:
    """Create a structural grid layout within a boundary.
    
    Args:
        boundary_coords: Boundary polygon coordinates
        grid_spacing_x: Grid spacing in X direction (meters)
        grid_spacing_y: Grid spacing in Y direction (meters)
    
    Returns:
        Dictionary with grid points and lines
    """
    boundary = Polygon(boundary_coords)
    
    if not boundary.is_valid:
        return {"error": f"Invalid boundary: {explain_validity(boundary)}"}
    
    min_x, min_y, max_x, max_y = boundary.bounds
    
    # Generate grid points
    grid_points = []
    x = min_x
    while x <= max_x:
        y = min_y
        while y <= max_y:
            point = Point(x, y)
            if boundary.contains(point) or boundary.touches(point):
                grid_points.append([round(x, 2), round(y, 2)])
            y += grid_spacing_y
        x += grid_spacing_x
    
    # Generate grid lines (for visualization)
    x_lines = []
    x = min_x
    while x <= max_x:
        line = LineString([(x, min_y), (x, max_y)])
        clipped = line.intersection(boundary)
        if not clipped.is_empty:
            x_lines.append({
                "x": round(x, 2),
                "length_m": round(clipped.length, 2)
            })
        x += grid_spacing_x
    
    y_lines = []
    y = min_y
    while y <= max_y:
        line = LineString([(min_x, y), (max_x, y)])
        clipped = line.intersection(boundary)
        if not clipped.is_empty:
            y_lines.append({
                "y": round(y, 2),
                "length_m": round(clipped.length, 2)
            })
        y += grid_spacing_y
    
    return {
        "grid_spacing": {"x": grid_spacing_x, "y": grid_spacing_y},
        "grid_points_count": len(grid_points),
        "grid_points": grid_points,
        "x_grid_lines": len(x_lines),
        "y_grid_lines": len(y_lines),
        "potential_column_locations": len(grid_points)
    }
