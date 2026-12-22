# Architecture

Streamlit calls reusable backend services. FastAPI exposes those services for local API clients. LangGraph runs evidence collection, investigation and verification in order. FAISS searches document chunks, Isolation Forest flags unusual records, and NetworkX shows evidence relations. SQLite stores records and investigation history. ReportLab creates PDFs.

