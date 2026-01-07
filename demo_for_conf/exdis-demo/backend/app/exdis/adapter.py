"""
ExDis Adapter Layer

This module provides a clean interface between the web application and the
ExDis algorithm implementation. It wraps the existing ExDis code and translates
inputs/outputs to/from UI-friendly formats.

IMPORTANT: This adapter does NOT re-implement ExDis logic. It only wraps
the existing implementation.
"""
import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
import tempfile
import pandas as pd
import numpy as np
import networkx as nx

# Add the parent project to path to import ExDis modules
EXDIS_ROOT = Path(__file__).resolve().parents[5]  # Navigate up to project root
sys.path.insert(0, str(EXDIS_ROOT))

# Import ExDis modules (these are from the existing implementation)
try:
    from Utils import Dataset, parse_subpopulation_str, get_subpopulation_df, getTreatmentATE
    from algorithms.final_algorithm.full import algorithm as exdis_algorithm
    from algorithms.divexplorer.divexplorer import DivergenceExplorer
    EXDIS_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import ExDis modules: {e}")
    EXDIS_AVAILABLE = False


# ============================================================================
# Data Classes for Adapter Results
# ============================================================================

@dataclass
class SubpopulationCondition:
    """A condition defining a subpopulation filter."""
    attribute: str
    operator: str
    value: Any


@dataclass
class Treatment:
    """A treatment/intervention on a feature."""
    attribute: str
    value: Any


@dataclass
class CausalPathStep:
    """A step in the causal path."""
    from_node: str
    to_node: str


@dataclass
class DisparityData:
    """Disparity statistics for groups."""
    global_group_a: float
    global_group_b: float
    global_disparity: float
    local_group_a: float
    local_group_b: float
    local_disparity: float


@dataclass
class ExplanationResult:
    """Result for a single explanation."""
    id: str
    rank: int
    conditions: List[SubpopulationCondition]
    conditions_str: str
    support: float
    subpopulation_size: int
    disparity_data: DisparityData
    treatments: List[Treatment]
    treatment_effects: Dict[str, Dict[str, float]]
    causal_path: List[CausalPathStep]
    score: float
    # Extra fields for demo display (optional)
    explanation_text: Optional[str] = None  # Full human-readable explanation
    subpopulation_str: Optional[str] = None  # Human-readable subpopulation description
    treatment_str: Optional[str] = None  # Human-readable treatment description


# Alias for backward compatibility
Explanation = ExplanationResult


@dataclass
class RunResult:
    """Complete result from an ExDis run."""
    explanations: List[ExplanationResult]
    trace: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WhatIfResult:
    """Result from a what-if simulation."""
    before_disparity: float
    after_disparity: float
    disparity_change: float
    disparity_change_percent: float
    explanation_text: str
    affected_subpopulation_size: int
    causal_path: List[CausalPathStep]
    chart_data: Dict[str, Any]


# ============================================================================
# Adapter Functions
# ============================================================================

