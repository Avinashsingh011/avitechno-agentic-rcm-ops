# AVITECHNO Agentic RCM Ops

![AGENTIC RCM OPS — AVITECHNO engineering portfolio](https://raw.githubusercontent.com/Avinashsingh011/Avinashsingh011/929b863e5ddd331fff76c8055095905acc5c620a/project-banners/agentic-rcm.svg)

[View my professional engineering portfolio](https://github.com/Avinashsingh011)  ·  [AVITECHNO](https://avitechno.in/)  ·  [LinkedIn](https://www.linkedin.com/in/avinashkumar3005/)


A portfolio demonstration for the **AI & Automation Team Lead – Agentic AI** role. It pairs a branded browser-local showcase with a runnable FastAPI, SQLite, Docker Compose and read-only MCP prototype.

> **Demo data only.** This is not a production healthcare system. Do not enter real patient information or expose this starter directly to the public internet.

## Public showcase

After GitHub Pages is enabled, the portfolio site is served from the `site/` folder. The included GitHub Actions workflow deploys it on every push to `main`. The page includes the AVITECHNO branding, tiger favicon, interactive browser-local simulation and source download.

The public showcase is a static simulation. It does not connect to the FastAPI database or process real claims.

## Run the application locally

Requirements: Docker Desktop with Compose, or Python 3.11+.

```powershell
Copy-Item .env.example .env
# For local-only demo, the API key may stay blank.
docker compose up --build
```

Open `http://localhost:8000` (interactive API docs: `/docs`; health: `/healthz`). If port 8000 is already occupied, change the host side of `ports` in `compose.yaml`, for example `"127.0.0.1:8010:8000"`, then open `http://localhost:8010`.

For Python without Docker:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Interview preparation

- [Interview Q&A](docs/INTERVIEW_QA.md)
- [Project walkthrough](docs/PROJECT_WALKTHROUGH.md)

## What the prototype demonstrates

- Validated synthetic denial intake and deterministic triage.
- Reviewer-ready draft with an explicit human approval boundary.
- Audit events for processing and reviewer decisions.
- Read-only MCP tools for case context and review preparation.
- Dockerized local launch, health check, and SQLite persistence.

The workflow does not submit claims or appeals to payers. Before any real deployment, add approved identity/access controls, security and privacy reviews, managed persistence, observability, evaluation, and operational controls.
