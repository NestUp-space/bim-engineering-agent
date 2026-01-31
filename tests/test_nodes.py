"""Tests for BIM Agent nodes."""

import pytest
from bim_agent.nodes.analyze import analyze_node
from bim_agent.nodes.validate import validate_node


class TestAnalyzeNode:
    """Tests for the analysis node."""
    
    def test_analyze_basic(self):
        """Test basic analysis."""
        state = {
            "building_specs": {
                "floors": 10,
                "floor_area": 500,
                "system": "steel_frame"
            }
        }
        
        result = analyze_node(state)
        
        assert result["current_phase"] == "analyzed"
        assert result["analysis_results"]["total_floors"] == 10
        assert result["analysis_results"]["floor_area_m2"] == 500
        assert result["analysis_results"]["total_area_m2"] == 5000
        assert result["analysis_results"]["structural_system"] == "steel_frame"
    
    def test_analyze_defaults(self):
        """Test analysis with default values."""
        state = {
            "building_specs": {}
        }
        
        result = analyze_node(state)
        
        assert result["analysis_results"]["total_floors"] == 1
        assert result["analysis_results"]["floor_area_m2"] == 100
        assert result["analysis_results"]["structural_system"] == "reinforced_concrete"
    
    def test_building_classification_commercial(self):
        """Test commercial building classification."""
        state = {
            "building_specs": {
                "floors": 5,
                "floor_area": 1000
            }
        }
        
        result = analyze_node(state)
        assert result["analysis_results"]["building_class"] == "commercial"
    
    def test_building_classification_residential(self):
        """Test residential building classification."""
        state = {
            "building_specs": {
                "floors": 3,
                "floor_area": 150
            }
        }
        
        result = analyze_node(state)
        assert result["analysis_results"]["building_class"] == "residential"
    
    def test_complexity_high_rise(self):
        """Test high-rise complexity classification."""
        state = {
            "building_specs": {
                "floors": 35,
                "floor_area": 500
            }
        }
        
        result = analyze_node(state)
        assert result["analysis_results"]["complexity"] == "high_rise"
    
    def test_complexity_low_rise(self):
        """Test low-rise complexity classification."""
        state = {
            "building_specs": {
                "floors": 5,
                "floor_area": 200
            }
        }
        
        result = analyze_node(state)
        assert result["analysis_results"]["complexity"] == "low_rise"


class TestValidateNode:
    """Tests for the validation node."""
    
    def test_validate_passes(self):
        """Test validation passes for normal building."""
        state = {
            "analysis_results": {
                "total_floors": 10,
                "floor_area_m2": 500,
                "structural_system": "steel_frame"
            },
            "calculations": {
                "loads": {
                    "factored_total_kN": 20000
                },
                "foundation_area_required_m2": 100,
                "concrete_volume_m3": 1000
            }
        }
        
        result = validate_node(state)
        
        assert result["validation_status"] == "passed"
        assert result["current_phase"] == "validated"
        assert len(result["errors"]) == 0
    
    def test_validate_fails_too_many_floors(self):
        """Test validation fails for too many floors."""
        state = {
            "analysis_results": {
                "total_floors": 60,
                "floor_area_m2": 500,
                "structural_system": "reinforced_concrete"
            },
            "calculations": {
                "loads": {
                    "factored_total_kN": 100000
                },
                "foundation_area_required_m2": 500,
                "concrete_volume_m3": 6000
            }
        }
        
        result = validate_node(state)
        
        assert result["validation_status"] == "failed"
        assert any("50 floors" in e for e in result["errors"])
    
    def test_validate_fails_load_exceeded(self):
        """Test validation fails when load exceeds limit."""
        state = {
            "analysis_results": {
                "total_floors": 5,
                "floor_area_m2": 5000,
                "structural_system": "steel_frame"
            },
            "calculations": {
                "loads": {
                    "factored_total_kN": 50000  # 10000 per floor
                },
                "foundation_area_required_m2": 250,
                "concrete_volume_m3": 5000
            }
        }
        
        result = validate_node(state)
        
        assert result["validation_status"] == "failed"
        assert any("load per floor" in e.lower() for e in result["errors"])
    
    def test_validate_timber_height_limit(self):
        """Test timber structure height limit."""
        state = {
            "analysis_results": {
                "total_floors": 10,
                "floor_area_m2": 300,
                "structural_system": "timber"
            },
            "calculations": {
                "loads": {
                    "factored_total_kN": 10000
                },
                "foundation_area_required_m2": 50,
                "concrete_volume_m3": 600
            }
        }
        
        result = validate_node(state)
        
        assert result["validation_status"] == "failed"
        assert any("timber" in e.lower() for e in result["errors"])


class TestIntegration:
    """Integration tests for the full pipeline."""
    
    def test_full_pipeline(self):
        """Test complete analysis pipeline."""
        from bim_agent.agent import run_analysis
        
        result = run_analysis(
            project_id="TEST-001",
            building_specs={
                "floors": 10,
                "floor_area": 500,
                "system": "steel_frame"
            }
        )
        
        assert result["project_id"] == "TEST-001"
        assert result["current_phase"] in ["completed", "error"]
        assert result["final_report"] is not None
        assert "analysis_results" in result
        assert "calculations" in result
    
    def test_pipeline_with_failure(self):
        """Test pipeline with validation failure."""
        from bim_agent.agent import run_analysis
        
        result = run_analysis(
            project_id="TEST-FAIL",
            building_specs={
                "floors": 60,  # Too many floors
                "floor_area": 1000,
                "system": "timber"  # Timber can't do 60 floors
            }
        )
        
        assert result["current_phase"] == "error"
        assert result["validation_status"] == "failed"
        assert len(result["errors"]) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
