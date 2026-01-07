# ExDis Platform

A local-runnable demo platform for the ExDis system (Causal Explanations for Disparate Trends).

## Overview

ExDis is an algorithm that discovers and explains disparities between demographic groups in datasets. This demo platform provides an interactive web interface to:

1. **Load Data** - Upload CSV files or use built-in sample datasets
2. **Configure Features** - Define outcomes, groups, and feature mutability
3. **Edit Causal Graph** - Visualize and modify the causal DAG
4. **Explore Explanations** - View subpopulations with disparities and simulate interventions

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- npm 9+

### Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at http://localhost:5173 and connects to the backend at http://localhost:8000.

## Project Structure

```
exdis-demo/
├── frontend/           # React + TypeScript + Vite
│   ├── src/
│   │   ├── components/ # Reusable UI components
│   │   ├── pages/      # 4-screen wizard pages
│   │   ├── hooks/      # Custom React hooks
│   │   ├── api/        # Backend API client
│   │   └── types/      # TypeScript type definitions
│   └── ...
├── backend/            # FastAPI Python
│   ├── app/
│   │   ├── api/        # API route handlers
│   │   ├── exdis/      # ExDis adapter layer
│   │   ├── models/     # Pydantic schemas
│   │   └── services/   # Business logic
│   └── ...
├── docs/               # Documentation
│   ├── architecture.md
│   └── api.md
├── scripts/            # Utility scripts
└── README.md
```

## Documentation

- [Architecture Overview](docs/architecture.md)
- [API Reference](docs/api.md)

## Features

- **4-Screen Wizard**: Progressive disclosure interface (Data → Features → Graph → Explanations)
- **Interactive DAG Editor**: Cytoscape.js-based causal graph editor
- **What-If Simulation**: Counterfactual analysis within subpopulations
- **Algorithm Transparency**: Optional step-by-step trace of the ExDis algorithm

## License

Academic research use only.
