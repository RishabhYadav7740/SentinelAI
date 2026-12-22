import pytest
from ai.tools import date_from_question
from ai.rag import load_document, upload
from ai.workflow import investigate


def test_date():
    assert date_from_question("Why December 15?") == "2025-12-15"


def test_loader(tmp_path):
    path = tmp_path / "guide.txt"
    path.write_text("A guide")
    assert load_document(path) == [(None, "A guide")]


def test_invalid_upload(tmp_path):
    with pytest.raises(ValueError):
        upload("../bad.txt", b"test", tmp_path, tmp_path)


def test_empty_question():
    with pytest.raises(ValueError):
        investigate("")
