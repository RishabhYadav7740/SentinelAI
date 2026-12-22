# SentinelAI

Payment incident investigation using transaction records, system logs, anomaly detection, and document retrieval.

[Live application](https://sentinelai-rishabh.streamlit.app/) · [Project website](https://sentinelai-rishabh.vercel.app/) · [API reference](docs/API_DOCUMENTATION.md)

## Overview

SentinelAI investigates operational issues in payment systems. Given a natural-language question, it retrieves relevant technical documents, computes transaction and log statistics, ranks potential causes, and checks each proposed finding against the collected evidence.

The application includes a payment dashboard, investigation history, document uploads, evidence graphs, and downloadable PDF reports. All demonstration data is synthetic.

![SentinelAI payment dashboard](docs/screenshots/dashboard.jpg)

## Example investigation

> Why did payment failures increase on December 15?

The system examines 360 transactions for that date, identifies 48 failures, and finds 35 timeout-related failed transactions corroborated by 35 matching error logs. It reports a gateway timeout as the likely cause, includes the corresponding source document, and recommends checking gateway health and retry configuration.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit] --> API[FastAPI]
    UI --> S[Shared services]
    API --> S
    S --> E[Evidence collection]
    E --> I[Candidate investigation]
    I --> V[Evidence verification]
    V --> R[Report and evidence graph]
    E --> DB[(SQLite)]
    E --> ML[Isolation Forest]
    E --> F[MiniLM and FAISS]
    V --> G[Gemini]
```

- **Evidence collection:** Reads transaction and log statistics, retrieves relevant historical incidents and document passages, and identifies anomaly signals.
- **Investigation:** Ranks candidate error patterns based on the observed records.
- **Verification:** Checks counts and source references, assigns qualitative evidence levels, and optionally uses Gemini to summarize verified findings.

The retrieval pipeline uses PyMuPDF, LangChain text splitters, MiniLM embeddings through ONNX Runtime, and FAISS. The local API uses FastAPI. SQLite stores project data and investigation records. See [architecture details](docs/ARCHITECTURE.md).

## Evaluation

The Isolation Forest evaluation uses a chronological holdout of 5,500 transactions. Investigation tests use 26 scripted synthetic scenarios.

| Measurement | Result |
| --- | ---: |
| Anomaly precision | 30.3% |
| Anomaly recall | 94.2% |
| Anomaly F1-score | 45.8% |
| Average precision (PR-AUC) | 69.3% |
| Document retrieval Recall@4 | 24/24 |
| Root cause agreement | 26/26 |
| Citation validity | 24/24 |
| Insufficient-evidence rejection | 2/2 |
| Automated tests | 15 passed |

The high anomaly recall is accompanied by substantial false positives. The investigation scenarios cover repeated phrasings of known synthetic incidents, so their results cannot be generalized to real payment systems. The evidence-only results and model metrics are available in [data/evaluation](data/evaluation/) and [models/metrics.json](models/metrics.json).

## Local development

Requirements: Python 3.11 and [uv](https://docs.astral.sh/uv/).

On Windows, clone the repository and run the following from its root:

```bat
SETUP_PROJECT.bat
START_PROJECT.bat
```

The setup creates the virtual environment, installs dependencies, initializes the database, and builds the model and retrieval index. The first run downloads the MiniLM embedding model.

| Local service | URL |
| --- | --- |
| Streamlit | http://127.0.0.1:8501 |
| FastAPI | http://127.0.0.1:8000 |
| Swagger | http://127.0.0.1:8000/docs |

Stop both local services with `STOP_PROJECT.bat`.

### Gemini configuration

Copy `.env.example` to `.env` and configure:

```dotenv
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Keep credentials outside version control. The evidence workflow remains available without Gemini. See [deployment configuration](docs/DEPLOYMENT.md) for cloud secrets.

### Reproduce the evaluation

With the project environment installed and the artifacts initialized:

```bat
.venv\Scripts\python.exe -m ml.train
.venv\Scripts\python.exe -m scripts.build_index
.venv\Scripts\python.exe -m scripts.evaluate
.venv\Scripts\python.exe -m pytest
```

## Repository layout

| Path | Contents |
| --- | --- |
| `ai/` | Retrieval, evidence tools, LangGraph workflow, Gemini and graph visualization |
| `backend/` | FastAPI, SQLite and shared application services |
| `frontend/` | Streamlit interface and local API client |
| `ml/` | Feature engineering, training and inference |
| `data/` | Synthetic dataset, technical guides and evaluation scenarios |
| `notebooks/` | Exploratory analysis and model training |
| `scripts/` | Reproducible setup, indexing, evaluation and launch |
| `tests/` | Component, API, workflow and application tests |
| `deployment/vercel/` | Static project website |

## Deployment

- Streamlit Community Cloud hosts the interactive application.
- Vercel hosts the static project website and links to the app.
- GitHub is the source for both deployments.

The deployed application uses the same shared investigation services as the local API. Cloud storage may reset, and the free demonstration has resource and API quota limits. Gemini live integration has not been independently evaluated.

## License

[MIT](LICENSE) · Rishabh Yadav

