# AI Control Plane

Enterprise control plane for registering, governing, running, monitoring, and evaluating AI agents in a financial-services environment.

The platform is designed for executive and governance demos where leaders need to see how agents are controlled before production use: model routing, policy checks, audit evidence, safety evaluation, operational metrics, and a polished Streamlit dashboard.

## Key Capabilities

- Agent registry for onboarding, activating, and managing AI agents.
- Model gateway for routing requests across local Ollama models with configured fallback behavior.
- Governance engine with audit logging, prompt-safety checks, PII-aware controls, and policy evidence.
- Agent orchestration layer for running governed workflows through the API.
- Evaluation dashboard with pass rate, safety failures, relevance, faithfulness, and latency metrics.
- Executive Streamlit UI for leadership demos and governance walkthroughs.
- Demo data scripts for registering agents and seeding production-style evaluation scorecards.

## Architecture

```text
ui/app.py                         Streamlit executive dashboard
api/main.py                       FastAPI platform API
ai_platform/agent_registry        Agent registration and lifecycle
ai_platform/model_gateway         Model routing and fallback logic
ai_platform/governance            Policy checks and audit trail
ai_platform/orchestration         Agent execution engine
ai_platform/evaluation            Evaluation scoring and scorecards
ai_platform/tool_registry         Tool registration and execution helpers
scripts/                          Demo setup and evaluation seed scripts
tests/                            Automated tests
```

## Prerequisites

- Python 3.11 recommended.
- Ollama installed and running locally.
- At least one local Ollama model available.

Useful Ollama commands:

```powershell
ollama serve
ollama list
ollama pull llama3.2
ollama pull mistral:7b
ollama pull phi3:mini
```

## Setup

From PowerShell:

```powershell
cd C:\Users\Shripriya\ai-control-plane
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r Requirements.txt
```

If PowerShell blocks activation, run this once for the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

## Run The Platform

Start the FastAPI backend:

```powershell
cd C:\Users\Shripriya\ai-control-plane
.\venv\Scripts\Activate.ps1
python -m uvicorn api.main:app --reload --port 8000
```

Open these API URLs:

- API health: http://127.0.0.1:8000/health
- API documentation: http://127.0.0.1:8000/docs

Start the Streamlit dashboard in a second terminal:

```powershell
cd C:\Users\Shripriya\ai-control-plane
.\venv\Scripts\Activate.ps1
python -m streamlit run ui/app.py
```

Open the UI:

- Streamlit dashboard: http://localhost:8501

If the API is running on a different host or port, set:

```powershell
$env:AI_CONTROL_PLANE_API="http://127.0.0.1:8000"
python -m streamlit run ui/app.py
```

## Prepare Demo Data

Register and activate sample demo agents:

```powershell
python -m scripts.setup_demo_agents
```

Seed executive evaluation scorecards with a 90% demo pass rate and sample safety-breach failures:

```powershell
python -m scripts.seed_demo_evaluations
```

Optional full demo population:

```powershell
python -m scripts.populate_demo_data
```

Note: the current demo registry and evaluation store are in-memory. If the API server restarts, run the demo setup scripts again.

## Suggested Demo Flow

1. Start Ollama, the FastAPI backend, and the Streamlit dashboard.
2. Open the Platform Overview tab and show active agents, model gateway status, audit evidence, and governance metrics.
3. Open Run Agent, select an active agent, and submit a business question.
4. Show the response metadata, model used, latency, and evaluation outcome.
5. Open Evaluation Metrics and highlight the pass rate, scorecard, recent safety-breach failure, and production-readiness evidence.
6. Open Governance and Audit to show readable audit logs with agent context and control outcomes.

## Troubleshooting

If Streamlit shows an API connection error:

```powershell
python -m uvicorn api.main:app --reload --port 8000
```

If agent execution times out, use a smaller local model or increase the UI timeout:

```powershell
$env:AI_CONTROL_PLANE_TIMEOUT="300"
python -m streamlit run ui/app.py
```

If a model is missing:

```powershell
ollama list
ollama pull mistral:7b
ollama pull phi3:mini
```

## Testing

```powershell
python -m pytest
```

## Repository Hygiene

Virtual environments, caches, logs, generated run files, and local Streamlit secrets are excluded from Git through `.gitignore`.
