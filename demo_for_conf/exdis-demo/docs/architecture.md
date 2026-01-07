# ExDis Platform - Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                          │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────────────────┐ │
│  │  Data   │→ │Features │→ │  Graph  │→ │    Explanations     │ │
│  │  Page   │  │  Page   │  │  Page   │  │        Page         │ │
│  └─────────┘  └─────────┘  └─────────┘  └─────────────────────┘ │
│                            ↓                                     │
│                    Zustand State Store                           │
│                            ↓                                     │
│                      API Client (Axios)                          │
└────────────────────────────│────────────────────────────────────┘
                             │ HTTP/REST
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                       Backend (FastAPI)                          │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                      API Routes                              ││
│  │  /sessions  /datasets  /config  /dag  /jobs  /results       ││
│  └─────────────────────────│────────────────────────────────────┘│
│                            ↓                                     │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                      Services                                ││
│  │     Storage (in-memory)    │    Job Runner (threading)      ││
│  └─────────────────────────────────────────────────────────────┘│
│                            ↓                                     │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                   ExDis Adapter Layer                        ││
│  │   run_exdis()  │  simulate_intervention()  │  suggest_dag() ││
│  └─────────────────────────│────────────────────────────────────┘│
└────────────────────────────│────────────────────────────────────┘
                             │ Python imports
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                    ExDis Algorithm (Existing)                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │ Divergence  │→ │   Find      │→ │  Clustering │              │
│  │  Explorer   │  │  Treatments │  │  & Selection│              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘
```

## Component Overview

### Frontend (React + TypeScript + Vite)

| Component | Purpose |
|-----------|---------|
| `App.tsx` | Main application shell with session management |
| `Breadcrumbs.tsx` | Navigation between wizard steps |
| `DataPage.tsx` | Screen 1: Dataset upload and preview |
| `FeaturesPage.tsx` | Screen 2: Configure outcome, groups, mutability |
| `GraphPage.tsx` | Screen 3: Cytoscape-based DAG editor |
| `ExplanationsPage.tsx` | Screen 4: Results explorer with what-if |
| `useStore.ts` | Zustand global state management |
| `client.ts` | API client for backend communication |

### Backend (FastAPI)

| Module | Purpose |
|--------|---------|
| `main.py` | FastAPI application entry point |
| `routes.py` | All REST API endpoints |
| `schemas.py` | Pydantic models for request/response |
| `storage.py` | In-memory session and data storage |
| `job_runner.py` | Background job execution |
| `adapter.py` | ExDis algorithm integration layer |

### ExDis Adapter Layer

The adapter (`backend/app/exdis/adapter.py`) is the critical integration point:

```python
# Main functions exposed by adapter
run_exdis(dataset_df, config, dag, k, params) -> RunResult
get_explanation_detail(run_result, exp_id) -> ExplanationDetail
recompute_explanation(dataset_df, config, dag, conditions, treatment) -> ExplanationDetail
simulate_intervention(dataset_df, config, dag, conditions, treatment, value) -> WhatIfResult
suggest_dag(dataset_df, config) -> DAG
validate_dag(edges) -> (is_valid, warnings)
```

## Data Flow

### 1. Session Initialization
```
User opens app → Frontend calls POST /sessions → Backend creates session → Session ID stored in frontend state
```

### 2. Dataset Loading
```
User uploads CSV → POST /datasets/upload → Backend stores in memory → Frontend displays preview
```

### 3. Configuration
```
User selects outcome/groups → POST /config → Backend validates and stores → Frontend enables next step
```

### 4. DAG Editing
```
User edits graph → POST /dag → Backend validates acyclicity → Warnings shown if cycles
```

### 5. Analysis Execution
```
User clicks Run → POST /jobs/exdis → Backend starts thread → Frontend polls GET /jobs/{id}
→ When complete → GET /results/{id}/explanations → Display results
```

### 6. What-If Simulation
```
User selects treatment → POST /simulate → Backend runs causal simulation → Display before/after
```

## Key Design Decisions

### 1. In-Memory Storage
- No database required for demo simplicity
- Session-based data isolation
- Fast iteration during demos

### 2. Background Jobs
- Threading for long-running ExDis analysis
- Progress polling from frontend
- Non-blocking user experience

### 3. Adapter Pattern
- Clean separation from ExDis internals
- Easy to mock for testing
- Graceful fallback when ExDis unavailable

### 4. Progressive Disclosure
- Wizard-based flow guides users
- Advanced options hidden by default
- Tooltips explain concepts simply

## Technology Stack

| Layer | Technology | Rationale |
|-------|------------|-----------|
| Frontend Framework | React 18 | Component-based, large ecosystem |
| Type Safety | TypeScript | Catch errors early, better DX |
| Build Tool | Vite | Fast HMR, modern bundling |
| Styling | Tailwind CSS | Utility-first, rapid development |
| State Management | Zustand | Simple, minimal boilerplate |
| Graph Visualization | Cytoscape.js | Interactive, customizable |
| Backend Framework | FastAPI | Async, automatic OpenAPI docs |
| Data Processing | pandas | Standard for data manipulation |
| Causal Graphs | networkx | Graph algorithms, DOT support |
| Causal Inference | DoWhy | ATE estimation, causal models |

## Security Considerations

- File uploads limited to CSV only
- File size limits enforced
- No persistent storage of sensitive data
- Session isolation prevents cross-user access
- Input validation on all endpoints

## Performance Considerations

- Lazy loading of heavy libraries (Cytoscape)
- Pagination for large result sets
- Background processing for analysis
- Optimistic UI updates where possible
