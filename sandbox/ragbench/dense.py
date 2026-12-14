from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from ragbench import config


class IndexError_(RuntimeError):
    """Internal marker to avoid clashing with builtins."""


class FaissIndexError(IndexError_):
    pass


def stable_bytes(payload: dict[str, Any]) -> bytes:
    return config.canonical_json(payload).encode("utf-8")


_faiss_module: Any = None


def _faiss():
    global _faiss_module
    if _faiss_module is None:
        import faiss

        faiss.omp_set_num_threads(config.get_omp_threads())
        _faiss_module = faiss
    return _faiss_module


class DenseIndex:
    def __init__(
        self,
        name: str,
        vectors: np.ndarray,
        rep_ids: list[str],
        doc_ids: list[str],
        meta: dict[str, Any],
    ):
        self.name = name
        self.rep_ids = list(rep_ids)
        self.doc_ids = list(doc_ids)
        self.meta = dict(meta)
        self.meta_hash = config.sha256_hex(stable_bytes(meta))
        if len(rep_ids) != len(doc_ids):
            raise FaissIndexError("rows/reps/doc_ids length mismatch")
        if len(vectors) != len(rep_ids):
            raise FaissIndexError("vectors/rows length mismatch")
        self.vectors = None
        if vectors is not None and len(vectors) > 0:
            _validate_vectors(vectors, name)
            faiss = _faiss()

            self.dim = int(vectors.shape[1])
            index = faiss.IndexFlatIP(self.dim)
            index.add(np.ascontiguousarray(vectors, dtype=np.float32))
            self.index = index
        else:
            self.dim = int(config.EMBEDDING_DIM)
            faiss = _faiss()

            self.index = faiss.IndexFlatIP(self.dim)
        self.ntotal = int(self.index.ntotal)

    @property
    def directory_name(self) -> str:
        return self.name

    def save(self, index_dir: Path) -> float:
        faiss = _faiss()

        start = time.perf_counter()
        index_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(index_dir / "index.faiss"))
        rows = {
            "meta": self.meta,
            "meta_hash": self.meta_hash,
            "rep_ids": self.rep_ids,
            "doc_ids": self.doc_ids,
        }
        tmp = index_dir / "rows.json.tmp"
        tmp.write_text(
            json.dumps(rows, ensure_ascii=False, sort_keys=True),
            encoding="utf-8",
        )
        (index_dir / "rows.json").unlink(missing_ok=True)
        tmp.replace(index_dir / "rows.json")
        return time.perf_counter() - start

    @staticmethod
    def load(index_dir: Path, name: str, expected_meta: dict[str, Any]) -> "DenseIndex":
        faiss = _faiss()

        index_path = index_dir / "index.faiss"
        rows_path = index_dir / "rows.json"
        if not index_path.exists() or not rows_path.exists():
            raise FaissIndexError(f"missing index files in {index_dir}")
        index = faiss.read_index(str(index_path))
        rows = json.loads(rows_path.read_text("utf-8"))
        stored_meta = rows.get("meta", {})
        stored_hash = rows.get("meta_hash")
        if stored_hash != config.sha256_hex(stable_bytes(stored_meta)):
            raise FaissIndexError("stale rows metadata hash")
        if int(index.d) != int(config.EMBEDDING_DIM):
            raise FaissIndexError(
                f"index dimension {index.d} != expected {config.EMBEDDING_DIM}"
            )
        rep_ids = rows["rep_ids"]
        doc_ids = rows["doc_ids"]
        if int(index.ntotal) != len(rep_ids) or len(rep_ids) != len(doc_ids):
            raise FaissIndexError("index row count does not match stored row mapping")
        for key, value in expected_meta.items():
            if key not in stored_meta or stored_meta[key] != value:
                raise FaissIndexError(
                    f"index metadata mismatch on {key!r}: stored {stored_meta.get(key)!r} "
                    f"!= expected {value!r}"
                )
        obj = DenseIndex.__new__(DenseIndex)
        obj.name = name
        obj.rep_ids = rep_ids
        obj.doc_ids = doc_ids
        obj.meta = stored_meta
        obj.meta_hash = stored_hash
        obj.dim = int(index.d)
        obj.index = index
        obj.ntotal = int(index.ntotal)
        obj.vectors = None
        return obj

    def search(self, query_vec: np.ndarray, k: int) -> tuple[list[float], list[int]]:
        if self.ntotal == 0:
            return [], []
        q = np.ascontiguousarray(query_vec.reshape(1, -1), dtype=np.float32)
        scores, indexes = self.index.search(q, k)
        return (scores[0].tolist(), indexes[0].tolist())


def _validate_vectors(vectors: np.ndarray, name: str) -> None:
    if vectors.ndim != 2:
        raise FaissIndexError(f"{name}: vectors must be 2-D")
    if vectors.shape[1] != config.EMBEDDING_DIM:
        raise FaissIndexError(
            f"{name}: vector dimension {vectors.shape[1]} != {config.EMBEDDING_DIM}"
        )
    if vectors.dtype != np.float32:
        raise FaissIndexError(f"{name}: vectors must be float32")
    if not np.all(np.isfinite(vectors)):
        raise FaissIndexError(f"{name}: non-finite vector values")
    norms = np.linalg.norm(vectors, axis=1)
    if np.any(norms <= 0):
        bad = int(np.count_nonzero(norms <= 0))
        raise FaissIndexError(f"{name}: {bad} zero-norm vectors are rejected")