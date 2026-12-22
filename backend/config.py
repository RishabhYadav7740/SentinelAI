import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
STORAGE = ROOT / "storage"
MODELS = ROOT / "models"
for path in (
    DATA,
    STORAGE,
    MODELS,
    ROOT / "cache",
    STORAGE / "database",
    STORAGE / "reports",
    STORAGE / "uploads",
    STORAGE / "vector_index",
):
    path.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(ROOT / "cache" / "huggingface"))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
