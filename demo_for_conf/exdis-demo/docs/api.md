# ExDis API Reference

Base URL: `http://localhost:8000/api`

## Authentication

No authentication required for demo. Sessions are used for data isolation.

---

## Sessions

### Create Session
```http
POST /sessions
```

Creates a new analysis session.

**Response:**
```json
{
  "session_id": "uuid-string",
  "created_at": "2024-01-15T10:30:00Z",
  "status": "active"
}
```

### Get Session
```http
GET /sessions/{session_id}
```

**Response:** Same as Create Session

---

## Datasets

### Upload Dataset
```http
POST /datasets/upload?session_id={session_id}
Content-Type: multipart/form-data

file: <CSV file>
```

**Response:**
```json
{
  "dataset_id": "uuid-string",
  "info": {
    "id": "uuid-string",
    "name": "filename.csv",
    "rows": 1000,
    "columns": 10,
    "column_names": ["col1", "col2", ...]
  },
  "preview": [
    {"col1": "val1", "col2": "val2"},
    ...
  ]
}
```

### Load Sample Dataset
```http
POST /datasets/sample?session_id={session_id}&dataset_name=demo
```

**Response:** Same as Upload Dataset

### Get Column Values
```http
GET /datasets/{dataset_id}/values?column=column_name
```

**Response:**
```json
{
  "column": "column_name",
  "values": ["value1", "value2", ...],
  "count": 5
}
```

### Get Dataset Profile (Optional)
```http
GET /datasets/{dataset_id}/profile
```

**Response:**
```json
{
  "dataset_id": "uuid-string",
  "numeric_columns": ["salary", "age"],
  "categorical_columns": ["gender", "department"],
  "column_stats": {
    "salary": {
      "null_count": 0,
      "unique_count": 450,
      "mean": 65000,
      "std": 15000,
      "min": 30000,
      "max": 120000
    }
  }
}
```

---

## Configuration

### Save Configuration
```http
POST /config?session_id={session_id}
Content-Type: application/json

{
  "outcome_column": "salary",
  "group_column": "gender",
  "group_a_value": "Male",
  "group_b_value": "Female",
  "features": [
    {"name": "education", "mutability": "mutable"},
    {"name": "age", "mutability": "immutable"}
  ]
}
```

**Response:**
```json
{
  "outcome_column": "salary",
  "group_column": "gender",
  "group_a_value": "Male",
  "group_b_value": "Female",
  "features": [...],
  "is_complete": true
}
```

### Get Configuration
```http
GET /config?session_id={session_id}
```

**Response:** Same as Save Configuration

---

## DAG (Causal Graph)

### Save DAG
```http
POST /dag?session_id={session_id}
Content-Type: application/json

{
  "nodes": ["education", "experience", "salary"],
  "edges": [
    {"source": "education", "target": "salary"},
    {"source": "experience", "target": "salary"}
  ]
}
```

**Response:**
```json
{
  "nodes": ["education", "experience", "salary"],
  "edges": [...],
  "is_acyclic": true,
  "warnings": []
}
```

**Warning Example (cycle detected):**
```json
{
  "nodes": [...],
  "edges": [...],
  "is_acyclic": false,
  "warnings": [
    "Graph contains 1 cycle(s). A DAG must be acyclic.",
    "  Cycle: A -> B -> C -> A"
  ]
}
```

### Get DAG
```http
GET /dag?session_id={session_id}
```

**Response:** Same as Save DAG

### Suggest DAG
```http
POST /dag/suggest?session_id={session_id}
```

Returns a heuristically generated DAG based on correlations.

**Response:**
```json
{
  "nodes": ["education", "experience", "salary"],
  "edges": [
    {"source": "education", "target": "salary"}
  ],
  "method": "correlation_heuristic",
  "confidence": 0.5
}
```

---

## Jobs

### Create ExDis Job
```http
POST /jobs/exdis?session_id={session_id}
Content-Type: application/json

{
  "k": 5,
  "threshold_support": 0.05,
  "jaccard_threshold": 0.55
}
```

**Response:**
```json
{
  "job_id": "uuid-string",
  "status": "pending",
  "progress": 0.0,
  "created_at": "2024-01-15T10:30:00Z"
}
```

### Get Job Status
```http
GET /jobs/{job_id}
```

