"""Use local FastAPI when started by the launcher, or shared services on cloud."""

import os
import httpx
from backend import services


def _request(endpoint, payload):
    url = os.environ["SENTINEL_BACKEND_URL"].rstrip("/")
    with httpx.Client(timeout=65) as client:
        response = client.post(url + endpoint, json=payload)
        response.raise_for_status()
        return response.json()


def investigate(question, session, index_dir, allow_llm=True):
    if os.getenv("SENTINEL_BACKEND_URL"):
        return _request(
            "/investigate", dict(question=question, session=session, allow_llm=allow_llm)
        )
    return services.run(question, session, index_dir, allow_llm)


def chat(question, session, index_dir, allow_llm=True):
    if os.getenv("SENTINEL_BACKEND_URL"):
        return _request("/chat", dict(question=question, session=session, allow_llm=allow_llm))
    return services.chat(question, index_dir, allow_llm)
