"""
In-memory storage service for session data.

This provides a simple in-memory storage solution for the demo.
No external databases or persistence required.
"""
from typing import Dict, Any, Optional
from datetime import datetime
import uuid
import pandas as pd
from threading import Lock


class StorageService:
    """Thread-safe in-memory storage for sessions, datasets, and jobs."""

    def __init__(self):
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._datasets: Dict[str, pd.DataFrame] = {}
        self._configs: Dict[str, Dict[str, Any]] = {}
        self._dags: Dict[str, Dict[str, Any]] = {}
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._results: Dict[str, Any] = {}
        self._lock = Lock()

    # ========================================================================
    # Sessions
    # ========================================================================

    def create_session(self) -> str:
        """Create a new session and return its ID."""
        session_id = str(uuid.uuid4())
        with self._lock:
            self._sessions[session_id] = {
                'id': session_id,
                'created_at': datetime.utcnow().isoformat(),
                'status': 'active',
                'dataset_id': None,
                'config_id': None,
                'dag_id': None
            }
        return session_id

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session by ID."""
        return self._sessions.get(session_id)

    def update_session(self, session_id: str, updates: Dict[str, Any]) -> bool:
        """Update session data."""
        with self._lock:
            if session_id in self._sessions:
                self._sessions[session_id].update(updates)
                return True
        return False

    # ========================================================================
    # Datasets
    # ========================================================================

    def store_dataset(self, df: pd.DataFrame, name: str = "uploaded") -> str:
        """Store a dataset and return its ID."""
        dataset_id = str(uuid.uuid4())
        with self._lock:
            self._datasets[dataset_id] = {
                'df': df,
                'name': name,
                'created_at': datetime.utcnow().isoformat()
            }
        return dataset_id

    def get_dataset(self, dataset_id: str) -> Optional[pd.DataFrame]:
        """Get dataset DataFrame by ID."""
        data = self._datasets.get(dataset_id)
        return data['df'] if data else None

    def get_dataset_info(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        """Get dataset metadata."""
        data = self._datasets.get(dataset_id)
        if not data:
            return None
        df = data['df']
        return {
            'id': dataset_id,
            'name': data['name'],
            'rows': len(df),
            'columns': len(df.columns),
            'column_names': df.columns.tolist(),
            'created_at': data['created_at']
        }

    def get_column_values(self, dataset_id: str, column: str) -> Optional[list]:
        """Get unique values for a column."""
        df = self.get_dataset(dataset_id)
        if df is None or column not in df.columns:
            return None
        return df[column].dropna().unique().tolist()

    # ========================================================================
    # Configurations
    # ========================================================================

    def store_config(self, session_id: str, config: Dict[str, Any]) -> str:
        """Store configuration for a session."""
        config_id = f"config_{session_id}"
        with self._lock:
            self._configs[config_id] = {
                'session_id': session_id,
                'config': config,
                'created_at': datetime.utcnow().isoformat()
            }
            if session_id in self._sessions:
                self._sessions[session_id]['config_id'] = config_id
        return config_id

    def get_config(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a session."""
        config_id = f"config_{session_id}"
        data = self._configs.get(config_id)
        return data['config'] if data else None

    # ========================================================================
    # DAGs
    # ========================================================================

    def store_dag(self, session_id: str, dag: Dict[str, Any]) -> str:
        """Store DAG for a session."""
        dag_id = f"dag_{session_id}"
        with self._lock:
            self._dags[dag_id] = {
                'session_id': session_id,
                'dag': dag,
                'created_at': datetime.utcnow().isoformat()
            }
            if session_id in self._sessions:
                self._sessions[session_id]['dag_id'] = dag_id
        return dag_id

    def get_dag(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get DAG for a session."""
        dag_id = f"dag_{session_id}"
        data = self._dags.get(dag_id)
        return data['dag'] if data else None

    # ========================================================================
    # Jobs
    # ========================================================================

    def create_job(self, session_id: str, params: Dict[str, Any]) -> str:
        """Create a new job."""
        job_id = str(uuid.uuid4())
        with self._lock:
            self._jobs[job_id] = {
                'id': job_id,
                'session_id': session_id,
                'status': 'pending',
                'progress': 0.0,
                'params': params,
                'created_at': datetime.utcnow().isoformat(),
                'completed_at': None,
                'error': None
            }
        return job_id

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job by ID."""
        return self._jobs.get(job_id)

    def update_job(self, job_id: str, updates: Dict[str, Any]) -> bool:
        """Update job status."""
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(updates)
                return True
        return False

    # ========================================================================
    # Results
    # ========================================================================

    def store_results(self, job_id: str, results: Any) -> None:
        """Store job results."""
        with self._lock:
            self._results[job_id] = results

    def get_results(self, job_id: str) -> Optional[Any]:
        """Get job results."""
        return self._results.get(job_id)


# Singleton instance
storage = StorageService()
