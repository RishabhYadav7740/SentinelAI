# SentinelAI

**Intelligent AI Investigation and Root Cause Analysis System**

Rishabh Yadav · Final-year B.Tech Data Science

SentinelAI is a student AI engineering project that correlates fictional payment failures, system logs, anomaly signals and troubleshooting documents. A three-agent LangGraph workflow collects evidence, ranks plausible error patterns and verifies counts and citations before presenting findings and recommendations.

## Features

- Seven-page Streamlit application, including an interactive payment dashboard.
- Semantic RAG using the official Sentence Transformers all-MiniLM-L6-v2 model, ONNX CPU inference and a persistent FAISS index.
- Isolation Forest with chronological training and evaluation.
- Evidence, Investigation and Verification agents using LangGraph.
- Configurable Gemini REST integration with validated Pydantic outputs, timeout and bounded retries.
- Session-specific uploads, investigation history, NetworkX evidence relationships and PDF reports.

## Architecture

```mermaid
flowchart LR
  UI[Streamlit] --> API[FastAPI locally]
  UI --> S[Shared services on cloud]
  API --> S
  S --> E[Evidence Agent]
  E --> I[Investigation Agent]
  I --> V[Verification Agent]
  V --> R[Result and PDF]
  E --> F[FAISS and MiniLM]
  E --> DB[SQLite and historical incidents]
  E --> ML[Isolation Forest]
  V --> G[Gemini optional]
```

RAG pipeline: PDF/TXT/CSV → extraction → 650-character chunks with 100-character overlap → MiniLM (maximum 256 tokens) → normalized 384-dimensional vectors → FAISS cosine similarity → four relevant chunks → sources.

The official ONNX model export was selected after Windows Application Control blocked PyTorch's native libraries. Gemini uses HTTPS REST via HTTPX because the gRPC native module was also blocked. LangChain text splitters and LangGraph remain part of the implementation.

## Dataset

The fixed-seed fictional data contains 10,000 transactions, 3,488 system logs, 24 historical incidents, six technical guides and 26 evaluation questions. Evaluation ground truth is kept outside the knowledge base. See [dataset notes](data/DATASET.md).

## Measured results

The held-out chronological Isolation Forest test contains 5,500 synthetic transactions.

| Metric | Result |
| --- | ---: |
| Precision | 30.3% |
| Recall | 94.2% |
| F1-score | 45.8% |
| Average precision (PR-AUC) | 69.3% |
| Retrieval Recall@4 | 100% (24/24 relevant cases) |
| Root cause agreement | 100% (26/26 synthetic cases) |
| Citation validity | 100% (24 checked) |
| Insufficient evidence handling | 100% (2/2 cases) |
| Mean evidence-only investigation time | 0.19 seconds |
| Automated tests | 15 passed |

These are controlled synthetic results, including repeated phrasings for the same incident dates. They indicate successful implementation in the demonstration and do not measure real-world accuracy. Live Gemini tests and comparisons require credentials. The high anomaly recall comes with significant false positives.

## Screenshots

![Payment dashboard](docs/screenshots/dashboard.jpg)

![Actual December 15 investigation](docs/screenshots/investigation.jpg)

## Running on Windows

Install Python 3.11 and uv. From this folder, run SETUP_PROJECT.bat to create the virtual environment, install dependencies, generate data, train the model, initialize the database and build the index. Run START_PROJECT.bat to start both services; STOP_PROJECT.bat stops only the recorded application processes.

Frontend: http://127.0.0.1:8501  
Backend: http://127.0.0.1:8000  
Swagger: http://127.0.0.1:8000/docs

Copy .env.example to .env if needed and configure GEMINI_API_KEY and GEMINI_MODEL. The stable model default is gemini-3.5-flash-lite. Keep the file private. Without a key, the app runs its evidence-only demonstration.

Example: Why did payment failures increase on December 15?

## Project layout

- ai/ — semantic retrieval, Gemini, investigation tools and workflow, evidence graph
- ml/ — model training and inference
- backend/ — shared services, SQLite and HTTP API
- frontend/ — Streamlit app and local API client
- scripts/ — dataset generation, index construction, evaluation and Windows launch
- data/ — reproducible synthetic inputs and evaluation results
- models/ — measured model metrics (joblib artifact is regenerated)
- tests/ — automated component, API, workflow and Streamlit tests
- notebooks/ — EDA and model training
- docs/ — [architecture](docs/ARCHITECTURE.md), [explanation](docs/PROJECT_EXPLANATION.md), [interview guide](docs/INTERVIEW_GUIDE.md), [API](docs/API_DOCUMENTATION.md), [deployment](docs/DEPLOYMENT.md)
- deployment/vercel/ — static portfolio landing page

## Limitations

The data is synthetic and the investigation prioritizes explicit known operational error codes. Evidence levels reflect corroboration and do not establish causality. Gemini live testing and cross-approach LLM comparison remain pending. The Streamlit evidence-only application and Vercel landing page have been verified. Private session data is excluded from Git.

## Repository and deployment

[Verified GitHub repository](https://github.com/RishabhYadav7740/SentinelAI). [Live Streamlit application](https://sentinelai-rishabh.streamlit.app/). Verified online using the December 15 investigation. [Verified Vercel landing page](https://sentinelai-rishabh.vercel.app/).

License: MIT.




