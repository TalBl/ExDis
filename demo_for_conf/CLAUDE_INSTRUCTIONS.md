# ExDis Platform – Full Implementation Instructions

You are Claude Code acting as a senior full-stack engineer.

Your task is to implement a **local-runnable demo platform** for the ExDis system (Causal Explanations for Disparate Trends).  
The ExDis algorithm itself is **already implemented** and will be provided as Python code by the user.

Your job is to build the **frontend + backend demo system** that wraps around ExDis and exposes it through a clean, user-friendly, interactive UI.

This is an **academic demo** for VLDB-style audiences:
- users are **not causal experts**
- clarity, transparency, and interaction matter more than raw performance
- the system must feel professional and explainable

---

## 1. High-level Architecture

### Stack
- **Frontend:** React + TypeScript + Vite
  - Graph editor: Cytoscape.js
  - Charts: Plotly.js
  - Styling: Tailwind CSS or plain CSS (choose one and configure)
- **Backend:** FastAPI (Python 3.11+)
  - pandas for data handling
  - BackgroundTasks or threading for async jobs
  - In-memory storage (NO Docker, NO Celery)
- **ExDis:** Existing Python implementation (provided by user)

### Key rule
❗ Do **NOT** re-implement ExDis logic.  
❗ Integrate it via a clean adapter layer.

---

## 2. Repository Structure (must follow)

exdis-demo/
├── frontend/
├── backend/
├── docs/
├── scripts/
└── README.md

---

## 3. User Interface – 4 Screen Wizard

Always show breadcrumb navigation:

**Data → Features → Graph → Explanations**

Use progressive disclosure: advanced panels hidden by default.

---

### Screen 1: Data
**Goal:** Load dataset safely

- Upload CSV
- Load built-in sample dataset
- Show:
  - first 10 rows
  - number of rows / columns
- “Next” disabled until dataset loaded

---

### Screen 2: Features
**Goal:** Define comparison in plain language

- Outcome column dropdown
- Group feature dropdown
- Group A value dropdown
- Group B value dropdown
- Feature list:
  - toggle Immutable 🔒 / Mutable 🔧
- Tooltips explaining concepts simply
- Save config to backend

---

### Screen 3: Causal Graph (DAG)
**Goal:** Make causal assumptions visible but optional

- Cytoscape graph:
  - nodes = dataset columns
  - edges = causal influence
- Interactions:
  - click A → click B = add edge
  - click edge = remove
- Buttons:
  - Reset DAG
  - Suggest DAG (backend heuristic OK)
- Help panel:
  - explain DAG in simple language
- Save DAG to backend

---

### Screen 4: Explanation Explorer
**Goal:** Show where disparities occur and why

#### Main layout
- Left panel: explanation cards (top-k)
- Right panel: selected explanation details

#### Explanation details must include
1. Global vs Local disparity chart
2. Subpopulation tags (conditions)
3. “Edit conditions” panel:
   - add/remove filters
   - recompute explanation
4. **What-If panel (counterfactual simulation):**
   - choose treatment feature
   - slider changes intervention
   - show before/after disparity
   - short natural-language explanation
   - only simulate within the selected subpopulation
5. Highlight causal path (list + optional DAG highlight)

#### Optional (collapsed by default)
**Algorithm transparency panel**
- Step-by-step greedy selection trace
- Show:
  - chosen candidates
  - rejected candidates + reason (overlap, low utility)

---

## 4. Backend API (must implement)

### Sessions
- `POST /sessions` → `{session_id}`
- `GET /sessions/{session_id}`

### Datasets
- `POST /datasets/upload`
- `POST /datasets/sample`
- `GET /datasets/{id}/values?column=COL`
- (optional) `GET /datasets/{id}/profile`

### Config
- `POST /config`
- `GET /config`

### DAG
- `POST /dag` (validate acyclic, return warnings)
- `GET /dag`
- `POST /dag/suggest`

### Jobs (ExDis)
- `POST /jobs/exdis`
- `GET /jobs/{job_id}`

### Results
- `GET /results/{job_id}/explanations`
- `GET /results/{job_id}/explanations/{exp_id}`
- `GET /results/{job_id}/trace`

### Edit Explanation
- `POST /explanations/recompute`

### What-If Simulation
- `POST /simulate`

All endpoints must return clean JSON with user-friendly warnings when needed.

---

## 5. ExDis Adapter (CRITICAL)

Create a **single adapter layer** so the web app never touches ExDis internals directly.

**Location:**
backend/app/exdis/adapter.py


### Adapter interface (must exist)

```python
run_exdis(
    dataset_df,
    config,
    dag,
    k,
    params
) -> RunResult

get_explanation_detail(
    run_result,
    exp_id
) -> ExplanationDetail

recompute_explanation(
    dataset_df,
    config,
    dag,
    conditions,
    treatment=None
) -> ExplanationDetail

simulate_intervention(
    dataset_df,
    config,
    dag,
    conditions,
    treatment,
    intervention
) -> WhatIfResult


If the provided ExDis code already has similar functions:

wrap them here

translate outputs into UI-friendly schemas

Add TODO comments only where real ExDis behavior is unknown.

6. What-If Simulation Semantics (Important)

Do NOT modify the dataset

Do NOT apply intervention globally

Apply intervention only to the selected subpopulation

Use ExDis causal estimates if available

Otherwise, provide a clean interface and placeholder logic with TODO

Return:

before disparity

after disparity

chart-ready data

short explanation text

affected causal path

7. Local Development Requirements

NO Docker.

Backend
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

Frontend
cd frontend
npm install
npm run dev


Frontend must call backend at http://localhost:8000.

8. Deliverables

You must generate:

Full codebase (all files)

README.md with setup + run instructions

docs/architecture.md

docs/api.md

Code must be:

clean

commented

deterministic where possible

suitable for an academic demo

9. Quality Expectations

Progressive disclosure in UI

No jargon without tooltip

Safe defaults

greClear error messages

Collapsible advanced panels

Professional structure suitable for VLDB demo