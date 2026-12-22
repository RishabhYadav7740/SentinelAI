from fastapi.testclient import TestClient
from backend.main import app
from backend.database import history, save
from backend import services


def test_api():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/dashboard").json()["total"] == 10000
        assert client.get("/transactions?limit=2").status_code == 200
        assert client.get("/documents").json()
        assert client.post("/investigate", json={"question": ""}).status_code == 422
        assert (
            client.post(
                "/documents/upload", files={"file": ("bad.exe", b"bad", "application/octet-stream")}
            ).status_code
            == 400
        )
        assert client.get("/investigations/missing").status_code == 404
        assert client.get("/evaluation").status_code == 200


def test_database_and_pdf():
    state = services.investigate(
        "Why did payment failures increase on December 15?", allow_llm=False
    )
    identifier = save(state, "pytest")
    a = history("pytest")
    assert a[0]["id"] == identifier
    assert not any(item["id"] == identifier for item in history("local"))
    assert services.report(a[0]).startswith(b"%PDF")