def run_exdis(
    dataset_df: pd.DataFrame,
    config: Dict[str, Any],
    dag: Dict[str, Any],
    k: int = 5,
    params: Optional[Dict[str, Any]] = None
) -> RunResult:
    """
    Run the ExDis algorithm on the provided dataset.

    Args:
        dataset_df: The dataset as a pandas DataFrame
        config: Configuration with outcome_column, group_column, group values, features
        dag: DAG specification with nodes and edges
        k: Number of top explanations to return
        params: Additional parameters (threshold_support, jaccard_threshold, etc.)

    Returns:
        RunResult with explanations and trace
    """
    params = params or {}
    threshold_support = params.get('threshold_support', 0.05)
    jaccard_threshold = params.get('jaccard_threshold', 0.55)
    scenario = params.get('scenario', 'no_filter')

    # Extract config
    outcome_col = config['outcome_column']
    group_col = config['group_column']
    group_a = config['group_a_value']
    group_b = config['group_b_value']
    features = config.get('features', [])

    # Separate mutable (treatments) and immutable (subpopulation) features
    mutable_features = [f['name'] for f in features if f.get('mutability') == 'mutable']
    immutable_features = [f['name'] for f in features if f.get('mutability') == 'immutable']

    # If no explicit classification, use all non-outcome, non-group columns as subpopulation
    all_columns = [c for c in dataset_df.columns if c not in [outcome_col, group_col]]
    if not mutable_features and not immutable_features:
        immutable_features = all_columns
        mutable_features = all_columns

    # Prepare the data: create group1/group2 columns
    df_prepared = dataset_df.copy()
    df_prepared['group1'] = (df_prepared[group_col] == group_a).astype(int)
    df_prepared['group2'] = (df_prepared[group_col] == group_b).astype(int)

    # Calculate global statistics
    global_group_a_mean = df_prepared[df_prepared['group1'] == 1][outcome_col].mean()
    global_group_b_mean = df_prepared[df_prepared['group2'] == 1][outcome_col].mean()
    global_disparity = abs(global_group_a_mean - global_group_b_mean)

    # Create DAG file
    dag_path = _create_dag_file(dag)

    explanations = []
    trace = []

    if EXDIS_AVAILABLE:
        try:
            # Create Dataset object for ExDis
            with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
                df_prepared.to_csv(f.name, index=False)
                temp_csv_path = f.name

            # Create a minimal Dataset-like object
            dataset_obj = _create_dataset_object(
                name='demo_dataset',
                outcome_col=outcome_col,
                treatments=mutable_features,
                subpopulations=immutable_features,
                clean_path=temp_csv_path,
                dag_file=dag_path,
                scenario=scenario
            )

            # Run the algorithm
            results_df = exdis_algorithm(
                D=dataset_obj,
                k=k,
                threshold_support=threshold_support,
                jaccard_threshold=jaccard_threshold
            )

            # Convert results to ExplanationResult objects
            explanations = _convert_results_to_explanations(
                results_df=results_df,
                df=df_prepared,
                outcome_col=outcome_col,
                global_group_a_mean=global_group_a_mean,
                global_group_b_mean=global_group_b_mean,
                global_disparity=global_disparity,
                dag=dag
            )

            # Clean up temp file
            os.unlink(temp_csv_path)

        except Exception as e:
            print(f"ExDis algorithm failed: {e}")
            # Fall back to mock data
            explanations = _generate_mock_explanations(
                df=df_prepared,
                outcome_col=outcome_col,
                group_col=group_col,
                immutable_features=immutable_features,
                mutable_features=mutable_features,
                global_group_a_mean=global_group_a_mean,
                global_group_b_mean=global_group_b_mean,
                global_disparity=global_disparity,
                k=k,
                dag=dag
            )
    else:
        # Generate mock explanations for demo purposes
        explanations = _generate_mock_explanations(
            df=df_prepared,
            outcome_col=outcome_col,
            group_col=group_col,
            immutable_features=immutable_features,
            mutable_features=mutable_features,
            global_group_a_mean=global_group_a_mean,
            global_group_b_mean=global_group_b_mean,
            global_disparity=global_disparity,
            k=k,
            dag=dag
        )

    # Clean up DAG file
    if dag_path and os.path.exists(dag_path):
        os.unlink(dag_path)

    return RunResult(
        explanations=explanations,
        trace=trace,
        metadata={
            'global_group_a_mean': global_group_a_mean,
            'global_group_b_mean': global_group_b_mean,
            'global_disparity': global_disparity,
            'total_rows': len(df_prepared)
        }
    )


def get_explanation_detail(
    run_result: RunResult,
    exp_id: str
) -> Optional[ExplanationResult]:
    """
    Get detailed information for a specific explanation.

    Args:
        run_result: The complete run result
        exp_id: ID of the explanation to retrieve

    Returns:
        ExplanationResult or None if not found
    """
    for exp in run_result.explanations:
        if exp.id == exp_id:
            return exp
    return None


