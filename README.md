# Opportunity Audit — v0.1
**Open audit infrastructure for black-box educational ranking systems**

A working **synthetic proof of concept** for a proposed public-interest technology project. The aim is to let smaller educational organizations independently investigate the behaviour of ranking software they depend on. This is not a product used by schools, a completed fellowship project, or a certification tool.

"Opportunity Audit" is a descriptive working name, not a cleared trademark. No Mozilla endorsement, funding, partner, deployment, or user adoption is claimed.

## Quick start (Windows PowerShell)

Requires Python 3.11 or 3.12 (verified on 3.12). Extract the ZIP, open a terminal inside the `opportunity-audit` folder, and run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501 if it does not open automatically. Select **Bundled benchmark** to explore measured results immediately; the API is not needed in this mode.

Linux/macOS equivalent:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py
```

### Run the actual mock API

In another terminal in the same project folder (activate the same virtual environment or use its Python executable):

```bash
python -m uvicorn mock_vendor.api:app --host 127.0.0.1 --port 8000
```

On Windows without activation, use `.\.venv\Scripts\python.exe` instead of `python`. API docs: http://127.0.0.1:8000/docs. Switch the dashboard to **Live local mock API**, choose a scenario, and click **Run fresh controlled audit**. Change shortlist capacity or rank effect threshold to recompute the report from the collected evidence without new requests.

### Reproduce the evidence

While the mock API runs:

```bash
python -m auditkit.dataset
python -m auditkit.benchmark
python -m pytest -q
```

The benchmark writes CSV files and a JSON summary to `results/`. Defaults are seed 20261215, 40 independent synthetic contexts, 19 comparison candidates per context, 3 repetitions of each variant per period, 2 periods, 5 scenarios: **480 rank-only requests per scenario, 2,400 total**. No real records or third-party requests. Each CSV records the dataset hash, scenario, period, context, replicate, variant and observed rank. The bundled results were produced by actual local HTTP calls, not manually entered values.

## What to demonstrate
1. Start with **stable**: no group gap or change.
2. Select **new disparity**: compare baseline and current selection and exposure, then view paired rank changes and uncertainty.
3. Select **persistent disparity**: disparity is visible even when no new change occurs.
4. Choose **policy change**: overall movements can trigger contextual review without a group-specific flag.
5. Choose **random variation**: inspect measured small fluctuations; this is a single synthetic noise design, not validation of false alarm rates.
6. Export the JSON report, CSV observations and synthetic dataset.
7. Show a fresh run over the local HTTP API to demonstrate the independent interface.

## Architecture

```mermaid
flowchart LR
    A[Synthetic matched contexts] --> B[Audit client]
    B -->|HTTP POST /rank| C[Isolated fictional vendor API]
    C -->|Ordered opaque IDs only| B
    B --> D[Observed rank CSV]
    D --> E[Metrics and context bootstrap]
    E --> F[Streamlit dashboard]
    E --> G[JSON evidence report]
```

The audit engine never imports vendor scoring code, weights, or training data; the experiment deliberately chooses scenario labels to simulate known conditions. The vendor source is published for reproducibility only. A real vendor integration would instead require an authorized interface and test controls.

| Path | Purpose |
|---|---|
| app.py | Streamlit administrator dashboard, offline and live modes |
| mock_vendor/api.py | Rank-only FastAPI endpoint |
| auditkit/dataset.py | Seeded fictional matched contexts |
| auditkit/client.py | HTTP adapter and ranking validation |
| auditkit/engine.py | Paired audits, exposure, selection, change, uncertainty |
| auditkit/benchmark.py | Reproducible experiment CLI |
| data/synthetic_contexts.json | Fixed fictional benchmark dataset |
| results/ | Executed benchmark evidence |
| tests/ | API, metrics, failure handling and dashboard smoke tests |
| METHOD.md | Metric definitions and interpretation |
| DEMO.md | Suggested demonstration and honest project status |
| LICENSE | Apache 2.0 license text |
| .github/workflows/tests.yml | CI configuration (not yet run on GitHub) |

## Responsible use

The prototype is local-only and intentionally does not ingest real applicant data or support arbitrary external URLs. Do not use fictional applications in real admissions workflows. A production audit needs authorized access, privacy and ethics review, relevant local context, valid comparison groups, security hardening, and human review. A detected disparity is not proof of discrimination; no alert does not establish fairness. The baseline/current labels are experimental snapshots, not actual dates or months of operation. This project does not infer a hidden vendor update from observed changes.

The project is published under the Apache-2.0 license. Third-party dependencies remain under their own licenses.