**Response:**
```json
{
  "job_id": "uuid-string",
  "status": "running",  // pending | running | completed | failed
  "progress": 45.0,
  "message": null,
  "created_at": "2024-01-15T10:30:00Z",
  "completed_at": null
}
```

---

## Results

### Get All Explanations
```http
GET /results/{job_id}/explanations
```

**Response:**
```json
{
  "job_id": "uuid-string",
  "total": 5,
  "explanations": [
    {
      "id": "exp_0",
      "rank": 1,
      "conditions": [
        {"attribute": "education", "operator": "=", "value": "PhD"}
      ],
      "conditions_str": "education=PhD",
      "support": 0.15,
      "disparity": 12500.50,
      "disparity_direction": "Group A higher",
      "score": 0.875,
      "treatments": [
        {"attribute": "training", "value": "advanced"}
      ]
    },
    ...
  ]
}
```

### Get Explanation Detail
```http
GET /results/{job_id}/explanations/{exp_id}
```

**Response:**
```json
{
  "id": "exp_0",
  "rank": 1,
  "conditions": [
    {"attribute": "education", "operator": "=", "value": "PhD"}
  ],
  "conditions_str": "education=PhD",
  "support": 0.15,
  "subpopulation_size": 150,
  "disparity_data": {
    "global_group_a": 65000,
    "global_group_b": 58000,
    "global_disparity": 7000,
    "local_group_a": 85000,
    "local_group_b": 72500,
    "local_disparity": 12500
  },
  "treatments": [
    {"attribute": "training", "value": "advanced"}
  ],
  "treatment_effects": {
    "training": {
      "ate1": 5000,
      "ate2": 8000,
      "p_value1": 0.02,
      "p_value2": 0.01
    }
  },
  "causal_path": [
    {"from_node": "training", "to_node": "performance"},
    {"from_node": "performance", "to_node": "salary"}
  ],
  "score": 0.875
}
```

### Get Algorithm Trace
```http
GET /results/{job_id}/trace
```

**Response:**
```json
{
  "job_id": "uuid-string",
  "steps": [
    {
      "step_number": 1,
      "step_name": "Find Subpopulations",
      "description": "Used DivergenceExplorer to find subpopulations with high disparity",
      "candidates": [
        {"conditions_str": "education=PhD", "score": 0.9, "selected": true},
        {"conditions_str": "age=55+", "score": 0.7, "selected": false, "rejection_reason": "overlap > threshold"}
      ],
      "selected": "education=PhD"
    }
  ]
}
```

---

## Recompute Explanation

### Recompute with Modified Conditions
```http
POST /explanations/recompute?session_id={session_id}
Content-Type: application/json

{
  "conditions": [
    {"attribute": "education", "operator": "=", "value": "Master"},
    {"attribute": "experience", "operator": "=", "value": "10+"}
  ],
  "treatment": {"attribute": "training", "value": "advanced"}
}
```

**Response:**
```json
{
  "explanation": {
    // Same structure as Get Explanation Detail
  },
  "is_valid": true,
  "warnings": []
}
```

---

## What-If Simulation

### Run Simulation
```http
POST /simulate?session_id={session_id}
Content-Type: application/json

{
  "conditions": [
    {"attribute": "education", "operator": "=", "value": "PhD"}
  ],
  "treatment_attribute": "training",
  "intervention_value": "advanced"
}
```

**Response:**
```json
{
  "before_disparity": 12500.50,
  "after_disparity": 8200.25,
  "disparity_change": -4300.25,
  "disparity_change_percent": -34.4,
  "explanation_text": "Setting training to advanced would reduce the disparity by 4300.25 (34.4%) for the 150 individuals in this subpopulation.",
  "affected_subpopulation_size": 150,
  "causal_path": [
    {"from_node": "training", "to_node": "salary"}
  ],
  "chart_data": {
    "labels": ["Group A", "Group B"],
    "before": [85000, 72500],
    "after": [82000, 73800],
    "treatment": "training",
    "intervention_value": "advanced"
  }
}
```

---

## Error Responses

All endpoints return errors in this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

Common HTTP status codes:
- `400` - Bad Request (invalid input)
- `404` - Not Found (session/dataset/job not found)
- `500` - Internal Server Error

---

## Rate Limits

No rate limits for demo. Production deployment should implement appropriate limits.

---

## OpenAPI Documentation

Interactive API documentation available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
