"""3D geometry tools for BIM Agent using Trimesh.

This module provides 3D geometry operations for building elements,
mesh analysis, and model export.
"""

from langchain_core.tools import tool
import numpy as np

# Try to import trimesh, provide fallback if not available
try:
    import trimesh
    TRIMESH_AVAILABLE = True
except ImportError:
    TRIMESH_AVAILABLE = False


@tool
def create_building_element(
    element_type: str,
    dimensions: dict,
    export_path: str = None
) -> dict:
    """Create a 3D building element and optionally export to file.
    
    Args:
        element_type: Type - 'column', 'beam', 'slab', 'wall', 'box'
        dimensions: Dict with dimensions in meters:
            - column: radius, height
            - beam: length, width, depth
            - slab: length, width, thickness
            - wall: length, thickness, height
            - box: length, width, height
        export_path: Optional file path for export (.obj, .stl, .glb)
    
    Returns:
        Dictionary with element properties and optional export status
    """
    if not TRIMESH_AVAILABLE:
        return {"error": "Trimesh library not installed. Install with: pip install trimesh[easy]"}
    
    try:
        if element_type == "column":
            mesh = trimesh.creation.cylinder(
                radius=dimensions.get("radius", 0.25),
                height=dimensions.get("height", 3.0),
                sections=32
            )
            description = f"Circular column, r={dimensions.get('radius', 0.25)}m, h={dimensions.get('height', 3.0)}m"
            
        elif element_type == "beam":
            mesh = trimesh.creation.box(extents=[
                dimensions.get("length", 5.0),
                dimensions.get("width", 0.3),
                dimensions.get("depth", 0.5)
            ])
            description = f"Beam {dimensions.get('length', 5.0)}×{dimensions.get('width', 0.3)}×{dimensions.get('depth', 0.5)}m"
            
        elif element_type == "slab":
            mesh = trimesh.creation.box(extents=[
                dimensions.get("length", 10.0),
                dimensions.get("width", 10.0),
                dimensions.get("thickness", 0.2)
            ])
            description = f"Slab {dimensions.get('length', 10.0)}×{dimensions.get('width', 10.0)}×{dimensions.get('thickness', 0.2)}m"
            
        elif element_type == "wall":
            mesh = trimesh.creation.box(extents=[
                dimensions.get("length", 5.0),
                dimensions.get("thickness", 0.2),
                dimensions.get("height", 3.0)
            ])
            description = f"Wall {dimensions.get('length', 5.0)}×{dimensions.get('thickness', 0.2)}×{dimensions.get('height', 3.0)}m"
            
        elif element_type == "box":
            mesh = trimesh.creation.box(extents=[
                dimensions.get("length", 1.0),
                dimensions.get("width", 1.0),
                dimensions.get("height", 1.0)
            ])
            description = f"Box {dimensions.get('length', 1.0)}×{dimensions.get('width', 1.0)}×{dimensions.get('height', 1.0)}m"
            
        else:
            return {"error": f"Unknown element type: {element_type}. Supported: column, beam, slab, wall, box"}
        
        result = {
            "element_type": element_type,
            "description": description,
            "volume_m3": round(float(mesh.volume), 6),
            "surface_area_m2": round(float(mesh.area), 4),
            "bounding_box_m": [round(x, 4) for x in mesh.bounding_box.extents.tolist()],
            "vertices_count": len(mesh.vertices),
            "faces_count": len(mesh.faces),
            "is_watertight": mesh.is_watertight
        }
        
        # Export if path provided
        if export_path:
            try:
                mesh.export(export_path)
                result["exported_to"] = export_path
                result["export_status"] = "success"
            except Exception as e:
                result["export_status"] = f"failed: {str(e)}"
        
        return result
        
    except Exception as e:
        return {"error": f"Failed to create element: {str(e)}"}


@tool
def analyze_mesh_file(filepath: str) -> dict:
    """Analyze a 3D mesh file and return structural properties.
    
    Args:
        filepath: Path to mesh file (.obj, .stl, .glb, .ply)
    
    Returns:
        Dictionary with mesh properties and analysis
    """
    if not TRIMESH_AVAILABLE:
        return {"error": "Trimesh library not installed. Install with: pip install trimesh[easy]"}
    
    try:
        mesh = trimesh.load_mesh(filepath)
        
        # Handle scene vs mesh
        if isinstance(mesh, trimesh.Scene):
            # Combine all geometries in scene
            geometries = list(mesh.geometry.values())
            if len(geometries) == 0:
                return {"error": "No geometry found in file"}
            mesh = trimesh.util.concatenate(geometries)
        
        result = {
            "filename": filepath,
            "vertices_count": len(mesh.vertices),
            "faces_count": len(mesh.faces),
            "surface_area_m2": round(float(mesh.area), 4),
            "bounds_min_m": [round(x, 4) for x in mesh.bounds[0].tolist()],
            "bounds_max_m": [round(x, 4) for x in mesh.bounds[1].tolist()],
            "bounding_box_dimensions_m": [
                round(mesh.bounds[1][i] - mesh.bounds[0][i], 4)
                for i in range(3)
            ],
            "is_watertight": mesh.is_watertight,
            "euler_number": mesh.euler_number
        }
        
        # Volume only valid for watertight meshes
        if mesh.is_watertight:
            result["volume_m3"] = round(float(mesh.volume), 4)
            result["center_of_mass_m"] = [round(x, 4) for x in mesh.center_mass.tolist()]
            
            # Estimate mass (assuming concrete: ~2400 kg/m³)
            concrete_density = 2400  # kg/m³
            result["estimated_mass_kg_concrete"] = round(float(mesh.volume) * concrete_density, 2)
        else:
            result["volume_note"] = "Volume cannot be calculated - mesh is not watertight"
        
        return result
        
    except Exception as e:
        return {"error": f"Failed to analyze mesh: {str(e)}"}


