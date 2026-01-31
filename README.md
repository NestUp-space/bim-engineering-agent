# BIM Engineering Agent

A multi-phase Building Information Modeling (BIM) Engineering Agent built with LangGraph. This agent analyzes building specifications, performs structural calculations, validates against building codes, and generates comprehensive engineering reports.

## Features

- **Four-Phase Analysis Pipeline**: Analyze → Calculate → Validate → Generate
- **Strict Calculations**: All engineering calculations use Python tools (no LLM guessing)
- **2D/3D Geometry**: Shapely for floor plans, Trimesh for 3D modeling
- **Validation**: Checks against building codes and engineering limits
- **Web Interface**: FastAPI REST API + Streamlit UI
- **State Persistence**: LangGraph checkpointer for conversation recovery

## Project Structure

```
bim-engineering-agent/
├── bim_agent/
│   ├── __init__.py
│   ├── agent.py              # Main LangGraph workflow
│   ├── state/
│   │   └── schemas.py        # TypedDict state definitions
│   ├── nodes/
│   │   ├── analyze.py        # Phase 1: Analysis
│   │   ├── calculate.py      # Phase 2: Calculations
│   │   ├── validate.py       # Phase 3: Validation
│   │   └── generate.py       # Phase 4: Report generation
│   ├── tools/
│   │   ├── structural.py     # Load calculations, seismic, wind
│   │   ├── geometry_2d.py    # Shapely-based 2D operations
│   │   ├── geometry_3d.py    # Trimesh-based 3D operations
│   │   └── calculator.py     # Safe math calculator
│   ├── utils/
│   │   └── routing.py        # Conditional edge functions
│   └── prompts/
│       └── templates.py      # System prompts
├── server.py                  # FastAPI server
├── app.py                     # Streamlit UI
├── requirements.txt
├── langgraph.json            # LangGraph CLI config
├── .env.example
└── README.md
```

## Installation

### 1. Clone and Setup

```bash
# Navigate to project directory
cd bim-engineering-agent

# Create virtual environment (Python 3.11+ required)
python -m venv .venv

# Activate virtual environment
# Windows:
.\.venv\Scripts\Activate
# Mac/Linux:
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your API keys
# OPENAI_API_KEY=sk-...
# LANGSMITH_API_KEY=lsv2_... (optional, for tracing)
```

## Usage

### Option 1: Python API

```python
from bim_agent.agent import run_analysis

result = run_analysis(
    project_id="BIM-2025-001",
    building_specs={
        "floors": 10,
        "floor_area": 500,
        "system": "steel_frame"
    }
)

print(result["final_report"])
```

### Option 2: Run Directly

```bash
python bim_agent/agent.py
```

### Option 3: FastAPI Server

```bash
# Start the API server
python server.py

# Or with uvicorn for development
uvicorn server:app --reload
```

API available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Option 4: Streamlit UI

```bash
# Start Streamlit (requires API server running)
streamlit run app.py
```

### Option 5: LangGraph Dev Server

```bash
# Start LangGraph development server with Studio
langgraph dev
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API information |
| `/health` | GET | Health check |
| `/analyze` | POST | Run full analysis pipeline |
| `/analyze/stream` | POST | Stream analysis results (SSE) |
| `/validate-specs` | POST | Quick specification validation |
| `/systems` | GET | List supported structural systems |

### Example API Request

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "TEST-001",
    "building_specs": {
      "floors": 10,
      "floor_area": 500,
      "system": "steel_frame"
    }
  }'
```

## Building Specifications

| Parameter | Type | Range | Description |
|-----------|------|-------|-------------|
| `floors` | int | 1-200 | Number of floors |
| `floor_area` | float | 10-100000 | Floor area (m²) |
| `system` | string | - | Structural system |
| `height_per_floor` | float | 2.5-6.0 | Floor height (m) |
| `building_type` | string | - | residential/commercial/industrial |

### Supported Structural Systems

- `reinforced_concrete` - Traditional RC frame
- `steel_frame` - Structural steel
- `timber` - Wood/mass timber (CLT)
- `composite` - Steel-concrete composite

## Workflow Phases

### Phase 1: Analyze
Parses building specifications, calculates derived values, and classifies the building type and complexity.

### Phase 2: Calculate
Performs structural calculations using dedicated tools:
- Dead/live load calculations
- Load combinations (ACI 318)
- Foundation area requirements
- Concrete volume estimates

### Phase 3: Validate
Checks against engineering limits:
- Maximum load per floor (5000 kN)
- Building height limits (50 floors, 200m)
- Foundation adequacy
- Structural system appropriateness

### Phase 4: Generate
Creates comprehensive engineering report with all analysis results.

## Tools Reference

### Structural Tools
- `calculate_structural_load` - Dead/live/combined loads
- `calculate_column_load` - Column axial loads with reduction
- `calculate_wind_load` - Wind pressure and forces
- `calculate_seismic_base_shear` - Seismic design

### Geometry 2D (Shapely)
- `calculate_room_area` - Area and perimeter
- `check_element_collision` - Clash detection
- `create_setback_zone` - Buffer zones
- `calculate_floor_plan_metrics` - Efficiency analysis
- `create_grid_layout` - Structural grid

### Geometry 3D (Trimesh)
- `create_building_element` - Columns, beams, slabs, walls
- `analyze_mesh_file` - Analyze OBJ/STL/GLB files
- `create_building_floor` - Floor from 2D outline
- `calculate_material_quantities` - Concrete/steel quantities

### Calculator
- `engineering_calculator` - Safe math evaluation
- `beam_moment_calculator` - Beam analysis
- `concrete_beam_design` - RC beam reinforcement
- `unit_converter` - Engineering unit conversion

## Configuration

### Cursor IDE Rules

The project includes Cursor AI rules in `.cursor/rules/langgraph.mdc` for consistent code generation.

### LangGraph Configuration

`langgraph.json` configures the CLI for development:

```json
{
  "graphs": {
    "bim_agent": "./bim_agent/agent.py:graph"
  }
}
```

## Extending the Agent

### Adding New Tools

1. Create tool in `bim_agent/tools/`
2. Use `@tool` decorator from `langchain_core.tools`
3. Export from `__init__.py`

### Adding New Nodes

1. Create node function in `bim_agent/nodes/`
2. Node receives state, returns partial state update
3. Add to graph in `agent.py`

### Custom Validation Rules

Modify `bim_agent/nodes/validate.py` to add engineering checks.

## License

MIT License

## Acknowledgments

- [LangGraph](https://github.com/langchain-ai/langgraph) - Agent orchestration
- [Shapely](https://shapely.readthedocs.io/) - 2D geometry
- [Trimesh](https://trimesh.org/) - 3D geometry
- [FastAPI](https://fastapi.tiangolo.com/) - Web API
- [Streamlit](https://streamlit.io/) - Web UI
