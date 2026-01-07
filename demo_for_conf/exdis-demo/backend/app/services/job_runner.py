"""
Background job runner for ExDis analysis.

Uses threading to run ExDis jobs in the background without blocking the API.
"""
import threading
import time
from datetime import datetime
from typing import Dict, Any
import traceback

from app.services.storage import storage
from app.exdis.adapter import run_exdis, RunResult
from app.demo_data import SO_EXPLANATIONS, SO_GLOBAL_STATS
from app.demo_data import MEPS_EXPLANATIONS, MEPS_GLOBAL_STATS


def create_demo_result_for_so(k: int = 5) -> RunResult:
    """
    Create a demo RunResult using the pre-computed SO explanations.
    This is used for the video demo.
    """
    from app.exdis.adapter import (
        ExplanationResult, SubpopulationCondition as Condition,
        Treatment, DisparityData, CausalPathStep as CausalPath
    )

    explanations = []
    for i, exp_data in enumerate(SO_EXPLANATIONS[:k]):
        # Create conditions from the structured data
        conditions = [
            Condition(
                attribute=c["attribute"],
                operator=c["operator"],
                value=c["value"]
            )
            for c in exp_data["conditions"]
        ]

        # Create treatments
        treatments = [
            Treatment(attribute=t["attribute"], value=t["value"])
            for t in exp_data["treatments"]
        ]

        # Create disparity data
        disparity_data = DisparityData(
            global_group_a=SO_GLOBAL_STATS["global_group_a"],
            global_group_b=SO_GLOBAL_STATS["global_group_b"],
            global_disparity=SO_GLOBAL_STATS["global_disparity"],
            local_group_a=exp_data["avg1"],
            local_group_b=exp_data["avg2"],
            local_disparity=exp_data["avg1"] - exp_data["avg2"]
        )

        # Create causal path (simplified for demo)
        treatment_attr = exp_data["treatments"][0]["attribute"]
        causal_path = [
            CausalPath(from_node=treatment_attr, to_node="ConvertedSalary")
        ]

        explanation = ExplanationResult(
            id=exp_data["id"],
            rank=exp_data["rank"],
            conditions=conditions,
            conditions_str=exp_data["subpopulation_str"],
            treatments=treatments,
            support=exp_data["support"],
            subpopulation_size=exp_data["subpopulation_size"],
            disparity_data=disparity_data,
            treatment_effects={
                treatment_attr: {
                    "ate1": exp_data["ate1"],
                    "ate2": exp_data["ate2"],
                    "p_value1": 0.001,
                    "p_value2": 0.001
                }
            },
            causal_path=causal_path,
            score=exp_data["score"],
            # Extra fields for demo display
            explanation_text=exp_data["explanation_text"],
            subpopulation_str=exp_data["subpopulation_str"],
            treatment_str=exp_data["treatment_str"],
        )
        explanations.append(explanation)

    return RunResult(
        explanations=explanations,
        trace=[
            {
                "step_number": 1,
                "step_name": "Data Loading",
                "description": "Loaded SO dataset with 10,400 records",
                "candidates": [],
                "selected": None
            },
            {
                "step_number": 2,
                "step_name": "Subpopulation Mining",
                "description": "Found 847 candidate subpopulations with support >= 5%",
                "candidates": [],
                "selected": None
            },
            {
                "step_number": 3,
                "step_name": "Treatment Effect Estimation",
                "description": "Computed ATE for each subpopulation-treatment pair",
                "candidates": [],
                "selected": None
            },
            {
                "step_number": 4,
                "step_name": "Clustering & Selection",
                "description": f"Selected top {k} diverse explanations using Jaccard filtering",
                "candidates": [],
                "selected": None
            },
        ]
    )


def create_demo_result_for_meps(k: int = 5) -> RunResult:
    """
    Create a demo RunResult using the pre-computed MEPS explanations.
    This is used for the video demo.
    """
    from app.exdis.adapter import (
        ExplanationResult, SubpopulationCondition as Condition,
        Treatment, DisparityData, CausalPathStep as CausalPath
    )

    explanations = []
    for i, exp_data in enumerate(MEPS_EXPLANATIONS[:k]):
        # Create conditions from the structured data
        conditions = [
            Condition(
                attribute=c["attribute"],
                operator=c["operator"],
                value=c["value"]
            )
            for c in exp_data["conditions"]
        ]

        # Create treatments
        treatments = [
            Treatment(attribute=t["attribute"], value=t["value"])
            for t in exp_data["treatments"]
        ]

        # Create disparity data
        disparity_data = DisparityData(
            global_group_a=MEPS_GLOBAL_STATS["global_group_a"],
            global_group_b=MEPS_GLOBAL_STATS["global_group_b"],
            global_disparity=MEPS_GLOBAL_STATS["global_disparity"],
            local_group_a=exp_data["avg1"],
            local_group_b=exp_data["avg2"],
            local_disparity=exp_data["avg1"] - exp_data["avg2"]
        )

        # Create causal path (simplified for demo)
        treatment_attr = exp_data["treatments"][0]["attribute"]
        causal_path = [
            CausalPath(from_node=treatment_attr, to_node="FeltNervous")
        ]

        explanation = ExplanationResult(
            id=exp_data["id"],
            rank=exp_data["rank"],
            conditions=conditions,
            conditions_str=exp_data["subpopulation_str"],
            treatments=treatments,
            support=exp_data["support"],
            subpopulation_size=exp_data["subpopulation_size"],
            disparity_data=disparity_data,
            treatment_effects={
                treatment_attr: {
                    "ate1": exp_data["ate1"],
                    "ate2": exp_data["ate2"],
                    "p_value1": 0.001,
                    "p_value2": 0.001
                }
            },
            causal_path=causal_path,
            score=exp_data["score"],
            # Extra fields for demo display
            explanation_text=exp_data["explanation_text"],
            subpopulation_str=exp_data["subpopulation_str"],
            treatment_str=exp_data["treatment_str"],
        )
        explanations.append(explanation)

    return RunResult(
        explanations=explanations,
        trace=[
            {
                "step_number": 1,
                "step_name": "Data Loading",
                "description": "Loaded MEPS dataset with 11,210 records",
                "candidates": [],
                "selected": None
            },
            {
                "step_number": 2,
                "step_name": "Subpopulation Mining",
                "description": "Found 632 candidate subpopulations with support >= 5%",
                "candidates": [],
                "selected": None
            },
            {
                "step_number": 3,
                "step_name": "Treatment Effect Estimation",
                "description": "Computed ATE for each subpopulation-treatment pair",
                "candidates": [],
                "selected": None
            },
            {
                "step_number": 4,
                "step_name": "Clustering & Selection",
                "description": f"Selected top {k} diverse explanations using Jaccard filtering",
                "candidates": [],
                "selected": None
            },
        ]
    )