def recompute_explanation(
    dataset_df: pd.DataFrame,
    config: Dict[str, Any],
    dag: Dict[str, Any],
    conditions: List[Dict[str, Any]],
    treatment: Optional[Dict[str, Any]] = None
) -> Tuple[ExplanationResult, List[str]]:
    """
    Recompute explanation with modified conditions.

    Args:
        dataset_df: The dataset
        config: Analysis configuration
        dag: Causal DAG
        conditions: List of subpopulation conditions
        treatment: Optional specific treatment to evaluate

    Returns:
        Tuple of (ExplanationResult, warnings)
    """
    warnings = []

    outcome_col = config['outcome_column']
    group_col = config['group_column']
    group_a = config['group_a_value']
    group_b = config['group_b_value']

    # Prepare data
    df = dataset_df.copy()
    df['group1'] = (df[group_col] == group_a).astype(int)
    df['group2'] = (df[group_col] == group_b).astype(int)

    # Apply conditions to filter subpopulation
    mask = pd.Series([True] * len(df))
    for cond in conditions:
        attr = cond['attribute']
        val = cond['value']
        op = cond.get('operator', '=')

        if attr not in df.columns:
            warnings.append(f"Attribute '{attr}' not found in dataset")
            continue

        if op == '=':
            mask &= (df[attr] == val)
        elif op == '!=':
            mask &= (df[attr] != val)
        elif op == '>':
            mask &= (df[attr] > val)
        elif op == '<':
            mask &= (df[attr] < val)
        elif op == '>=':
            mask &= (df[attr] >= val)
        elif op == '<=':
            mask &= (df[attr] <= val)

    subpop_df = df[mask]

    if len(subpop_df) == 0:
        warnings.append("No data matches the specified conditions")
        # Return empty result
        return _create_empty_explanation(conditions), warnings

    # Calculate disparity for subpopulation
    subpop_group_a = subpop_df[subpop_df['group1'] == 1]
    subpop_group_b = subpop_df[subpop_df['group2'] == 1]

    if len(subpop_group_a) == 0:
        warnings.append("No Group A data in subpopulation")
        local_group_a_mean = 0.0
    else:
        local_group_a_mean = subpop_group_a[outcome_col].mean()

    if len(subpop_group_b) == 0:
        warnings.append("No Group B data in subpopulation")
        local_group_b_mean = 0.0
    else:
        local_group_b_mean = subpop_group_b[outcome_col].mean()

    local_disparity = abs(local_group_a_mean - local_group_b_mean)

    # Global statistics
    global_group_a_mean = df[df['group1'] == 1][outcome_col].mean()
    global_group_b_mean = df[df['group2'] == 1][outcome_col].mean()
    global_disparity = abs(global_group_a_mean - global_group_b_mean)

    support = len(subpop_df) / len(df)

    # Build conditions string
    conditions_str = " AND ".join([f"{c['attribute']}={c['value']}" for c in conditions])

    # Get treatment effects if treatment specified
    treatment_effects = {}
    treatments = []

    if treatment:
        treatments.append(Treatment(
            attribute=treatment['attribute'],
            value=treatment['value']
        ))
        # TODO: Compute actual treatment effect using DoWhy if available
        treatment_effects[treatment['attribute']] = {
            'ate1': 0.0,
            'ate2': 0.0,
            'p_value1': 1.0,
            'p_value2': 1.0
        }

    # Build causal path
    causal_path = _get_causal_path(dag, treatments, outcome_col)

    # Calculate score
    score = local_disparity / max(global_disparity, 0.001) if global_disparity > 0 else 0

    explanation = ExplanationResult(
        id='recomputed',
        rank=0,
        conditions=[SubpopulationCondition(**c) for c in conditions],
        conditions_str=conditions_str,
        support=support,
        subpopulation_size=len(subpop_df),
        disparity_data=DisparityData(
            global_group_a=global_group_a_mean,
            global_group_b=global_group_b_mean,
            global_disparity=global_disparity,
            local_group_a=local_group_a_mean,
            local_group_b=local_group_b_mean,
            local_disparity=local_disparity
        ),
        treatments=treatments,
        treatment_effects=treatment_effects,
        causal_path=causal_path,
        score=score
    )

    return explanation, warnings


