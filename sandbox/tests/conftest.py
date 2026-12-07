from __future__ import annotations

import hashlib

import numpy as np
import pytest

from ragbench.chunking import ChunkRecord
from ragbench.config import EMBEDDING_DIM


class FakeTokenizer:
    def __init__(self, tokens_per_char: int = 1):
        self.tokens_per_char = tokens_per_char

    def __call__(self, text, **kwargs):
        class Enc:
            pass

        enc = Enc()
        enc.input_ids = [0] * max(1, len(text) * self.tokens_per_char)
        return enc

    def encode(self, text, add_special_tokens=False):
        return list(range(max(1, len(text) * self.tokens_per_char)))

    def decode(self, ids, clean_up_tokenization_spaces=True):
        return "".join(f"t{i}" for i in ids)


def make_chunk(doc_id: str = "d1", text: str = "alpha beta gamma delta", title: str = "A title", chunk_index: int = 0) -> ChunkRecord:
    return ChunkRecord(
        chunk_id=f"{doc_id}::{chunk_index:04d}",
        doc_id=doc_id,
        title=title,
        source_text=text,
        source_char_start=0,
        source_char_end=len(text),
        source_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        chunk_config_hash="chunkcfg0000",
    )


def random_vectors(n: int, dim: int = EMBEDDING_DIM, seed: int = 0) -> np.ndarray:
    if isinstance(seed, str):
        seed = int.from_bytes(seed.encode("utf-8"), "big") % (2 ** 31)
    rng = np.random.default_rng(seed)
    matrix = rng.standard_normal((n, dim)).astype(np.float32)
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix


@pytest.fixture
def fake_tokenizer():
    return FakeTokenizer()