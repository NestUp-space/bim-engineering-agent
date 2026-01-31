"""Tests for BIM Agent tools."""

import pytest
from bim_agent.tools.structural import calculate_structural_load
from bim_agent.tools.calculator import engineering_calculator, beam_moment_calculator


class TestStructuralTools:
    """Tests for structural calculation tools."""
    
    def test_calculate_structural_load_combined(self):
        """Test combined load calculation."""
        result = calculate_structural_load.invoke({
            "area_m2": 500,
            "floors": 10,
            "load_type": "combined"
        })
        
        assert "dead_load_kN" in result
        assert "live_load_kN" in result
        assert "factored_total_kN" in result
        assert result["type"] == "combined"
        
        # Verify calculation
        # Dead: 500 * 10 * 1.4 = 7000 kN
        # Live: 500 * 10 * 2.0 = 10000 kN
        # Factored: 1.2 * 7000 + 1.6 * 10000 = 8400 + 16000 = 24400 kN
        assert result["dead_load_kN"] == 7000
        assert result["live_load_kN"] == 10000
        assert result["factored_total_kN"] == 24400
    
    def test_calculate_structural_load_dead(self):
        """Test dead load only calculation."""
        result = calculate_structural_load.invoke({
            "area_m2": 100,
            "floors": 5,
            "load_type": "dead"
        })
        
        assert result["type"] == "dead"
        assert result["load_kN"] == 700  # 100 * 5 * 1.4
    
    def test_calculate_structural_load_live(self):
        """Test live load only calculation."""
        result = calculate_structural_load.invoke({
            "area_m2": 100,
            "floors": 5,
            "load_type": "live"
        })
        
        assert result["type"] == "live"
        assert result["load_kN"] == 1000  # 100 * 5 * 2.0


class TestCalculatorTools:
    """Tests for calculator tools."""
    
    def test_engineering_calculator_basic(self):
        """Test basic arithmetic."""
        result = engineering_calculator.invoke({"expression": "2 + 2"})
        assert result["status"] == "success"
        assert result["result"] == 4
    
    def test_engineering_calculator_complex(self):
        """Test complex expression."""
        result = engineering_calculator.invoke({
            "expression": "1.4 * 500 + 1.6 * 300"
        })
        assert result["status"] == "success"
        assert result["result"] == 1180
    
    def test_engineering_calculator_functions(self):
        """Test math functions."""
        result = engineering_calculator.invoke({"expression": "sqrt(16)"})
        assert result["status"] == "success"
        assert result["result"] == 4
    
    def test_engineering_calculator_constants(self):
        """Test math constants."""
        result = engineering_calculator.invoke({"expression": "pi"})
        assert result["status"] == "success"
        assert abs(result["result"] - 3.14159) < 0.001
    
    def test_engineering_calculator_error(self):
        """Test error handling."""
        result = engineering_calculator.invoke({"expression": "1/0"})
        assert result["status"] == "failed"
        assert "error" in result
    
    def test_beam_moment_simply_supported(self):
        """Test simply supported beam calculation."""
        result = beam_moment_calculator.invoke({
            "span_m": 6.0,
            "load_kn_per_m": 10.0,
            "support_type": "simply_supported"
        })
        
        assert result["max_moment_kNm"] == 45.0  # wL²/8 = 10 * 36 / 8
        assert result["max_shear_kN"] == 30.0    # wL/2 = 10 * 6 / 2
    
    def test_beam_moment_cantilever(self):
        """Test cantilever beam calculation."""
        result = beam_moment_calculator.invoke({
            "span_m": 3.0,
            "load_kn_per_m": 5.0,
            "support_type": "cantilever"
        })
        
        assert result["max_moment_kNm"] == 22.5  # wL²/2 = 5 * 9 / 2
        assert result["max_shear_kN"] == 15.0    # wL = 5 * 3


class TestGeometry2DTools:
    """Tests for 2D geometry tools."""
    
    def test_calculate_room_area(self):
        """Test room area calculation."""
        from bim_agent.tools.geometry_2d import calculate_room_area
        
        result = calculate_room_area.invoke({
            "coordinates": [[0, 0], [10, 0], [10, 8], [0, 8]]
        })
        
        assert result["area_m2"] == 80.0
        assert result["perimeter_m"] == 36.0
    
    def test_check_element_collision(self):
        """Test collision detection."""
        from bim_agent.tools.geometry_2d import check_element_collision
        
        # Overlapping rectangles
        result = check_element_collision.invoke({
            "element1_coords": [[0, 0], [10, 0], [10, 10], [0, 10]],
            "element2_coords": [[5, 5], [15, 5], [15, 15], [5, 15]]
        })
        
        assert result["collision"] == True
        assert result["overlap_area_m2"] == 25.0  # 5x5 overlap
    
    def test_no_collision(self):
        """Test no collision detection."""
        from bim_agent.tools.geometry_2d import check_element_collision
        
        # Non-overlapping rectangles
        result = check_element_collision.invoke({
            "element1_coords": [[0, 0], [5, 0], [5, 5], [0, 5]],
            "element2_coords": [[10, 10], [15, 10], [15, 15], [10, 15]]
        })
        
        assert result["collision"] == False
        assert "clearance_m" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
