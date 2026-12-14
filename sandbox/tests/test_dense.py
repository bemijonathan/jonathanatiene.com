from __future__ import annotations

import json

import numpy as np
import pytest

from ragbench import dense
from ragbench.config import EMBEDDING_DIM
from conftest import random_vectors


def make_index(name="test", n=12):
    vectors = random_vectors(n, seed=name)
    rep_ids = [f"{name}:r{i:02d}" for i in range(n)]
    doc_ids = [f"d{i % 4}" for i in range(n)]
    meta = {
        "name": name,
        "index_type": "IndexFlatIP",
        "dim": EMBEDDING_DIM,
        "normalized": True,
        "dtype": "float32",
        "embedding_model": "fixture",
        "embedding_revision": "rev0",
        "query_prefix_applied": False,
        "n": n,
        "rep_ids_fingerprint": "fp",
        "chunk_config_hash": "cfg",
    }
    index = dense.DenseIndex(name, vectors, rep_ids, doc_ids, meta)
    return index, vectors


def test_faiss_scores_match_numpy_dot_product(tmp_path):
    index, vectors = make_index("dot", n=8)
    query = random_vectors(1, seed=99)[0]
    expected = vectors @ query
    scores, indexes = index.search(query, k=index.ntotal)
    assert len(scores) == 8
    for score, idx in zip(scores, indexes):
        assert score == pytest.approx(float(expected[idx]), abs=1e-5)


def test_search_orders_by_score_and_returns_representation_rows(tmp_path):
    index, _ = make_index("order", n=6)
    query = random_vectors(1, seed=7)[0]
    scores, indexes = index.search(query, k=index.ntotal)
    assert scores == sorted(scores, reverse=True)
    assert {index.rep_ids[i] for i in indexes} == {index.rep_ids[i] for i in range(6)}


def test_reload_preserves_row_mapping(tmp_path):
    index, _ = make_index("reload", n=5)
    index_dir = tmp_path / "reload"
    index.save(index_dir)
    loaded = dense.DenseIndex.load(index_dir, "reload", index.meta)
    assert loaded.rep_ids == index.rep_ids
    assert loaded.doc_ids == index.doc_ids
    assert loaded.ntotal == index.ntotal
    for rep_id, doc_id in zip(loaded.rep_ids, loaded.doc_ids):
        assert rep_id.startswith("reload:r")
        assert doc_id == f"d{int(rep_id.split(':')[1][1:]) % 4}"


def test_reload_rejects_stale_metadata(tmp_path):
    index, _ = make_index("stale", n=4)
    index_dir = tmp_path / "stale"
    index.save(index_dir)
    mutated_meta = dict(index.meta)
    mutated_meta["rep_ids_fingerprint"] = "different-fp"
    with pytest.raises(dense.FaissIndexError):
        dense.DenseIndex.load(index_dir, "stale", mutated_meta)
    wrong_dim_meta = dict(index.meta)
    wrong_dim_meta["dim"] = 128
    with pytest.raises(dense.FaissIndexError):
        dense.DenseIndex.load(index_dir, "stale", wrong_dim_meta)


def test_reload_rejects_row_count_mismatch(tmp_path):
    index, _ = make_index("count", n=3)
    index_dir = tmp_path / "count"
    index.save(index_dir)
    rows_path = index_dir / "rows.json"
    payload = json.loads(rows_path.read_text("utf-8"))
    payload["rep_ids"] = payload["rep_ids"] + ["extra"]
    rows_path.write_text(json.dumps(payload))
    with pytest.raises(dense.FaissIndexError):
        dense.DenseIndex.load(index_dir, "count", index.meta)


def test_build_rejects_zero_norm_vectors():
    vectors = random_vectors(3, seed=1)
    vectors[1] = np.zeros((EMBEDDING_DIM,), dtype=np.float32)
    with pytest.raises(dense.FaissIndexError):
        dense.DenseIndex(
            "bad",
            vectors,
            ["a", "b", "c"],
            ["d0", "d1", "d2"],
            {"dim": EMBEDDING_DIM},
        )


def test_build_rejects_non_finite_vectors():
    vectors = random_vectors(3, seed=2)
    vectors[0, 0] = np.nan
    with pytest.raises(dense.FaissIndexError):
        dense.DenseIndex(
            "bad",
            vectors,
            ["a", "b", "c"],
            ["d0", "d1", "d2"],
            {"dim": EMBEDDING_DIM},
        )


def test_empty_index_has_no_rows():
    index = dense.DenseIndex(
        "empty",
        np.zeros((0, EMBEDDING_DIM), dtype=np.float32),
        [],
        [],
        {"dim": EMBEDDING_DIM},
    )
    assert index.ntotal == 0
    assert index.search(random_vectors(1, seed=3)[0], k=5) == ([], [])


def test_omp_threads_defaults_to_single_thread(monkeypatch):
    from ragbench import config

    monkeypatch.delenv("RAGBENCH_OMP_THREADS", raising=False)
    assert config.get_omp_threads() == 1
    monkeypatch.setenv("RAGBENCH_OMP_THREADS", "4")
    assert config.get_omp_threads() == 4
    monkeypatch.setenv("RAGBENCH_OMP_THREADS", "bogus")
    assert config.get_omp_threads() == 1