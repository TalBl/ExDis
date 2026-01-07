"""
Pydantic schemas for API request/response models.
"""
from typing import Optional, Dict, List, Any, Literal
from pydantic import BaseModel, Field
from enum import Enum


# ============================================================================
# Session Models
# ============================================================================

class SessionCreate(BaseModel):
    """Request to create a new session."""
    pass


class SessionResponse(BaseModel):
    """Response with session information."""
    session_id: str
    created_at: str
    status: str


# ============================================================================
# Dataset Models
# ============================================================================

class DatasetInfo(BaseModel):
    """Basic dataset information."""
    id: str
    name: str
    rows: int
    columns: int
    column_names: List[str]
    numeric_columns: List[str] = Field(default_factory=list)  # Columns with numeric data types


class DatasetPreview(BaseModel):
    """Dataset preview with first N rows."""
    info: DatasetInfo
    preview: List[Dict[str, Any]]  # First 10 rows as list of dicts


class GroupConditionDefault(BaseModel):
    """A single condition for defining a group (used in defaults)."""
    attribute: str
    operator: str = "="  # =, !=, >, <, >=, <=, contains, not contains
    value: Any


class GroupDefinitionDefault(BaseModel):
    """Definition of a group using conditions (used in defaults)."""
    is_all: bool = False
    conditions: List[GroupConditionDefault] = Field(default_factory=list)
    logic: str = "AND"
    label: Optional[str] = None  # Human-readable label for this group


class DatasetDefaults(BaseModel):
    """Default configuration values for a paper dataset."""
    outcome: Optional[str] = None
    # New condition-based group definitions
    group_a: Optional[GroupDefinitionDefault] = None
    group_b: Optional[GroupDefinitionDefault] = None
    # Feature mutability from full.py
    treatments: List[str] = Field(default_factory=list)  # Mutable features
    subpopulations: List[str] = Field(default_factory=list)  # Immutable features
    # Default scenario for this dataset
    # - no_filter: Show all subpopulations (default for user uploads)
    # - investigating_trend: Find subpops where disparity follows same direction as global
    # - debugging_bias: Find subpops where disparity is reversed compared to global
    # - reverse_trends: Find subpops where ATE effects have opposite signs between groups
    default_scenario: Optional[str] = "no_filter"


class DatasetUploadResponse(BaseModel):
    """Response after dataset upload."""
    dataset_id: str
    info: DatasetInfo
    preview: List[Dict[str, Any]]
    defaults: Optional[DatasetDefaults] = None  # Only for paper datasets


class ColumnValuesResponse(BaseModel):
    """Response with unique values for a column."""
    column: str
    values: List[Any]
    count: int


class DatasetProfileResponse(BaseModel):
    """Optional detailed dataset profile."""
    dataset_id: str
    numeric_columns: List[str]
    categorical_columns: List[str]
    column_stats: Dict[str, Dict[str, Any]]


# ============================================================================
# Feature Configuration Models
# ============================================================================

class FeatureMutability(str, Enum):
    """Whether a feature can be changed as a treatment."""
    IMMUTABLE = "immutable"
    MUTABLE = "mutable"


class FeatureConfig(BaseModel):
    """Configuration for a single feature."""
    name: str
    mutability: FeatureMutability = FeatureMutability.MUTABLE


class GroupCondition(BaseModel):
    """A single condition for defining a group."""
    attribute: str
    operator: str = "="  # =, !=, >, <, >=, <=, contains, not contains
    value: Any


class GroupDefinition(BaseModel):
    """Definition of a group using conditions."""
    is_all: bool = False  # If true, group includes all data
    conditions: List[GroupCondition] = Field(default_factory=list)
    logic: str = "AND"  # AND or OR between conditions


class ConfigRequest(BaseModel):
    """Full configuration for ExDis analysis."""
    outcome_column: str = Field(..., description="Target outcome variable")
    group_a: GroupDefinition = Field(..., description="Definition for Group A")
    group_b: GroupDefinition = Field(..., description="Definition for Group B")
    features: List[FeatureConfig] = Field(default_factory=list, description="Feature configurations")


class ConfigResponse(BaseModel):
    """Response with current configuration."""
    outcome_column: Optional[str] = None
    group_a: Optional[GroupDefinition] = None
    group_b: Optional[GroupDefinition] = None
    features: List[FeatureConfig] = Field(default_factory=list)
    is_complete: bool = False


# ============================================================================
# DAG (Causal Graph) Models
# ============================================================================

class DAGEdge(BaseModel):
    """A single edge in the causal graph."""
    source: str
    target: str


class DAGRequest(BaseModel):
    """Request to save or update DAG."""
    nodes: List[str] = Field(..., description="List of node names")
    edges: List[DAGEdge] = Field(..., description="List of causal edges")


