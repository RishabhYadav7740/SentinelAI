# Architecture

SentinelAI is organized around a shared Python investigation service. The Streamlit interface calls FastAPI when running locally and the same service functions directly when hosted on Streamlit Community Cloud.

## Investigation flow

1. **Collect evidence:** Interpret the requested date, query transaction statistics and system logs, run anomaly inference, and retrieve relevant historical incidents and document chunks.
2. **Rank candidates:** Match observed operational error codes, rank up to three candidates by occurrence count, and associate supporting documents and logs.
3. **Verify:** Check candidate counts against collected evidence. A candidate needs at least three matching failed transactions and a matching system log. A retrieved document containing the code increases the evidence level from moderate to strong.
4. **Present:** Return the verified finding, recommendations, cited evidence, execution events, an evidence relationship graph, and PDF report.

The agents are explicit functions registered as nodes in a LangGraph state machine. Gemini optionally summarizes the verified evidence using a constrained Pydantic response schema. The core ranking and verification steps are deterministic. Anomaly scores and correlations do not prove causation.

## Components

| Component | Implementation |
| --- | --- |
| Document extraction | PyMuPDF for PDF; UTF-8 text for TXT and CSV |
| Chunking | LangChain recursive text splitter, 650 characters with 100 overlap |
| Embeddings | Sentence Transformers all-MiniLM-L6-v2 ONNX export; 384 dimensions, CPU inference, 256-token truncation |
| Retrieval | L2-normalized embeddings and FAISS IndexFlatIP; four closest chunks by default |
| Anomaly detection | Scikit-learn Isolation Forest, 100 trees, 0.05 contamination, seed 42 |
| Persistence | SQLite for structured records and investigation history; filesystem for documents, vector indexes and reports |
| Reports | NetworkX and Plotly evidence graph; ReportLab PDF |
| LLM | Gemini REST through HTTPX, configurable model, timeout and bounded retries |

The generated model, FAISS files, local database, session uploads, caches and logs are excluded from Git. They are initialized or regenerated during setup.

## Deployment boundaries

The local FastAPI server binds to localhost. Streamlit Community Cloud hosts the interactive demonstration and uses session-specific upload indexes. The static Vercel site links to the application and does not make model requests. For hosted usage, storage is temporary and Gemini credentials belong only in the Streamlit secret store.