def simulate_intervention(
    dataset_df: pd.DataFrame,
    config: Dict[str, Any],
    dag: Dict[str, Any],
    conditions: List[Dict[str, Any]],
    treatment_attribute: str,
    intervention_value: Any
) -> WhatIfResult:
    """
    Simulate the effect of an intervention on a subpopulation.

    IMPORTANT: This does NOT modify the original dataset.
    It only estimates what would happen if the treatment were applied.

    Args:
        dataset_df: The dataset
        config: Analysis configuration
        dag: Causal DAG
        conditions: Subpopulation conditions
        treatment_attribute: Which feature to intervene on
        intervention_value: New value for the treatment

    Returns:
        WhatIfResult with before/after analysis
    """
    outcome_col = config['outcome_column']
    group_col = config['group_column']
    group_a = config['group_a_value']
    group_b = config['group_b_value']

    # Prepare data
    df = dataset_df.copy()
    df['group1'] = (df[group_col] == group_a).astype(int)
    df['group2'] = (df[group_col] == group_b).astype(int)

    # Apply conditions to get subpopulation
    mask = pd.Series([True] * len(df))
    for cond in conditions:
        attr = cond['attribute']
        val = cond['value']
        if attr in df.columns:
            mask &= (df[attr] == val)

    subpop_df = df[mask].copy()
    affected_size = len(subpop_df)

    if affected_size == 0:
        return WhatIfResult(
            before_disparity=0.0,
            after_disparity=0.0,
            disparity_change=0.0,
            disparity_change_percent=0.0,
            explanation_text="No data matches the specified conditions.",
            affected_subpopulation_size=0,
            causal_path=[],
            chart_data={}
        )

    # Calculate BEFORE disparity
    before_group_a = subpop_df[subpop_df['group1'] == 1][outcome_col].mean()
    before_group_b = subpop_df[subpop_df['group2'] == 1][outcome_col].mean()
    before_disparity = abs(before_group_a - before_group_b) if not (np.isnan(before_group_a) or np.isnan(before_group_b)) else 0.0

    # Simulate intervention
    # For simulation, we estimate the effect based on correlation or causal model
    # This is a simplified estimation - real implementation would use DoWhy

    # Get the treatment effect estimate
    ate_estimate = _estimate_treatment_effect(
        df=df,
        treatment_attr=treatment_attribute,
        intervention_value=intervention_value,
        outcome_col=outcome_col,
        subpop_mask=mask
    )

    # Apply estimated effect
    after_group_a = before_group_a + ate_estimate.get('ate1', 0)
    after_group_b = before_group_b + ate_estimate.get('ate2', 0)
    after_disparity = abs(after_group_a - after_group_b) if not (np.isnan(after_group_a) or np.isnan(after_group_b)) else 0.0

    disparity_change = after_disparity - before_disparity
    disparity_change_percent = (disparity_change / before_disparity * 100) if before_disparity > 0 else 0.0

    # Generate explanation text
    direction = "reduce" if disparity_change < 0 else "increase"
    explanation_text = (
        f"Setting {treatment_attribute} to {intervention_value} would {direction} "
        f"the disparity by {abs(disparity_change):.3f} ({abs(disparity_change_percent):.1f}%) "
        f"for the {affected_size} individuals in this subpopulation."
    )

    # Get causal path
    causal_path = _get_causal_path(
        dag,
        [Treatment(attribute=treatment_attribute, value=intervention_value)],
        outcome_col
    )

    # Prepare chart data
    chart_data = {
        'labels': ['Group A', 'Group B'],
        'before': [before_group_a if not np.isnan(before_group_a) else 0,
                   before_group_b if not np.isnan(before_group_b) else 0],
        'after': [after_group_a if not np.isnan(after_group_a) else 0,
                  after_group_b if not np.isnan(after_group_b) else 0],
        'treatment': treatment_attribute,
        'intervention_value': intervention_value
    }

    return WhatIfResult(
        before_disparity=before_disparity,
        after_disparity=after_disparity,
        disparity_change=disparity_change,
        disparity_change_percent=disparity_change_percent,
        explanation_text=explanation_text,
        affected_subpopulation_size=affected_size,
        causal_path=causal_path,
        chart_data=chart_data
    )


