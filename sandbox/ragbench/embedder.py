from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from ragbench import config
from ragbench.config import canonical_json, texts_fingerprint


class EmbeddingError(RuntimeError):
    pass


class OverlongInputError(EmbeddingError):
    pass


def resolve_device(device: str) -> str:
    if device == "auto":
        import torch

        if torch.backends.mps.is_available():
            return "mps"
        return "cpu"
    if device in ("cpu", "mps"):
        return device
    raise ValueError(f"unknown device: {device!r}")


def revision_cache_path() -> Path:
    return config.CACHE_DIR / "embedding_revision.json"


def _read_revision_cache() -> str | None:
    path = revision_cache_path()
    if path.exists():
        try:
            return str(json.loads(path.read_text("utf-8"))["revision"])
        except (json.JSONDecodeError, KeyError, OSError):
            return None
    return None


def _write_revision_cache(revision: str) -> None:
    path = revision_cache_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"revision": revision}))
    tmp.replace(path)


def resolve_embedding_revision(offline: bool) -> str:
    cached = _read_revision_cache()
    if offline:
        if cached:
            return cached
        raise EmbeddingError("offline mode: embedding model revision is unknown")
    try:
        from huggingface_hub import model_info

        sha = model_info(config.EMBEDDING_MODEL).sha
        if sha:
            _write_revision_cache(sha)
            return sha
    except Exception:
        pass
    if cached:
        return cached
    raise EmbeddingError("could not resolve the embedding model's Hugging Face commit")


def model_commit_from_state(model) -> str | None:
    candidates: list[Any] = [model]
    for raw in (getattr(model, "_first_module", lambda: None)(),):
        if raw is not None:
            candidates.append(raw)
    try:
        candidates.extend(raw for raw in model)
    except Exception:
        pass
    for obj in candidates:
        try:
            commit = obj.auto_model.config._commit_hash
        except AttributeError:
            commit = None
        if commit:
            return commit
    try:
        commit = model.auto_model.config._commit_hash
    except AttributeError:
        commit = None
    return commit


class Embedder:
    def __init__(self, device: str = "auto", batch_size: int | None = None, offline: bool = False):
        config.configure_local_caches()
        if offline:
            config.set_offline_env()
        self.offline = offline
        self.batch_size = batch_size or config.EMBED_BATCH_SIZE_DEFAULT
        self.device = resolve_device(device)
        import torch

        self.torch = torch
        from sentence_transformers import SentenceTransformer

        load_start = time.perf_counter()
        self.model = SentenceTransformer(config.EMBEDDING_MODEL, device=self.device)
        self.model_load_seconds = time.perf_counter() - load_start
        self.tokenizer = self.model.tokenizer
        commit = model_commit_from_state(self.model)
        if commit:
            _write_revision_cache(commit)
            self.revision = commit
        else:
            self.revision = resolve_embedding_revision(offline)

    def sync(self) -> None:
        if self.device == "mps":
            self.torch.mps.synchronize()

    def _validate_tokens(self, texts: list[str], label: str) -> None:
        for i, text in enumerate(texts):
            if not isinstance(text, str) or len(text) > 1_000_000:
                raise EmbeddingError(f"{label} entry {i}: implausible text")
            n = len(self.tokenizer(text, add_special_tokens=True).input_ids)
            if n > config.MAX_MODEL_INPUT_TOKENS:
                raise OverlongInputError(
                    f"{label} entry {i}: {n} tokens exceeds model maximum "
                    f"{config.MAX_MODEL_INPUT_TOKENS}"
                )

    def encode_texts(
        self,
        texts: list[str],
        prefix: str | None = None,
        validate_tokens: bool = True,
    ) -> tuple[np.ndarray, float]:
        prefixed = [prefix + text if prefix else text for text in texts]
        if validate_tokens:
            self._validate_tokens(prefixed, "embedding input")
        self.sync()
        start = time.perf_counter()
        matrix = self.model.encode(
            prefixed,
            batch_size=self.batch_size,
            convert_to_numpy=True,
            normalize_embeddings=False,
            show_progress_bar=False,
        )
        self.sync()
        elapsed = time.perf_counter() - start
        matrix = np.ascontiguousarray(matrix, dtype=np.float32)
        if matrix.ndim == 1:
            matrix = matrix.reshape(1, -1)
        if matrix.shape[-1] != config.EMBEDDING_DIM:
            raise EmbeddingError(
                f"unexpected embedding dimension {matrix.shape[-1]} != {config.EMBEDDING_DIM}"
            )
        if not np.all(np.isfinite(matrix)):
            raise EmbeddingError("embedding contains non-finite values")
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        if np.any(norms <= 0):
            bad = int(np.count_nonzero(norms <= 0))
            raise EmbeddingError(f"embedding contains {bad} zero-norm vectors")
        matrix = np.ascontiguousarray(matrix / norms, dtype=np.float32)
        return matrix, elapsed

    def encode_queries(self, query_texts: list[str], validate_tokens: bool = True) -> np.ndarray:
        matrix, _ = self.encode_texts(
            query_texts, prefix=config.QUERY_PREFIX, validate_tokens=validate_tokens
        )
        return matrix

    def cached_encode(
        self,
        cache_id: str,
        texts: list[str],
        prefix: str | None = None,
        key_extra: dict | None = None,
        validate_tokens: bool = True,
    ) -> tuple[np.ndarray, dict]:
        key = config.sha256_hex(
            canonical_json(
                {
                    "texts_sha": texts_fingerprint(texts),
                    "prefix": prefix or "",
                    "model": config.EMBEDDING_MODEL,
                    "revision": self.revision,
                    "normalize": True,
                    "dtype": "float32",
                    "dim": config.EMBEDDING_DIM,
                    "cache_id": cache_id,
                    **(key_extra or {}),
                }
            )
        )
        config.EMBEDDING_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        npy_path = config.EMBEDDING_CACHE_DIR / f"{cache_id}-{key}.npy"
        meta_path = config.EMBEDDING_CACHE_DIR / f"{cache_id}-{key}.meta.json"
        if npy_path.exists() and meta_path.exists():
            try:
                matrix = np.load(npy_path)
                meta = json.loads(meta_path.read_text("utf-8"))
            except (OSError, ValueError, json.JSONDecodeError):
                matrix = None
                meta = None
            if matrix is not None:
                if matrix.shape[0] != len(texts) or matrix.shape[1] != config.EMBEDDING_DIM:
                    matrix = None
                elif not np.all(np.isfinite(matrix)):
                    matrix = None
            if matrix is not None:
                return matrix, {
                    "hit": True,
                    "path": str(npy_path),
                    "fresh_seconds": meta.get("seconds"),
                }
        matrix, seconds = self.encode_texts(texts, prefix=prefix, validate_tokens=validate_tokens)
        tmp = npy_path.with_suffix(".npy.tmp")
        with open(tmp, "wb") as fh:
            np.save(fh, matrix)
        tmp.replace(npy_path)
        meta_payload = {
            "seconds": seconds,
            "n": len(texts),
            "dim": int(config.EMBEDDING_DIM),
            "revision": self.revision,
            "model": config.EMBEDDING_MODEL,
            "built_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        }
        meta_tmp = meta_path.with_suffix(".meta.json.tmp")
        meta_tmp.write_text(json.dumps(meta_payload, sort_keys=True))
        meta_tmp.replace(meta_path)
        return matrix, {"hit": False, "path": str(npy_path), "fresh_seconds": seconds}