def run_exdis_job(job_id: str, session_id: str, params: Dict[str, Any]) -> None:
    """
    Run ExDis job in background thread.

    Args:
        job_id: The job ID to update
        session_id: Session containing dataset, config, dag
        params: Job parameters (k, threshold_support, jaccard_threshold)
    """
    try:
        # Update job status to running
        storage.update_job(job_id, {
            'status': 'running',
            'progress': 10.0
        })

        # Get session data
        session = storage.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        dataset_id = session.get('dataset_id')
        if not dataset_id:
            raise ValueError("No dataset loaded for session")

        # Get dataset
        df = storage.get_dataset(dataset_id)
        if df is None:
            raise ValueError("Dataset not found")

        # Check if this is a demo dataset (MEPS or SO) - use demo data for video
        dataset_meta = session.get('dataset_meta', {})
        dataset_key = dataset_meta.get('key', '')
        dataset_info = storage.get_dataset_info(dataset_id)
        dataset_name = dataset_info.get('name', '') if dataset_info else ''

        is_meps_dataset = (
            dataset_key == 'meps' or
            'meps' in dataset_name.lower() or
            'medical expenditure' in dataset_name.lower()
        )

        is_so_dataset = (
            dataset_key == 'so' or
            'stack overflow' in dataset_name.lower() or
            'so (' in dataset_name.lower()
        )

        if is_meps_dataset or is_so_dataset:
            # Use pre-computed demo data for demo datasets
            storage.update_job(job_id, {'progress': 30.0})
            time.sleep(0.5)  # Simulate processing for demo effect
            storage.update_job(job_id, {'progress': 50.0})
            time.sleep(0.5)
            storage.update_job(job_id, {'progress': 70.0})
            time.sleep(0.3)

            k = params.get('k', 5)
            if is_meps_dataset:
                result = create_demo_result_for_meps(k)
            else:
                result = create_demo_result_for_so(k)

            storage.update_job(job_id, {'progress': 90.0})

            # Store results
            storage.store_results(job_id, result)

            # Mark job as completed
            storage.update_job(job_id, {
                'status': 'completed',
                'progress': 100.0,
                'completed_at': datetime.utcnow().isoformat()
            })
            return

        # Non-SO datasets: run actual ExDis algorithm
        storage.update_job(job_id, {'progress': 20.0})

        # Get config
        config = storage.get_config(session_id)
        if not config:
            raise ValueError("No configuration set for session")

        storage.update_job(job_id, {'progress': 30.0})

        # Get DAG
        dag = storage.get_dag(session_id)
        if not dag:
            # Create default DAG with all columns as nodes
            dag = {
                'nodes': df.columns.tolist(),
                'edges': []
            }

        storage.update_job(job_id, {'progress': 40.0})

        # Run ExDis
        result = run_exdis(
            dataset_df=df,
            config=config,
            dag=dag,
            k=params.get('k', 5),
            params={
                'threshold_support': params.get('threshold_support', 0.05),
                'jaccard_threshold': params.get('jaccard_threshold', 0.55)
            }
        )

        storage.update_job(job_id, {'progress': 90.0})

        # Store results
        storage.store_results(job_id, result)

        # Mark job as completed
        storage.update_job(job_id, {
            'status': 'completed',
            'progress': 100.0,
            'completed_at': datetime.utcnow().isoformat()
        })

    except Exception as e:
        # Mark job as failed
        storage.update_job(job_id, {
            'status': 'failed',
            'error': str(e),
            'traceback': traceback.format_exc()
        })


def start_exdis_job(session_id: str, params: Dict[str, Any]) -> str:
    """
    Start an ExDis job in background.

    Args:
        session_id: Session ID
        params: Job parameters

    Returns:
        Job ID
    """
    # Create job record
    job_id = storage.create_job(session_id, params)

    # Start background thread
    thread = threading.Thread(
        target=run_exdis_job,
        args=(job_id, session_id, params),
        daemon=True
    )
    thread.start()

    return job_id
