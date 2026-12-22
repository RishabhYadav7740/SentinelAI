from streamlit.testing.v1 import AppTest
from backend.config import ROOT


def test_seven_pages(monkeypatch):
    monkeypatch.setenv("SENTINEL_READ_ONLY", "1")
    app = AppTest.from_file(str(ROOT / "frontend" / "app.py"), default_timeout=45)
    app.run()
    assert not app.exception
    for page in [
        "Dashboard",
        "AI Investigation",
        "AI Chat",
        "Knowledge Base",
        "History",
        "Model Evaluation",
        "Home",
    ]:
        app.radio[0].set_value(page).run()
        assert not app.exception, f"Page {page} failed"
        if page == "AI Investigation":
            app.button[0].click().run()
            assert not app.exception
            assert any("Likely cause" in item.value for item in app.subheader)
        if page == "History":
            assert app.expander


def test_upload_remove_and_session_isolation(tmp_path):
    from ai.rag import build_index, upload, remove, search

    one = tmp_path / "one"
    two = tmp_path / "two"
    one.mkdir()
    two.mkdir()
    index_one = tmp_path / "index_one"
    index_two = tmp_path / "index_two"
    build_index(one, index_one)
    build_index(two, index_two)
    content = b"Private test document about a fictional violet telescope satellite"
    upload("private.txt", content, one, index_one)
    assert any(
        d["document"] == "private.txt"
        for d in search("violet telescope satellite", k=10, index_dir=index_one)
    )
    assert all(
        d["document"] != "private.txt"
        for d in search("violet telescope satellite", k=10, index_dir=index_two)
    )
    remove("private.txt", one, index_one)
    assert all(
        d["document"] != "private.txt"
        for d in search("violet telescope satellite", k=10, index_dir=index_one)
    )
