import hashlib
import json
from functools import lru_cache
from pathlib import Path
import faiss
import fitz
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter
import os
from backend.config import DATA, STORAGE


class MiniLMEncoder:
    """Official Sentence Transformers MiniLM model executed with ONNX on CPU."""

    def __init__(self):
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        from huggingface_hub import hf_hub_download
        import onnxruntime as ort
        from tokenizers import Tokenizer

        repo = "sentence-transformers/all-MiniLM-L6-v2"
        tokenizer_path = hf_hub_download(repo, "tokenizer.json")
        model_path = hf_hub_download(repo, "onnx/model.onnx")
        self.tokenizer = Tokenizer.from_file(tokenizer_path)
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            model_path, sess_options=options, providers=["CPUExecutionProvider"]
        )

    def encode(self, texts, normalize_embeddings=True):
        vectors = []
        for offset in range(0, len(texts), 32):
            encoded = self.tokenizer.encode_batch(texts[offset : offset + 32])
            inputs = {
                "input_ids": np.asarray([item.ids for item in encoded], dtype=np.int64),
                "attention_mask": np.asarray(
                    [item.attention_mask for item in encoded], dtype=np.int64
                ),
                "token_type_ids": np.asarray([item.type_ids for item in encoded], dtype=np.int64),
            }
            required = {item.name for item in self.session.get_inputs()}
            outputs = self.session.run(
                None, {name: value for name, value in inputs.items() if name in required}
            )
            names = [item.name for item in self.session.get_outputs()]
            if "sentence_embedding" in names:
                pooled = outputs[names.index("sentence_embedding")]
            else:
                tokens = outputs[0]
                mask = inputs["attention_mask"][..., None]
                pooled = (tokens * mask).sum(axis=1) / np.maximum(mask.sum(axis=1), 1)
            if normalize_embeddings:
                pooled = pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
            vectors.append(pooled.astype(np.float32))
        return np.vstack(vectors)


@lru_cache(maxsize=1)
def encoder():
    return MiniLMEncoder()


def load_document(path):
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        with fitz.open(path) as document:
            return [(i + 1, page.get_text()) for i, page in enumerate(document)]
    if path.suffix.lower() in (".txt", ".csv"):
        return [(None, path.read_text(encoding="utf-8-sig"))]
    raise ValueError("Unsupported file type")


def build_index(upload_dir=None, index_dir=None):
    upload_dir = Path(upload_dir or STORAGE / "uploads")
    index_dir = Path(index_dir or STORAGE / "vector_index")
    index_dir.mkdir(parents=True, exist_ok=True)
    splitter = RecursiveCharacterTextSplitter(chunk_size=650, chunk_overlap=100)
    chunks, seen = [], set()
    for path in sorted(list((DATA / "documents").glob("*")) + list(upload_dir.glob("*"))):
        if not path.is_file():
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        for page, text in load_document(path):
            for chunk in splitter.split_text(text):
                chunks.append(
                    dict(
                        id=f"{digest[:12]}-{len(chunks)}", document=path.name, page=page, text=chunk
                    )
                )
    vectors = (
        encoder().encode([c["text"] for c in chunks], normalize_embeddings=True).astype("float32")
    )
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, str(index_dir / "documents.faiss"))
    (index_dir / "chunks.json").write_text(json.dumps(chunks), encoding="utf-8")


def search(question, k=4, index_dir=None):
    index_dir = Path(index_dir or STORAGE / "vector_index")
    if not (index_dir / "documents.faiss").exists():
        build_index(index_dir=index_dir)
    index = faiss.read_index(str(index_dir / "documents.faiss"))
    metadata = json.loads((index_dir / "chunks.json").read_text(encoding="utf-8"))
    query = encoder().encode([question], normalize_embeddings=True).astype("float32")
    scores, indices = index.search(query, min(k, len(metadata)))
    return [
        dict(metadata[i], score=round(float(score), 3))
        for score, i in zip(scores[0], indices[0])
        if i >= 0
    ]


def upload(name, content, upload_dir=None, index_dir=None):
    if (
        Path(name).name != name
        or "/" in name
        or "\\" in name
        or Path(name).suffix.lower() not in (".pdf", ".txt", ".csv")
    ):
        raise ValueError("Invalid filename or unsupported type")
    if not content or len(content) > 5 * 1024 * 1024:
        raise ValueError("File must be 1 byte to 5 MB")
    upload_dir = Path(upload_dir or STORAGE / "uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)
    path = upload_dir / name
    if path.exists() or any(p.read_bytes() == content for p in upload_dir.iterdir() if p.is_file()):
        raise ValueError("Duplicate document")
    path.write_bytes(content)
    try:
        if not any(text.strip() for _, text in load_document(path)):
            raise ValueError("Document has no text")
        build_index(upload_dir, index_dir)
    except Exception:
        path.unlink()
        raise
    return name


def remove(name, upload_dir=None, index_dir=None):
    if Path(name).name != name or "/" in name or "\\" in name:
        raise ValueError("Invalid filename")
    path = Path(upload_dir or STORAGE / "uploads") / name
    if not path.is_file():
        raise ValueError("Only uploaded documents can be removed")
    path.unlink()
    build_index(upload_dir, index_dir)
