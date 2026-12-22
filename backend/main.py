from contextlib import asynccontextmanager
from uuid import UUID
import json
import pandas as pd
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import Response
from pydantic import BaseModel, Field
from backend import services, database
from backend.config import DATA, MODELS, STORAGE
from ml.predict import predict
from ai import rag


@asynccontextmanager
async def lifespan(app):
    services.bootstrap()
    yield


app = FastAPI(title="SentinelAI", lifespan=lifespan)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    session: UUID | None = None
    allow_llm: bool = True


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/dashboard")
def dashboard():
    frame = predict(pd.read_csv(DATA / "transactions.csv"))
    return dict(
        total=len(frame),
        success=int((frame.status == "success").sum()),
        failed=int((frame.status == "failed").sum()),
        anomalies=int(frame.anomaly.sum()),
    )


@app.get("/transactions")
def transactions(limit: int = 100):
    return pd.read_csv(DATA / "transactions.csv").head(max(1, min(limit, 1000))).to_dict("records")


@app.get("/anomalies")
def anomalies():
    frame = predict(pd.read_csv(DATA / "transactions.csv"))
    return frame[frame.anomaly].head(100).to_dict("records")


@app.post("/investigate")
def investigate(body: Question):
    try:
        session = str(body.session) if body.session else "local"
        index = str(STORAGE / "sessions" / session / "index") if body.session else None
        return services.run(body.question, session, index, body.allow_llm)
    except ValueError as error:
        raise HTTPException(400, str(error))


@app.post("/chat")
def chat(body: Question):
    index = str(STORAGE / "sessions" / str(body.session) / "index") if body.session else None
    return services.chat(body.question, index, body.allow_llm)


@app.get("/documents")
def documents():
    return [
        dict(name=p.name, size=p.stat().st_size)
        for folder in (DATA / "documents", STORAGE / "uploads")
        for p in folder.iterdir()
        if p.is_file()
    ]


@app.post("/documents/upload")
async def upload(file: UploadFile = File(...)):
    try:
        return {"name": rag.upload(file.filename, await file.read(5 * 1024 * 1024 + 1))}
    except ValueError as error:
        raise HTTPException(400, str(error))


@app.delete("/documents/{name}")
def delete(name: str):
    try:
        rag.remove(name)
        return {"removed": name}
    except ValueError as error:
        raise HTTPException(400, str(error))


@app.get("/investigations")
def investigations():
    return database.history()


@app.get("/investigations/{identifier}")
def investigation(identifier: str):
    result = next((i for i in database.history() if i["id"] == identifier), None)
    if result is None:
        raise HTTPException(404, "Investigation not found")
    return result


@app.get("/investigations/{identifier}/report")
def report(identifier: str):
    return Response(services.report(investigation(identifier)), media_type="application/pdf")


@app.get("/evaluation")
def evaluation():
    return json.loads((MODELS / "metrics.json").read_text())