@tool
def create_building_floor(
    floor_outline: list,
    floor_height: float = 3.0,
    slab_thickness: float = 0.2,
    export_path: str = None
) -> dict:
    """Create a 3D floor from 2D outline with walls and slab.
    
    Args:
        floor_outline: List of [x, y] coordinates defining floor perimeter
        floor_height: Floor-to-floor height in meters
        slab_thickness: Slab thickness in meters
        export_path: Optional export path
    
    Returns:
        Dictionary with floor model properties
    """
    if not TRIMESH_AVAILABLE:
        return {"error": "Trimesh library not installed. Install with: pip install trimesh[easy]"}
    
    try:
        # Create 2D polygon path
        outline = np.array(floor_outline)
        
        # Close the outline if not already closed
        if not np.allclose(outline[0], outline[-1]):
            outline = np.vstack([outline, outline[0]])
        
        # Create floor slab by extruding the outline
        slab = trimesh.creation.extrude_polygon(
            trimesh.path.polygons.paths_to_polygons([outline])[0],
            height=slab_thickness
        )
        
        # Calculate metrics
        floor_area = float(trimesh.path.polygons.paths_to_polygons([outline])[0].area)
        slab_volume = float(slab.volume)
        perimeter = float(np.sum(np.linalg.norm(np.diff(outline, axis=0), axis=1)))
        
        result = {
            "floor_area_m2": round(floor_area, 2),
            "perimeter_m": round(perimeter, 2),
            "slab_thickness_m": slab_thickness,
            "slab_volume_m3": round(slab_volume, 4),
            "floor_height_m": floor_height,
            "vertices_count": len(slab.vertices),
            "faces_count": len(slab.faces),
            "is_watertight": slab.is_watertight
        }
        
        # Export if path provided
        if export_path:
            try:
                slab.export(export_path)
                result["exported_to"] = export_path
                result["export_status"] = "success"
            except Exception as e:
                result["export_status"] = f"failed: {str(e)}"
        
        return result
        
    except Exception as e:
        return {"error": f"Failed to create floor: {str(e)}"}


@tool
def calculate_material_quantities(
    element_type: str,
    dimensions: dict,
    quantity: int = 1
) -> dict:
    """Calculate material quantities for structural elements.
    
    Args:
        element_type: 'column', 'beam', 'slab', 'wall'
        dimensions: Element dimensions in meters
        quantity: Number of elements
    
    Returns:
        Dictionary with material quantity estimates
    """
    if not TRIMESH_AVAILABLE:
        return {"error": "Trimesh library not installed. Install with: pip install trimesh[easy]"}
    
    try:
        # Create the element to get accurate volume
        if element_type == "column":
            mesh = trimesh.creation.cylinder(
                radius=dimensions.get("radius", 0.25),
                height=dimensions.get("height", 3.0),
                sections=32
            )
        elif element_type == "beam":
            mesh = trimesh.creation.box(extents=[
                dimensions.get("length", 5.0),
                dimensions.get("width", 0.3),
                dimensions.get("depth", 0.5)
            ])
        elif element_type == "slab":
            mesh = trimesh.creation.box(extents=[
                dimensions.get("length", 10.0),
                dimensions.get("width", 10.0),
                dimensions.get("thickness", 0.2)
            ])
        elif element_type == "wall":
            mesh = trimesh.creation.box(extents=[
                dimensions.get("length", 5.0),
                dimensions.get("thickness", 0.2),
                dimensions.get("height", 3.0)
            ])
        else:
            return {"error": f"Unknown element type: {element_type}"}
        
        # Calculate quantities
        unit_volume = float(mesh.volume)
        total_volume = unit_volume * quantity
        
        # Material densities and costs (approximate)
        concrete_density = 2400  # kg/m³
        steel_ratio = 0.02  # 2% steel reinforcement by volume
        
        concrete_weight = total_volume * concrete_density
        steel_weight = total_volume * steel_ratio * 7850  # Steel density: 7850 kg/m³
        
        # Formwork area (surface area for casting)
        formwork_area = float(mesh.area) * quantity
        
        return {
            "element_type": element_type,
            "quantity": quantity,
            "unit_volume_m3": round(unit_volume, 4),
            "total_volume_m3": round(total_volume, 4),
            "concrete_weight_kg": round(concrete_weight, 2),
            "concrete_weight_tons": round(concrete_weight / 1000, 2),
            "reinforcement_steel_kg": round(steel_weight, 2),
            "formwork_area_m2": round(formwork_area, 2),
            "notes": {
                "concrete_density": f"{concrete_density} kg/m³",
                "steel_ratio": f"{steel_ratio * 100}% by volume (typical)",
                "steel_density": "7850 kg/m³"
            }
        }
        
    except Exception as e:
        return {"error": f"Failed to calculate quantities: {str(e)}"}
