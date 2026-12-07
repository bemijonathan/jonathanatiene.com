from __future__ import annotations

import json
import pickle
import re
import time
from pathlib import Path
from typing import Any

import numpy as np

from ragbench import config


TOKEN_RE = re.compile(config.BM25_TOKEN_PATTERN)


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


class Bm25Index:
    def __init__(
        self,
        name: str,
        texts: list[str],
        rep_ids: list[str],
        doc_ids: list[str],
        k1: float = config.BM25_K1,
        b: float = config.BM25_B,
    ):
        from rank_bm25 import BM25Okapi

        self.name = name
        self.rep_ids = list(rep_ids)
        self.doc_ids = list(doc_ids)
        self.k1 = k1
        self.b = b
        if len(rep_ids) != len(doc_ids) or len(texts) != len(rep_ids):
            raise ValueError("texts/rep_ids/doc_ids length mismatch")
        self.tokenized = [tokenize(t) for t in texts]
        self.bm25 = BM25Okapi(self.tokenized, k1=k1, b=b)

    @property
    def ntotal(self) -> int:
        return len(self.rep_ids)

    def get_scores(self, query_tokens: list[str]) -> np.ndarray:
        return self.bm25.get_scores(query_tokens)

    @property
    def meta(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": "BM25Okapi",
            "k1": self.k1,
            "b": self.b,
            "token_pattern": config.BM25_TOKEN_PATTERN,
            "stemming": False,
            "stopwords": False,
        }

    def save(self, index_dir: Path) -> float:
        start = time.perf_counter()
        index_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "rep_ids": self.rep_ids,
            "doc_ids": self.doc_ids,
            "k1": self.k1,
            "b": self.b,
            "tokenized": self.tokenized,
        }
        tmp = index_dir / "bm25.pkl.tmp"
        with open(tmp, "wb") as fh:
            pickle.dump(payload, fh, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(index_dir / "bm25.pkl")
        meta_tmp = index_dir / "meta.json.tmp"
        meta_tmp.write_text(json.dumps(self.meta, sort_keys=True))
        (index_dir / "meta.json").unlink(missing_ok=True)
        meta_tmp.replace(index_dir / "meta.json")
        return time.perf_counter() - start

    @staticmethod
    def load(index_dir: Path, name: str) -> "Bm25Index":
        pkl_path = index_dir / "bm25.pkl"
        meta_path = index_dir / "meta.json"
        if not pkl_path.exists():
            raise FileNotFoundError(str(pkl_path))
        with open(pkl_path, "rb") as fh:
            payload = pickle.load(fh)
        obj = Bm25Index.__new__(Bm25Index)
        obj.name = name
        obj.rep_ids = payload["rep_ids"]
        obj.doc_ids = payload["doc_ids"]
        obj.k1 = payload["k1"]
        obj.b = payload["b"]
        obj.tokenized = payload["tokenized"]
        from rank_bm25 import BM25Okapi

        obj.bm25 = BM25Okapi(obj.tokenized, k1=obj.k1, b=obj.b)
        if meta_path.exists():
            saved_meta = json.loads(meta_path.read_text("utf-8"))
            if saved_meta.get("k1") != obj.k1 or saved_meta.get("b") != obj.b:
                raise ValueError("stored BM25 meta does not match loaded parameters")
        return obj