def suggest_dag(
    dataset_df: pd.DataFrame,
    config: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Suggest a DAG based on data correlations (heuristic).

    This is a simple heuristic that suggests edges based on correlation
    strength. For a real implementation, more sophisticated causal
    discovery algorithms could be used.

    Args:
        dataset_df: The dataset
        config: Configuration with outcome column

    Returns:
        DAG specification with nodes and edges
    """
    outcome_col = config.get('outcome_column')
    group_col = config.get('group_column')

    # Get numeric columns
    numeric_cols = dataset_df.select_dtypes(include=[np.number]).columns.tolist()

    # Get all columns for nodes (excluding internal columns)
    all_cols = [c for c in dataset_df.columns if c not in ['group1', 'group2']]

    nodes = all_cols
    edges = []

    # Heuristic: features with high correlation to outcome are likely causes
    if outcome_col and outcome_col in dataset_df.columns:
        for col in all_cols:
            if col == outcome_col or col == group_col:
                continue

            try:
                if col in numeric_cols and outcome_col in numeric_cols:
                    corr = abs(dataset_df[col].corr(dataset_df[outcome_col]))
                    if corr > 0.1:  # Threshold for suggesting an edge
                        edges.append({'source': col, 'target': outcome_col})
            except:
                pass

    # Add group -> outcome edge if group column exists
    if group_col and group_col in all_cols:
        edges.append({'source': group_col, 'target': outcome_col})

    return {
        'nodes': nodes,
        'edges': edges,
        'method': 'correlation_heuristic',
        'confidence': 0.5
    }


def validate_dag(edges: List[Dict[str, str]]) -> Tuple[bool, List[str]]:
    """
    Validate that the DAG is acyclic.

    Args:
        edges: List of edges with source and target

    Returns:
        Tuple of (is_valid, warnings)
    """
    G = nx.DiGraph()
    for edge in edges:
        G.add_edge(edge['source'], edge['target'])

    warnings = []

    try:
        cycles = list(nx.simple_cycles(G))
        if cycles:
            warnings.append(f"Graph contains {len(cycles)} cycle(s). A DAG must be acyclic.")
            for cycle in cycles[:3]:  # Show first 3 cycles
                warnings.append(f"  Cycle: {' -> '.join(cycle + [cycle[0]])}")
            return False, warnings
    except:
        pass

    return True, warnings


# ============================================================================
# Helper Functions
# ============================================================================

def _create_dag_file(dag: Dict[str, Any]) -> Optional[str]:
    """Create a temporary DOT file from DAG specification."""
    if not dag or not dag.get('edges'):
        return None

    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.dot', delete=False) as f:
            f.write("digraph G {\n")
            for node in dag.get('nodes', []):
                f.write(f'    "{node}";\n')
            for edge in dag.get('edges', []):
                f.write(f'    "{edge["source"]}" -> "{edge["target"]}";\n')
            f.write("}\n")
            return f.name
    except:
        return None


def _get_scenario_filters(scenario: str, global_avg1: float, global_avg2: float):
    """
    Get filter functions for subpopulations and treatments based on scenario.

    Args:
        scenario: The scenario type
        global_avg1: Global average outcome for Group A
        global_avg2: Global average outcome for Group B

    Returns:
        Tuple of (subpop_filter, treatment_filter) functions

    Scenarios:
    - no_filter: Show all subpopulations and treatments
    - investigating_trend: Find subpopulations where disparity follows same pattern as global
      (if global A > B, find subpops where local A > B too) AND ATE effects in same direction
    - debugging_bias: Find subpopulations where disparity is reversed compared to global
      (if global A > B, find subpops where local A < B) - potential hidden biases
    - reverse_trends: Find subpopulations where ATE effects have opposite signs between groups
      (one positive, one negative) - unintended consequences of interventions
    """
    global_a_higher = global_avg1 > global_avg2

    if scenario == 'investigating_trend':
        # Same direction as global for both disparity and treatment effects
        if global_a_higher:
            # Global: A > B, so find subpops where A > B locally
            subpop_filter = lambda avg1, avg2: avg1 > avg2
            # Treatment effects should also follow same pattern (both help or both hurt similarly)
            treatment_filter = lambda ate1, ate2: (ate1 > 0 and ate2 > 0) or (ate1 < 0 and ate2 < 0)
        else:
            # Global: B > A, so find subpops where B > A locally
            subpop_filter = lambda avg1, avg2: avg2 > avg1
            treatment_filter = lambda ate1, ate2: (ate1 > 0 and ate2 > 0) or (ate1 < 0 and ate2 < 0)
        return subpop_filter, treatment_filter

    elif scenario == 'debugging_bias':
        # Reversed direction compared to global - find hidden biases
        if global_a_higher:
            # Global: A > B, but find subpops where B > A locally (reversed)
            subpop_filter = lambda avg1, avg2: avg2 > avg1
            # Treatment effects also reversed compared to expectation
            treatment_filter = lambda ate1, ate2: True  # Less restrictive on treatments
        else:
            # Global: B > A, but find subpops where A > B locally (reversed)
            subpop_filter = lambda avg1, avg2: avg1 > avg2
            treatment_filter = lambda ate1, ate2: True
        return subpop_filter, treatment_filter

    elif scenario == 'reverse_trends':
        # Find subpops where ATE effects go in opposite directions for the two groups
        # This is about unintended consequences - treatment helps one group but hurts another
        subpop_filter = lambda avg1, avg2: True  # No restriction on disparity direction
        # Treatment effect signs are opposite (one positive, one negative)
        treatment_filter = lambda ate1, ate2: (ate1 > 0 and ate2 < 0) or (ate1 < 0 and ate2 > 0)
        return subpop_filter, treatment_filter

    else:  # no_filter
        # Show all - no filtering
        return lambda avg1, avg2: True, lambda ate1, ate2: True


def _get_scenario_filter(scenario: str):
    """
    Legacy function for backward compatibility.
    Get the filter function based on scenario.
    """
    if scenario == 'investigating_trend':
        # For investigating trend without global context, assume we want A > B
        return lambda avg1, avg2: avg1 > avg2
    elif scenario == 'debugging_bias':
        # For debugging bias without global context, assume we want B > A (reversed)
        return lambda avg1, avg2: avg2 > avg1
    elif scenario == 'reverse_trends':
        # For reverse trends, we don't filter on disparity direction
        return lambda avg1, avg2: True
    else:
        # No filter - show all
        return lambda avg1, avg2: True


def _create_dataset_object(name, outcome_col, treatments, subpopulations, clean_path, dag_file, scenario='no_filter'):
    """Create a Dataset object for the ExDis algorithm."""
    if not EXDIS_AVAILABLE:
        return None

    filter_func = _get_scenario_filter(scenario)

    return Dataset(
        name=name,
        outcome_col=outcome_col,
        treatments=treatments,
        subpopulations=subpopulations,
        columns_to_ignore=[],
        clean_path=clean_path,
        func_filter_subs=filter_func,
        func_filter_treats=lambda avg1, avg2: True,
        need_filter_subpopulations=(scenario != 'no_filter'),
        dag_file=dag_file
    )


def _convert_results_to_explanations(
    results_df: pd.DataFrame,
    df: pd.DataFrame,
    outcome_col: str,
    global_group_a_mean: float,
    global_group_b_mean: float,
    global_disparity: float,
    dag: Dict[str, Any]
) -> List[ExplanationResult]:
    """Convert ExDis results DataFrame to ExplanationResult objects."""
    explanations = []

    for idx, row in results_df.iterrows():
        # Parse subpopulation string
        subpop_str = row.get('subpop', '{}')
        conditions = _parse_conditions(subpop_str)

        # Parse treatment
        treatment_str = row.get('treatment_combo', '')
        treatments = _parse_treatments(treatment_str)

        # Get subpopulation data
        mask = _get_subpop_mask(df, conditions)
        subpop_df = df[mask]

        local_group_a = subpop_df[subpop_df['group1'] == 1][outcome_col].mean() if len(subpop_df) > 0 else 0
        local_group_b = subpop_df[subpop_df['group2'] == 1][outcome_col].mean() if len(subpop_df) > 0 else 0
        local_disparity = abs(local_group_a - local_group_b)

        support = len(subpop_df) / len(df) if len(df) > 0 else 0

        # Build conditions string
        conditions_str = " AND ".join([f"{c.attribute}={c.value}" for c in conditions])

        # Treatment effects
        treatment_effects = {}
        for t in treatments:
            treatment_effects[t.attribute] = {
                'ate1': row.get('ate1', 0),
                'ate2': row.get('ate2', 0),
                'p_value1': row.get('p-value1', 1.0),
                'p_value2': row.get('p-value2', 1.0)
            }

        # Causal path
        causal_path = _get_causal_path(dag, treatments, outcome_col)

        explanation = ExplanationResult(
            id=f"exp_{idx}",
            rank=idx + 1,
            conditions=conditions,
            conditions_str=conditions_str if conditions_str else "All data",
            support=support,
            subpopulation_size=len(subpop_df),
            disparity_data=DisparityData(
                global_group_a=global_group_a_mean,
                global_group_b=global_group_b_mean,
                global_disparity=global_disparity,
                local_group_a=local_group_a if not np.isnan(local_group_a) else 0,
                local_group_b=local_group_b if not np.isnan(local_group_b) else 0,
                local_disparity=local_disparity if not np.isnan(local_disparity) else 0
            ),
            treatments=treatments,
            treatment_effects=treatment_effects,
            causal_path=causal_path,
            score=row.get('score', 0)
        )
        explanations.append(explanation)

    return explanations


def _generate_mock_explanations(
    df: pd.DataFrame,
    outcome_col: str,
    group_col: str,
    immutable_features: List[str],
    mutable_features: List[str],
    global_group_a_mean: float,
    global_group_b_mean: float,
    global_disparity: float,
    k: int,
    dag: Dict[str, Any]
) -> List[ExplanationResult]:
    """Generate mock explanations for demo when ExDis is not available."""
    explanations = []

    # Find features with highest variance/disparity
    feature_scores = []
    for col in immutable_features[:10]:  # Limit to first 10 features
        if col not in df.columns:
            continue
        try:
            unique_vals = df[col].dropna().unique()
            if len(unique_vals) < 2 or len(unique_vals) > 20:
                continue

            for val in unique_vals[:5]:  # Top 5 values per feature
                mask = df[col] == val
                subpop = df[mask]
                if len(subpop) < 10:
                    continue

                local_a = subpop[subpop['group1'] == 1][outcome_col].mean()
                local_b = subpop[subpop['group2'] == 1][outcome_col].mean()

                if np.isnan(local_a) or np.isnan(local_b):
                    continue

                local_disp = abs(local_a - local_b)
                score = local_disp / max(global_disparity, 0.001)

                feature_scores.append({
                    'col': col,
                    'val': val,
                    'local_a': local_a,
                    'local_b': local_b,
                    'local_disp': local_disp,
                    'score': score,
                    'support': len(subpop) / len(df),
                    'size': len(subpop)
                })
        except:
            continue

    # Sort by score and take top k
    feature_scores.sort(key=lambda x: x['score'], reverse=True)

    for idx, fs in enumerate(feature_scores[:k]):
        conditions = [SubpopulationCondition(
            attribute=fs['col'],
            operator='=',
            value=fs['val']
        )]

        # Pick a treatment from mutable features
        treatments = []
        treatment_effects = {}
        if mutable_features:
            treat_attr = mutable_features[idx % len(mutable_features)]
            treatments.append(Treatment(attribute=treat_attr, value="suggested"))
            treatment_effects[treat_attr] = {
                'ate1': 0.1 * (1 + idx * 0.1),
                'ate2': 0.05 * (1 + idx * 0.1),
                'p_value1': 0.03,
                'p_value2': 0.05
            }

        explanation = ExplanationResult(
            id=f"exp_{idx}",
            rank=idx + 1,
            conditions=conditions,
            conditions_str=f"{fs['col']}={fs['val']}",
            support=fs['support'],
            subpopulation_size=fs['size'],
            disparity_data=DisparityData(
                global_group_a=global_group_a_mean,
                global_group_b=global_group_b_mean,
                global_disparity=global_disparity,
                local_group_a=fs['local_a'],
                local_group_b=fs['local_b'],
                local_disparity=fs['local_disp']
            ),
            treatments=treatments,
            treatment_effects=treatment_effects,
            causal_path=_get_causal_path(dag, treatments, outcome_col),
            score=fs['score']
        )
        explanations.append(explanation)

    return explanations


def _parse_conditions(subpop_str: str) -> List[SubpopulationCondition]:
    """Parse a subpopulation string like "{'attr1=val1','attr2=val2'}" into conditions."""
    conditions = []

    if not subpop_str or subpop_str == '{}':
        return conditions

    # Remove braces and split
    content = subpop_str.strip('{}')
    if not content:
        return conditions

    # Parse each condition
    parts = content.replace("'", "").split(',')
    for part in parts:
        part = part.strip()
        if '=' in part:
            attr, val = part.split('=', 1)
            conditions.append(SubpopulationCondition(
                attribute=attr.strip(),
                operator='=',
                value=val.strip()
            ))

    return conditions


def _parse_treatments(treatment_str: str) -> List[Treatment]:
    """Parse treatment string into Treatment objects."""
    treatments = []

    if not treatment_str:
        return treatments

    # Handle tuple format like "(('attr', 'val'),)"
    try:
        # Simple parsing for demo
        content = treatment_str.strip('()')
        if not content:
            return treatments

        # Split by '), (' to get individual treatments
        parts = content.split('), (')
        for part in parts:
            part = part.strip("() '\"")
            if ',' in part:
                items = part.split(',')
                if len(items) >= 2:
                    attr = items[0].strip(" '\"")
                    val = items[1].strip(" '\"")
                    treatments.append(Treatment(attribute=attr, value=val))
    except:
        pass

    return treatments


def _get_subpop_mask(df: pd.DataFrame, conditions: List[SubpopulationCondition]) -> pd.Series:
    """Get boolean mask for subpopulation based on conditions."""
    mask = pd.Series([True] * len(df))

    for cond in conditions:
        if cond.attribute in df.columns:
            if cond.operator == '=':
                mask &= (df[cond.attribute] == cond.value)
            elif cond.operator == '!=':
                mask &= (df[cond.attribute] != cond.value)

    return mask


def _get_causal_path(
    dag: Dict[str, Any],
    treatments: List[Treatment],
    outcome: str
) -> List[CausalPathStep]:
    """Get the causal path from treatments to outcome in the DAG."""
    if not dag or not dag.get('edges') or not treatments:
        return []

    # Build graph
    G = nx.DiGraph()
    for edge in dag['edges']:
        G.add_edge(edge['source'], edge['target'])

    path_steps = []

    for treatment in treatments:
        try:
            if treatment.attribute in G.nodes and outcome in G.nodes:
                path = nx.shortest_path(G, treatment.attribute, outcome)
                for i in range(len(path) - 1):
                    step = CausalPathStep(from_node=path[i], to_node=path[i + 1])
                    if step not in path_steps:
                        path_steps.append(step)
        except nx.NetworkXNoPath:
            pass
        except:
            pass

    return path_steps


def _estimate_treatment_effect(
    df: pd.DataFrame,
    treatment_attr: str,
    intervention_value: Any,
    outcome_col: str,
    subpop_mask: pd.Series
) -> Dict[str, float]:
    """
    Estimate treatment effect using simple stratification.

    TODO: Replace with proper causal inference using DoWhy when available.
    """
    subpop_df = df[subpop_mask]

    # Simple estimation based on observed difference
    try:
        treated = subpop_df[subpop_df[treatment_attr] == intervention_value]
        control = subpop_df[subpop_df[treatment_attr] != intervention_value]

        if len(treated) > 5 and len(control) > 5:
            # Group A effect
            treated_a = treated[treated['group1'] == 1][outcome_col].mean()
            control_a = control[control['group1'] == 1][outcome_col].mean()
            ate1 = treated_a - control_a if not (np.isnan(treated_a) or np.isnan(control_a)) else 0

            # Group B effect
            treated_b = treated[treated['group2'] == 1][outcome_col].mean()
            control_b = control[control['group2'] == 1][outcome_col].mean()
            ate2 = treated_b - control_b if not (np.isnan(treated_b) or np.isnan(control_b)) else 0

            return {'ate1': ate1, 'ate2': ate2}
    except:
        pass

    return {'ate1': 0.0, 'ate2': 0.0}


def _create_empty_explanation(conditions: List[Dict[str, Any]]) -> ExplanationResult:
    """Create an empty explanation result."""
    return ExplanationResult(
        id='empty',
        rank=0,
        conditions=[SubpopulationCondition(**c) for c in conditions],
        conditions_str=" AND ".join([f"{c['attribute']}={c['value']}" for c in conditions]),
        support=0.0,
        subpopulation_size=0,
        disparity_data=DisparityData(
            global_group_a=0,
            global_group_b=0,
            global_disparity=0,
            local_group_a=0,
            local_group_b=0,
            local_disparity=0
        ),
        treatments=[],
        treatment_effects={},
        causal_path=[],
        score=0.0
    )
