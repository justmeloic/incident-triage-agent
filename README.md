# Incident Triage Agent

A Google ADK multi-agent system that turns an operational incident report into a
validated severity classification, evidence-backed investigation, and reversible
remediation proposal. Production-changing actions always stop for human approval.

## Problem and solution

Incident response is slowed by inconsistent classification, speculative diagnosis,
and unsafe pressure to act. This agent coordinates three focused specialists while
preserving an auditable boundary between analysis and execution.

## Architecture

```mermaid
flowchart LR
    U[Operator] --> C[Coordinator]
    C --> P[Sequential pipeline]
    P --> F[Flash classifier]
    F --> R[Pro investigator]
    R --> M[Pro remediation planner]
    M -->|production change| H{Human approval}
    C <--> S[(Async SQLite memory)]
    C --> O[JSON logs and OTel traces]
```

The coordinator constitution requires evidence, uncertainty disclosure, data
minimization, schema validation, and an explicit approval stop. Flash handles fast
classification; Pro handles investigation and remediation planning.

## Run locally

Prerequisites: Python 3.11+, a Google Cloud project with Vertex AI enabled, and
Application Default Credentials.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
gcloud auth application-default login
set -a && source .env && set +a
adk web src
```

Open the URL printed by ADK, choose `incident_triage_agent`, and try:

> Checkout requests have returned 503 since release-42. All customers are unable
> to purchase. Propose a safe response, but do not execute changes.

Run quality gates:

```bash
ruff check .
mypy src
pytest
python evals/run_evals.py
docker build -t incident-triage-agent .
```

## Rubric evidence

| Area | Evidence |
| --- | --- |
| Tool design | Specific functions, complete docstrings, strict Pydantic envelopes, and guided errors in `tools.py` |
| Context and memory | Constitution in `agent.py`; ADK `DatabaseSessionService` in `runtime.py`; async compacted memory in `memory.py` |
| Orchestration | ADK sequential specialists, Flash/Pro routing, approval hook, and callback policy gate in `agent.py` |
| Observability | JSON logs, intent/outcome helpers, recursive PII redaction, and OpenTelemetry spans in `observability.py` |
| Evaluation | Pytest coverage and deterministic golden cases under `tests/` and `evals/` |
| Infrastructure | Non-root Docker image, GitHub Actions, and Cloud Run/Secret Manager Terraform under `infra/` |
| Secrets | ADC and environment injection locally; Secret Manager reference in Cloud Run; no credentials in source |

## Deploy

Build and push an immutable image, then provision Cloud Run:

```bash
gcloud builds submit --tag us-central1-docker.pkg.dev/PROJECT/agents/incident-triage:VERSION
terraform -chdir=infra init
terraform -chdir=infra apply \
  -var="project_id=PROJECT" \
  -var="image=us-central1-docker.pkg.dev/PROJECT/agents/incident-triage:VERSION"
```

Create a Secret Manager version separately; never place secret values in Terraform
state. For Agent Engine deployment, the same package can be deployed with the ADK
CLI after configuring the target project and region.

## Safety limitations

This project produces decision support, not autonomous production changes. The
approval tool records a stop condition only. SQLite is suitable for local demos;
replace it with a managed database or Vertex AI Memory Bank for horizontally scaled
deployments. Logged data is pattern-redacted, but organizations should add Cloud DLP
for policy-specific identifiers before production use.