class DAGResponse(BaseModel):
    """Response with DAG information."""
    nodes: List[str]
    edges: List[DAGEdge]
    is_acyclic: bool
    warnings: List[str] = Field(default_factory=list)


class DAGSuggestResponse(BaseModel):
    """Response with suggested DAG."""
    nodes: List[str]
    edges: List[DAGEdge]
    method: str = "heuristic"
    confidence: float = 0.5


# ============================================================================
# Job Models
# ============================================================================

class JobStatus(str, Enum):
    """Status of an ExDis job."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class JobCreate(BaseModel):
    """Request to create an ExDis job."""
    k: int = Field(default=5, ge=1, le=20, description="Number of top explanations")
    threshold_support: float = Field(default=0.05, ge=0.01, le=0.5, description="Minimum support threshold")
    jaccard_threshold: float = Field(default=0.55, ge=0.0, le=1.0, description="Maximum Jaccard similarity")
    scenario: str = Field(
        default="no_filter",
        description="Scenario filter: no_filter (show all), investigating_trend (same direction as global), "
                    "debugging_bias (reversed direction), reverse_trends (opposite ATE signs)"
    )


class JobResponse(BaseModel):
    """Response with job status."""
    job_id: str
    status: JobStatus
    progress: float = 0.0  # 0-100
    message: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None


# ============================================================================
# Explanation Models
# ============================================================================

class SubpopulationCondition(BaseModel):
    """A single condition defining a subpopulation."""
    attribute: str
    operator: str = "="
    value: Any


class Treatment(BaseModel):
    """A treatment (intervention) on a feature."""
    attribute: str
    value: Any


class ExplanationSummary(BaseModel):
    """Summary of an explanation for the list view."""
    id: str
    rank: int
    conditions: List[SubpopulationCondition]
    conditions_str: str  # Human-readable string
    support: float
    disparity: float
    disparity_direction: str  # "Group A higher" or "Group B higher"
    score: float
    treatments: List[Treatment]
    # Extra fields for demo display
    explanation_text: Optional[str] = None  # Full human-readable explanation
    subpopulation_str: Optional[str] = None  # Human-readable subpopulation
    treatment_str: Optional[str] = None  # Human-readable treatment


class DisparityData(BaseModel):
    """Disparity comparison data for charts."""
    global_group_a: float
    global_group_b: float
    global_disparity: float
    local_group_a: float
    local_group_b: float
    local_disparity: float


class CausalPathStep(BaseModel):
    """A step in the causal path."""
    from_node: str
    to_node: str


class ExplanationDetail(BaseModel):
    """Full detail for a single explanation."""
    id: str
    rank: int
    conditions: List[SubpopulationCondition]
    conditions_str: str
    support: float
    subpopulation_size: int
    disparity_data: DisparityData
    treatments: List[Treatment]
    treatment_effects: Dict[str, Dict[str, float]]  # {treatment: {ate1, ate2, p_value1, p_value2}}
    causal_path: List[CausalPathStep]
    score: float


class ExplanationsResponse(BaseModel):
    """Response with list of explanations."""
    job_id: str
    total: int
    explanations: List[ExplanationSummary]


# ============================================================================
# Recompute Explanation Models
# ============================================================================

class RecomputeRequest(BaseModel):
    """Request to recompute explanation with modified conditions."""
    conditions: List[SubpopulationCondition]
    treatment: Optional[Treatment] = None


class RecomputeResponse(BaseModel):
    """Response with recomputed explanation."""
    explanation: ExplanationDetail
    is_valid: bool
    warnings: List[str] = Field(default_factory=list)


# ============================================================================
# What-If Simulation Models
# ============================================================================

class SimulateRequest(BaseModel):
    """Request for what-if simulation."""
    conditions: List[SubpopulationCondition]
    treatment_attribute: str
    intervention_value: Any


class SimulateResponse(BaseModel):
    """Response with simulation results."""
    before_disparity: float
    after_disparity: float
    disparity_change: float
    disparity_change_percent: float
    explanation_text: str
    affected_subpopulation_size: int
    causal_path: List[CausalPathStep]
    chart_data: Dict[str, Any]  # Data for before/after visualization


# ============================================================================
# Algorithm Trace Models
# ============================================================================

class TraceCandidate(BaseModel):
    """A candidate considered during algorithm execution."""
    conditions_str: str
    score: float
    selected: bool
    rejection_reason: Optional[str] = None


class TraceStep(BaseModel):
    """A single step in the algorithm trace."""
    step_number: int
    step_name: str
    description: str
    candidates: List[TraceCandidate]
    selected: Optional[str] = None


class TraceResponse(BaseModel):
    """Response with algorithm execution trace."""
    job_id: str
    steps: List[TraceStep]
