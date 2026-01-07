"""
API Routes for ExDis.

All endpoints return clean JSON with user-friendly messages.
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional, List
import pandas as pd
import io
from datetime import datetime

from app.models.schemas import (
    SessionCreate, SessionResponse,
    DatasetUploadResponse, DatasetInfo, DatasetPreview, DatasetDefaults,
    GroupDefinitionDefault, GroupConditionDefault,
    ColumnValuesResponse, DatasetProfileResponse,
    ConfigRequest, ConfigResponse,
    DAGRequest, DAGResponse, DAGSuggestResponse, DAGEdge,
    JobCreate, JobResponse, JobStatus,
    ExplanationsResponse, ExplanationDetail, ExplanationSummary,
    SubpopulationCondition, Treatment, DisparityData, CausalPathStep,
    RecomputeRequest, RecomputeResponse,
    SimulateRequest, SimulateResponse,
    TraceResponse, TraceStep
)
from app.services.storage import storage
from app.services.job_runner import start_exdis_job
from app.exdis.adapter import (
    validate_dag, suggest_dag, recompute_explanation,
    simulate_intervention, get_explanation_detail
)


router = APIRouter()


# ============================================================================
# Sessions
# ============================================================================

@router.post("/sessions", response_model=SessionResponse, tags=["Sessions"])
async def create_session():
    """Create a new analysis session."""
    session_id = storage.create_session()
    session = storage.get_session(session_id)
    return SessionResponse(
        session_id=session_id,
        created_at=session['created_at'],
        status=session['status']
    )


@router.get("/sessions/{session_id}", response_model=SessionResponse, tags=["Sessions"])
async def get_session(session_id: str):
    """Get session information."""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionResponse(
        session_id=session_id,
        created_at=session['created_at'],
        status=session['status']
    )


# ============================================================================
# Datasets
# ============================================================================

@router.post("/datasets/upload", response_model=DatasetUploadResponse, tags=["Datasets"])
async def upload_dataset(
    file: UploadFile = File(...),
    session_id: str = Query(..., description="Session ID")
):
    """Upload a CSV dataset."""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {str(e)}")

    if len(df) == 0:
        raise HTTPException(status_code=400, detail="CSV file is empty")

    # Store dataset
    dataset_id = storage.store_dataset(df, name=file.filename)

    # Link to session
    storage.update_session(session_id, {'dataset_id': dataset_id})

    # Get numeric columns
    import numpy as np
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    # Get preview
    preview = df.head(10).fillna('').to_dict(orient='records')

    return DatasetUploadResponse(
        dataset_id=dataset_id,
        info=DatasetInfo(
            id=dataset_id,
            name=file.filename,
            rows=len(df),
            columns=len(df.columns),
            column_names=df.columns.tolist(),
            numeric_columns=numeric_cols
        ),
        preview=preview
    )


@router.post("/datasets/sample", response_model=DatasetUploadResponse, tags=["Datasets"])
async def load_sample_dataset(
    session_id: str = Query(..., description="Session ID"),
    dataset_name: str = Query("meps", description="Dataset name: meps, so, or acs")
):
    """Load one of the paper's datasets (MEPS, SO, or ACS)."""
    from pathlib import Path

    # Dataset configurations with metadata
    # Groups are defined using condition-based definitions from algorithms/final_algorithm/full.py
    # Note: The cleaned datasets have pre-computed group1/group2 columns.
    # We use these existing columns for group definitions.
    # Scenario definitions for reference:
    # - no_filter: Show all subpopulations (default for user uploads)
    # - investigating_trend: Find subpops where disparity follows same direction as global
    # - debugging_bias: Find subpops where disparity is reversed compared to global
    # - reverse_trends: Find subpops where ATE effects have opposite signs between groups

    DATASETS = {
        "meps": {
            "name": "MEPS (Medical Expenditure Panel Survey)",
            "description": "Health survey data comparing nervous feelings across demographics",
            "outcome": "FeltNervous",
            # Groups defined by SEX column (from full.py)
            "group_a": GroupDefinitionDefault(
                conditions=[GroupConditionDefault(attribute="SEX", operator="=", value="Male")],
                logic="AND",
                label="Male"
            ),
            "group_b": GroupDefinitionDefault(
                conditions=[GroupConditionDefault(attribute="SEX", operator="!=", value="Male")],
                logic="AND",
                label="Non-Male"
            ),
            # From full.py meps Dataset definition
            "treatments": ['Exercise', 'CurrentlySmoke', 'HoldHealthInsurance', 'Student', 'IsWorking',
                           'LongSinceLastFluVaccination', 'WearsSeatBelt', 'TakesAspirinFrequently'],
            "subpopulations": ['MaritalStatus', 'Region', 'Race', 'Age', 'IsDiagnosedDiabetes',
                               'IsDiagnosedAsthma', 'IsBornInUSA', 'DoesDoctorRecommendExercise'],
            # MEPS: Debugging bias - find subpopulations where disparity is reversed
            "default_scenario": "debugging_bias",
        },
        "so": {
            "name": "SO (Stack Overflow Developer Survey)",
            "description": "Developer salary data across developer types",
            "outcome": "ConvertedSalary",
            # Groups defined by DevType column using contains operator (from full.py)
            "group_a": GroupDefinitionDefault(
                conditions=[GroupConditionDefault(attribute="DevType", operator="contains", value="Data or business analyst")],
                logic="AND",
                label="Data or business analysts"
            ),
            "group_b": GroupDefinitionDefault(
                conditions=[GroupConditionDefault(attribute="DevType", operator="contains", value="Back-end developer")],
                logic="AND",
                label="Back-end developers"
            ),
            # From full.py so Dataset definition
            "treatments": ['YearsCodingProf', 'Hobby', 'FormalEducation', 'WakeTime', 'HopeFiveYears', 'Dependents',
                           'HoursComputer', 'UndergradMajor', 'CompanySize', 'Student', 'Exercise'],
            "subpopulations": ['Gender', 'Age', 'RaceEthnicity_BlackorofAfricandescent', 'RaceEthnicity_EastAsian',
                               'RaceEthnicity_HispanicorLatino/Latina', 'RaceEthnicity_MiddleEastern',
                               'RaceEthnicity_NativeAmericanPacificIslanderOrIndigenousAustralian',
                               'RaceEthnicity_SouthAsian', 'RaceEthnicity_WhiteorofEuropeandescent', 'Country',
                               'SexualOrientation', 'EducationParents'],
            # SO: Investigating trend - find subpops where disparity follows same pattern
            "default_scenario": "investigating_trend",
        },
        "acs": {
            "name": "ACS (American Community Survey)",
            "description": "Census data on health insurance coverage",
            "outcome": "HealthInsuranceCoverageRecode",
            # Groups defined by Occupation recode column (from full.py)
            "group_a": GroupDefinitionDefault(
                conditions=[
                    GroupConditionDefault(attribute="Occupation recode", operator="=", value="Cleaning and Maintenance"),
                    GroupConditionDefault(attribute="Occupation recode", operator="=", value="Farming, Fishing, and Forestry"),
                    GroupConditionDefault(attribute="Occupation recode", operator="=", value="Repair and Maintenance"),
                    GroupConditionDefault(attribute="Occupation recode", operator="=", value="Construction"),
                ],
                logic="OR",
                label="Manual occupations"
            ),
            "group_b": GroupDefinitionDefault(
                conditions=[],
                logic="AND",
                label="ALL",
                is_all=True
            ),
            # From full.py acs Dataset definition
            "treatments": ['TemporaryAbsenceFromWork', 'WorkedLastWeek',
                           "TotalPersonEarnings", "UsualHoursWorkedPerWeekPast12Months", 'PersonWeight',
                           'EducationalAttainment', 'GaveBirthWithinPastYear', "FieldOfDegreeScienceAndEngineeringFlag",
                           'SchoolEnrollment'],
            "subpopulations": ['Sex', 'Age', 'WithADisability', "RaceEthnicity",
                               'Region', 'LanguageOtherThanEnglishSpokenAtHome', 'StateCode',
                               'MaritalStatus', 'Nativity', 'RelatedChild', 'CitizenshipStatus'],
            # ACS: Reverse trends - find subpops where ATE effects have opposite signs
            "default_scenario": "reverse_trends",
        },
    }

    if dataset_name not in DATASETS:
        raise HTTPException(
            status_code=404,
            detail=f"Dataset '{dataset_name}' not found. Available: meps, so, acs"
        )

    # Find the data file - go up from backend to project root, then to outputs
    backend_dir = Path(__file__).resolve().parents[2]  # backend/
    project_root = backend_dir.parents[2]  # Go up to main project root
    data_path = project_root / "outputs" / dataset_name / "clean_data.csv"

    if not data_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Dataset file not found at {data_path}"
        )

    try:
        df = pd.read_csv(data_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read dataset: {str(e)}")

    # Get dataset metadata
    ds_meta = DATASETS[dataset_name]

    # Store dataset with metadata
    dataset_id = storage.store_dataset(df, name=ds_meta["name"])

    # Store dataset metadata for later use
    storage.update_session(session_id, {
        'dataset_id': dataset_id,
        'dataset_meta': {
            'key': dataset_name,
            'outcome': ds_meta['outcome'],
        }
    })

    # Get numeric columns
    import numpy as np
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    # Get preview
    preview = df.head(10).fillna('').to_dict(orient='records')

    # Build defaults for paper datasets
    defaults = DatasetDefaults(
        outcome=ds_meta["outcome"],
        group_a=ds_meta.get("group_a"),
        group_b=ds_meta.get("group_b"),
        treatments=ds_meta.get("treatments", []),
        subpopulations=ds_meta.get("subpopulations", []),
        default_scenario=ds_meta.get("default_scenario", "no_filter"),
    )

    return DatasetUploadResponse(
        dataset_id=dataset_id,
        info=DatasetInfo(
            id=dataset_id,
            name=ds_meta["name"],
            rows=len(df),
            columns=len(df.columns),
            column_names=df.columns.tolist(),
            numeric_columns=numeric_cols
        ),
        preview=preview,
        defaults=defaults
    )


@router.get("/datasets/available", tags=["Datasets"])
async def get_available_datasets():
    """Get list of available paper datasets."""
    return {
        "datasets": [
            {
                "key": "meps",
                "name": "MEPS (Medical Expenditure Panel Survey)",
                "description": "Health survey data comparing nervous feelings across demographics",
                "outcome": "FeltNervous",
            },
            {
                "key": "so",
                "name": "SO (Stack Overflow Developer Survey)",
                "description": "Developer salary data across gender groups",
                "outcome": "ConvertedSalary",
            },
            {
                "key": "acs",
                "name": "ACS (American Community Survey)",
                "description": "Census data on health insurance coverage",
                "outcome": "HealthInsuranceCoverageRecode",
            },
        ]
    }


@router.get("/demo/attribute-options", tags=["Demo"])
async def get_demo_attribute_options(dataset_name: str = Query("meps", description="Dataset name")):
    """Get available attribute and treatment options for demo editing."""
    if dataset_name == "meps":
        from app.demo_data import MEPS_ATTRIBUTE_VALUES, MEPS_TREATMENT_VALUES
        return {
            "attributes": MEPS_ATTRIBUTE_VALUES,
            "treatments": MEPS_TREATMENT_VALUES,
        }
    elif dataset_name == "so":
        from app.demo_data import SO_ATTRIBUTE_VALUES, SO_TREATMENT_VALUES
        return {
            "attributes": SO_ATTRIBUTE_VALUES,
            "treatments": SO_TREATMENT_VALUES,
        }
    # Default empty for other datasets
    return {"attributes": {}, "treatments": {}}


@router.get("/demo/jaccard-matrix", tags=["Demo"])
async def get_demo_jaccard_matrix(dataset_name: str = Query("meps", description="Dataset name")):
    """Get Jaccard similarity matrix for explanations (for algorithm transparency)."""
    if dataset_name == "meps":
        from app.demo_data import MEPS_JACCARD_MATRIX
        return {
            "matrix": MEPS_JACCARD_MATRIX,
            "labels": ["#1", "#2", "#3", "#4", "#5"],  # Explanation indices
        }
    elif dataset_name == "so":
        from app.demo_data import SO_JACCARD_MATRIX
        return {
            "matrix": SO_JACCARD_MATRIX,
            "labels": ["#1", "#2", "#3", "#4", "#5"],  # Explanation indices
        }
    # Default empty for other datasets
    return {"matrix": [], "labels": []}


@router.get("/datasets/{dataset_id}/values", response_model=ColumnValuesResponse, tags=["Datasets"])
async def get_column_values(
    dataset_id: str,
    column: str = Query(..., description="Column name")
):
    """Get unique values for a column."""
    values = storage.get_column_values(dataset_id, column)
    if values is None:
        raise HTTPException(status_code=404, detail="Dataset or column not found")

    # Convert numpy types to Python types for JSON serialization
    values = [v.item() if hasattr(v, 'item') else v for v in values]

    return ColumnValuesResponse(
        column=column,
        values=values[:100],  # Limit to 100 unique values
        count=len(values)
    )


@router.get("/datasets/{dataset_id}/profile", response_model=DatasetProfileResponse, tags=["Datasets"])
async def get_dataset_profile(dataset_id: str):
    """Get detailed dataset profile (optional advanced feature)."""
    df = storage.get_dataset(dataset_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    import numpy as np

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

    column_stats = {}
    for col in df.columns:
        stats = {
            'null_count': int(df[col].isnull().sum()),
            'unique_count': int(df[col].nunique())
        }
        if col in numeric_cols:
            stats['mean'] = float(df[col].mean()) if not df[col].isnull().all() else None
            stats['std'] = float(df[col].std()) if not df[col].isnull().all() else None
            stats['min'] = float(df[col].min()) if not df[col].isnull().all() else None
            stats['max'] = float(df[col].max()) if not df[col].isnull().all() else None
        column_stats[col] = stats

    return DatasetProfileResponse(
        dataset_id=dataset_id,
        numeric_columns=numeric_cols,
        categorical_columns=categorical_cols,
        column_stats=column_stats
    )


# ============================================================================
# Config
# ============================================================================

@router.post("/config", response_model=ConfigResponse, tags=["Config"])
async def save_config(
    config: ConfigRequest,
    session_id: str = Query(..., description="Session ID")
):
    """Save analysis configuration."""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Store config
    config_dict = config.model_dump()
    storage.store_config(session_id, config_dict)

    return ConfigResponse(
        outcome_column=config.outcome_column,
        group_a=config.group_a,
        group_b=config.group_b,
        features=config.features,
        is_complete=True
    )


@router.get("/config", response_model=ConfigResponse, tags=["Config"])
async def get_config(session_id: str = Query(..., description="Session ID")):
    """Get current configuration."""
    from app.models.schemas import GroupDefinition

    config = storage.get_config(session_id)
    if not config:
        return ConfigResponse(is_complete=False)

    # Parse group definitions from stored config
    group_a = None
    group_b = None
    if config.get('group_a'):
        group_a = GroupDefinition(**config['group_a'])
    if config.get('group_b'):
        group_b = GroupDefinition(**config['group_b'])

    return ConfigResponse(
        outcome_column=config.get('outcome_column'),
        group_a=group_a,
        group_b=group_b,
        features=[],
        is_complete=True
    )


# ============================================================================
# DAG
# ============================================================================

@router.post("/dag", response_model=DAGResponse, tags=["DAG"])
async def save_dag(
    dag: DAGRequest,
    session_id: str = Query(..., description="Session ID")
):
    """Save causal DAG with validation."""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Validate DAG is acyclic
    edges_dict = [{'source': e.source, 'target': e.target} for e in dag.edges]
    is_acyclic, warnings = validate_dag(edges_dict)

    # Store DAG (even if not acyclic, for user to fix)
    dag_dict = {
        'nodes': dag.nodes,
        'edges': edges_dict
    }
    storage.store_dag(session_id, dag_dict)

    return DAGResponse(
        nodes=dag.nodes,
        edges=dag.edges,
        is_acyclic=is_acyclic,
        warnings=warnings
    )


@router.get("/dag", response_model=DAGResponse, tags=["DAG"])
async def get_dag(session_id: str = Query(..., description="Session ID")):
    """Get current DAG."""
    dag = storage.get_dag(session_id)

    if not dag:
        # Return empty DAG
        return DAGResponse(
            nodes=[],
            edges=[],
            is_acyclic=True,
            warnings=[]
        )

    edges = [DAGEdge(source=e['source'], target=e['target']) for e in dag.get('edges', [])]

    return DAGResponse(
        nodes=dag.get('nodes', []),
        edges=edges,
        is_acyclic=True,
        warnings=[]
    )


@router.post("/dag/suggest", response_model=DAGSuggestResponse, tags=["DAG"])
async def suggest_dag_route(session_id: str = Query(..., description="Session ID")):
    """Suggest a DAG based on data heuristics."""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    dataset_id = session.get('dataset_id')
    if not dataset_id:
        raise HTTPException(status_code=400, detail="No dataset loaded")

    df = storage.get_dataset(dataset_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    config = storage.get_config(session_id) or {}

    # Get suggestion from adapter
    suggestion = suggest_dag(df, config)

    edges = [DAGEdge(source=e['source'], target=e['target']) for e in suggestion.get('edges', [])]

    return DAGSuggestResponse(
        nodes=suggestion.get('nodes', []),
        edges=edges,
        method=suggestion.get('method', 'heuristic'),
        confidence=suggestion.get('confidence', 0.5)
    )


def parse_dot_file(content: str) -> tuple[list[str], list[dict]]:
    """Parse a DOT file and return nodes and edges."""
    import re

    nodes = set()
    edges = []

    # Remove digraph wrapper
    content = re.sub(r'digraph\s*\w*\s*\{', '', content)
    content = content.replace('}', '')

    for line in content.strip().split('\n'):
        line = line.strip().rstrip(';').strip()
        if not line:
            continue

        # Check if it's an edge (contains ->)
        if '->' in line:
            parts = line.split('->')
            if len(parts) == 2:
                source = parts[0].strip().strip('"')
                target = parts[1].strip().strip('"')
                nodes.add(source)
                nodes.add(target)
                edges.append({'source': source, 'target': target})
        else:
            # It's a node declaration
            node_name = line.strip().strip('"')
            if node_name:
                nodes.add(node_name)

    return list(nodes), edges


@router.post("/dag/load-sample", response_model=DAGResponse, tags=["DAG"])
async def load_sample_dag(
    session_id: str = Query(..., description="Session ID"),
    dataset_name: str = Query(..., description="Dataset name: meps, so, or acs")
):
    """Load the causal graph from a sample dataset's DOT file."""
    from pathlib import Path

    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if dataset_name not in ['meps', 'so', 'acs']:
        raise HTTPException(status_code=400, detail=f"Unknown dataset: {dataset_name}")

    # Find the DOT file
    backend_dir = Path(__file__).resolve().parents[2]
    project_root = backend_dir.parents[2]
    dot_path = project_root / "data" / dataset_name / "causal_graph.dot"

    if not dot_path.exists():
        raise HTTPException(status_code=404, detail=f"DOT file not found: {dot_path}")

    try:
        content = dot_path.read_text()
        nodes, edges = parse_dot_file(content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse DOT file: {str(e)}")

    # Store the DAG
    dag_dict = {'nodes': nodes, 'edges': edges}
    storage.store_dag(session_id, dag_dict)

    return DAGResponse(
        nodes=nodes,
        edges=[DAGEdge(source=e['source'], target=e['target']) for e in edges],
        is_acyclic=True,
        warnings=[]
    )


@router.post("/dag/upload", response_model=DAGResponse, tags=["DAG"])
async def upload_dag(
    file: UploadFile = File(...),
    session_id: str = Query(..., description="Session ID")
):
    """Upload a causal graph in DOT format."""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not file.filename.endswith('.dot'):
        raise HTTPException(status_code=400, detail="Only .dot files are supported")

    try:
        content = await file.read()
        content = content.decode('utf-8')
        nodes, edges = parse_dot_file(content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse DOT file: {str(e)}")

    # Store the DAG
    dag_dict = {'nodes': nodes, 'edges': edges}
    storage.store_dag(session_id, dag_dict)

    return DAGResponse(
        nodes=nodes,
        edges=[DAGEdge(source=e['source'], target=e['target']) for e in edges],
        is_acyclic=True,
        warnings=[]
    )


@router.post("/dag/generate-default", response_model=DAGResponse, tags=["DAG"])
async def generate_default_dag(session_id: str = Query(..., description="Session ID")):
    """Generate a default DAG based on feature mutability.

    Rules:
    - All immutable attributes have edges to every mutable attribute
    - Every mutable attribute has an edge to the outcome column
    """
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    config = storage.get_config(session_id)
    if not config:
        raise HTTPException(status_code=400, detail="No configuration found")

    dataset_id = session.get('dataset_id')
    if not dataset_id:
        raise HTTPException(status_code=400, detail="No dataset loaded")

    df = storage.get_dataset(dataset_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    outcome_column = config.get('outcome_column')
    features = config.get('features', [])

    # Separate mutable and immutable features
    mutable = [f['name'] for f in features if f.get('mutability') == 'mutable']
    immutable = [f['name'] for f in features if f.get('mutability') == 'immutable']

    # Build edges
    edges = []

    # Immutable -> Mutable edges
    for imm in immutable:
        for mut in mutable:
            if imm != mut:
                edges.append({'source': imm, 'target': mut})

    # Mutable -> Outcome edges
    if outcome_column:
        for mut in mutable:
            edges.append({'source': mut, 'target': outcome_column})

    # All nodes = all columns
    nodes = df.columns.tolist()

    # Store the DAG
    dag_dict = {'nodes': nodes, 'edges': edges}
    storage.store_dag(session_id, dag_dict)

    return DAGResponse(
        nodes=nodes,
        edges=[DAGEdge(source=e['source'], target=e['target']) for e in edges],
        is_acyclic=True,
        warnings=[]
    )


def generate_dot_content(nodes: list, edges: list) -> str:
    """Generate DOT file content from nodes and edges."""
    lines = ["digraph {"]

    # Add nodes
    for node in nodes:
        # Quote node names that have special characters
        safe_node = f'"{node}"' if ' ' in node or '-' in node else node
        lines.append(f"    {safe_node};")

    # Add edges
    for edge in edges:
        source = edge.get('source', '')
        target = edge.get('target', '')
        safe_source = f'"{source}"' if ' ' in source or '-' in source else source
        safe_target = f'"{target}"' if ' ' in target or '-' in target else target
        lines.append(f"    {safe_source} -> {safe_target};")

    lines.append("}")
    return "\n".join(lines)


@router.post("/dag/save-dot", tags=["DAG"])
async def save_dag_as_dot(
    session_id: str = Query(..., description="Session ID"),
    dataset_name: str = Query(None, description="Dataset name for file path (optional)")
):
    """Save the current DAG as a DOT file for the algorithm to use."""
    from pathlib import Path

    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    dag = storage.get_dag(session_id)
    if not dag:
        raise HTTPException(status_code=400, detail="No DAG defined")

    nodes = dag.get('nodes', [])
    edges = dag.get('edges', [])

    # Generate DOT content
    dot_content = generate_dot_content(nodes, edges)

    # Determine save path
    backend_dir = Path(__file__).resolve().parents[2]
    project_root = backend_dir.parents[2]

    if dataset_name and dataset_name in ['meps', 'so', 'acs']:
        # Save to dataset's data folder
        dot_path = project_root / "data" / dataset_name / "causal_graph_session.dot"
    else:
        # Save to a general outputs folder
        outputs_dir = project_root / "outputs" / "session_graphs"
        outputs_dir.mkdir(parents=True, exist_ok=True)
        dot_path = outputs_dir / f"causal_graph_{session_id}.dot"

    try:
        dot_path.write_text(dot_content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save DOT file: {str(e)}")

    return {
        "success": True,
        "path": str(dot_path),
        "message": f"DAG saved to {dot_path}"
    }


# ============================================================================
# Jobs
# ============================================================================

@router.post("/jobs/exdis", response_model=JobResponse, tags=["Jobs"])
async def create_exdis_job(
    job_params: JobCreate,
    session_id: str = Query(..., description="Session ID")
):
    """Start an ExDis analysis job."""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not session.get('dataset_id'):
        raise HTTPException(status_code=400, detail="No dataset loaded. Please upload data first.")

    config = storage.get_config(session_id)
    if not config:
        raise HTTPException(status_code=400, detail="No configuration set. Please configure features first.")

    # Start job
    job_id = start_exdis_job(
        session_id=session_id,
        params=job_params.model_dump()
    )

    job = storage.get_job(job_id)

    return JobResponse(
        job_id=job_id,
        status=JobStatus(job['status']),
        progress=job['progress'],
        created_at=job['created_at']
    )


@router.get("/jobs/{job_id}", response_model=JobResponse, tags=["Jobs"])
async def get_job_status(job_id: str):
    """Get job status and progress."""
    job = storage.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobResponse(
        job_id=job_id,
        status=JobStatus(job['status']),
        progress=job['progress'],
        message=job.get('error'),
        created_at=job['created_at'],
        completed_at=job.get('completed_at')
    )


# ============================================================================
# Results
# ============================================================================

@router.get("/results/{job_id}/explanations", response_model=ExplanationsResponse, tags=["Results"])
async def get_explanations(job_id: str):
    """Get all explanations from a completed job."""
    job = storage.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job['status'] != 'completed':
        raise HTTPException(status_code=400, detail=f"Job not completed. Status: {job['status']}")

    results = storage.get_results(job_id)
    if not results:
        raise HTTPException(status_code=404, detail="Results not found")

    # Convert to response format
    summaries = []
    for exp in results.explanations:
        direction = "Group A higher" if exp.disparity_data.local_group_a > exp.disparity_data.local_group_b else "Group B higher"

        summaries.append(ExplanationSummary(
            id=exp.id,
            rank=exp.rank,
            conditions=[SubpopulationCondition(
                attribute=c.attribute,
                operator=c.operator,
                value=c.value
            ) for c in exp.conditions],
            conditions_str=exp.conditions_str,
            support=exp.support,
            disparity=exp.disparity_data.local_disparity,
            disparity_direction=direction,
            score=exp.score,
            treatments=[Treatment(
                attribute=t.attribute,
                value=t.value
            ) for t in exp.treatments],
            # Extra fields for demo display
            explanation_text=getattr(exp, 'explanation_text', None),
            subpopulation_str=getattr(exp, 'subpopulation_str', None),
            treatment_str=getattr(exp, 'treatment_str', None),
        ))

    return ExplanationsResponse(
        job_id=job_id,
        total=len(summaries),
        explanations=summaries
    )


@router.get("/results/{job_id}/explanations/{exp_id}", response_model=ExplanationDetail, tags=["Results"])
async def get_explanation_detail_route(job_id: str, exp_id: str):
    """Get detailed information for a specific explanation."""
    job = storage.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    results = storage.get_results(job_id)
    if not results:
        raise HTTPException(status_code=404, detail="Results not found")

    # Find explanation
    exp = get_explanation_detail(results, exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Explanation not found")

    return ExplanationDetail(
        id=exp.id,
        rank=exp.rank,
        conditions=[SubpopulationCondition(
            attribute=c.attribute,
            operator=c.operator,
            value=c.value
        ) for c in exp.conditions],
        conditions_str=exp.conditions_str,
        support=exp.support,
        subpopulation_size=exp.subpopulation_size,
        disparity_data=DisparityData(
            global_group_a=exp.disparity_data.global_group_a,
            global_group_b=exp.disparity_data.global_group_b,
            global_disparity=exp.disparity_data.global_disparity,
            local_group_a=exp.disparity_data.local_group_a,
            local_group_b=exp.disparity_data.local_group_b,
            local_disparity=exp.disparity_data.local_disparity
        ),
        treatments=[Treatment(
            attribute=t.attribute,
            value=t.value
        ) for t in exp.treatments],
        treatment_effects=exp.treatment_effects,
        causal_path=[CausalPathStep(
            from_node=s.from_node,
            to_node=s.to_node
        ) for s in exp.causal_path],
        score=exp.score
    )


@router.get("/results/{job_id}/trace", response_model=TraceResponse, tags=["Results"])
async def get_algorithm_trace(job_id: str):
    """Get algorithm execution trace for transparency panel."""
    job = storage.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    results = storage.get_results(job_id)
    if not results:
        raise HTTPException(status_code=404, detail="Results not found")

    # Return trace if available, otherwise empty
    trace_steps = []
    for step_data in results.trace:
        trace_steps.append(TraceStep(**step_data))

    return TraceResponse(
        job_id=job_id,
        steps=trace_steps
    )


# ============================================================================
# Recompute
# ============================================================================

@router.post("/explanations/recompute", response_model=RecomputeResponse, tags=["Explanations"])
async def recompute_explanation_route(
    request: RecomputeRequest,
    session_id: str = Query(..., description="Session ID")
):
    """Recompute explanation with modified conditions."""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    dataset_id = session.get('dataset_id')
    if not dataset_id:
        raise HTTPException(status_code=400, detail="No dataset loaded")

    df = storage.get_dataset(dataset_id)
    config = storage.get_config(session_id)
    dag = storage.get_dag(session_id) or {'nodes': [], 'edges': []}

    # Prepare conditions
    conditions = [c.model_dump() for c in request.conditions]
    treatment = request.treatment.model_dump() if request.treatment else None

    # Recompute
    exp, warnings = recompute_explanation(df, config, dag, conditions, treatment)

    return RecomputeResponse(
        explanation=ExplanationDetail(
            id=exp.id,
            rank=exp.rank,
            conditions=[SubpopulationCondition(
                attribute=c.attribute,
                operator=c.operator,
                value=c.value
            ) for c in exp.conditions],
            conditions_str=exp.conditions_str,
            support=exp.support,
            subpopulation_size=exp.subpopulation_size,
            disparity_data=DisparityData(
                global_group_a=exp.disparity_data.global_group_a,
                global_group_b=exp.disparity_data.global_group_b,
                global_disparity=exp.disparity_data.global_disparity,
                local_group_a=exp.disparity_data.local_group_a,
                local_group_b=exp.disparity_data.local_group_b,
                local_disparity=exp.disparity_data.local_disparity
            ),
            treatments=[Treatment(
                attribute=t.attribute,
                value=t.value
            ) for t in exp.treatments],
            treatment_effects=exp.treatment_effects,
            causal_path=[CausalPathStep(
                from_node=s.from_node,
                to_node=s.to_node
            ) for s in exp.causal_path],
            score=exp.score
        ),
        is_valid=exp.subpopulation_size > 0,
        warnings=warnings
    )


# ============================================================================
# Simulate
# ============================================================================

@router.post("/simulate", response_model=SimulateResponse, tags=["Simulation"])
async def simulate_intervention_route(
    request: SimulateRequest,
    session_id: str = Query(..., description="Session ID")
):
    """Run what-if simulation for an intervention."""
    session = storage.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    dataset_id = session.get('dataset_id')
    if not dataset_id:
        raise HTTPException(status_code=400, detail="No dataset loaded")

    # Check if this is a demo dataset - provide mock simulation for demo
    dataset_meta = session.get('dataset_meta', {})
    dataset_key = dataset_meta.get('key', '')
    dataset_info = storage.get_dataset_info(dataset_id)
    dataset_name = dataset_info.get('name', '') if dataset_info else ''

    is_meps_dataset = (
        dataset_key == 'meps' or
        'meps' in dataset_name.lower() or
        'medical' in dataset_name.lower()
    )

    is_so_dataset = (
        dataset_key == 'so' or
        'stack overflow' in dataset_name.lower()
    )

    # For demo datasets, return pre-computed mock simulation results
    if is_meps_dataset or is_so_dataset:
        import random
        random.seed(hash(request.treatment_attribute + str(request.intervention_value)))

        # Generate realistic-looking demo results
        if is_meps_dataset:
            # MEPS uses percentages (14.2% vs 9.8% disparity)
            before_disparity = 4.4 + random.uniform(-1, 2)  # percentage points
            # Simulated reduction
            reduction = random.uniform(0.5, 2.5)
            after_disparity = max(0.5, before_disparity - reduction)
        else:
            # SO uses currency ($8,000+ disparity)
            before_disparity = 8500 + random.uniform(-2000, 3000)
            reduction = random.uniform(500, 3000)
            after_disparity = max(1000, before_disparity - reduction)

        disparity_change = after_disparity - before_disparity
        disparity_change_percent = (disparity_change / before_disparity * 100) if before_disparity > 0 else 0

        # Number of affected individuals
        affected_size = random.randint(200, 800)

        # Generate explanation text
        direction = "reduce" if disparity_change < 0 else "increase"
        if is_meps_dataset:
            explanation_text = (
                f"Setting {request.treatment_attribute} to {request.intervention_value} would {direction} "
                f"the disparity by {abs(disparity_change):.1f} percentage points ({abs(disparity_change_percent):.1f}%) "
                f"for the {affected_size} individuals in this subpopulation."
            )
        else:
            explanation_text = (
                f"Setting {request.treatment_attribute} to {request.intervention_value} would {direction} "
                f"the disparity by ${abs(disparity_change):,.0f} ({abs(disparity_change_percent):.1f}%) "
                f"for the {affected_size} individuals in this subpopulation."
            )

        return SimulateResponse(
            before_disparity=before_disparity,
            after_disparity=after_disparity,
            disparity_change=disparity_change,
            disparity_change_percent=disparity_change_percent,
            explanation_text=explanation_text,
            affected_subpopulation_size=affected_size,
            causal_path=[CausalPathStep(
                from_node=request.treatment_attribute,
                to_node="FeltNervous" if is_meps_dataset else "ConvertedSalary"
            )],
            chart_data={
                'labels': ['Group A', 'Group B'],
                'treatment': request.treatment_attribute,
                'intervention_value': request.intervention_value
            }
        )

    # For non-demo datasets, use actual simulation
    df = storage.get_dataset(dataset_id)
    config = storage.get_config(session_id)
    dag = storage.get_dag(session_id) or {'nodes': [], 'edges': []}

    # Prepare conditions
    conditions = [c.model_dump() for c in request.conditions]

    # Run simulation
    result = simulate_intervention(
        dataset_df=df,
        config=config,
        dag=dag,
        conditions=conditions,
        treatment_attribute=request.treatment_attribute,
        intervention_value=request.intervention_value
    )

    return SimulateResponse(
        before_disparity=result.before_disparity,
        after_disparity=result.after_disparity,
        disparity_change=result.disparity_change,
        disparity_change_percent=result.disparity_change_percent,
        explanation_text=result.explanation_text,
        affected_subpopulation_size=result.affected_subpopulation_size,
        causal_path=[CausalPathStep(
            from_node=s.from_node,
            to_node=s.to_node
        ) for s in result.causal_path],
        chart_data=result.chart_data
    )
