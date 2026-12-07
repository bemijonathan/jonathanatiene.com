from __future__ import annotations

from types import SimpleNamespace

import pytest

from ragbench import evalrun
from ragbench.data import CorpusDoc
from ragbench.dense import DenseIndex
from ragbench.lexical import Bm25Index
from conftest import make_chunk, random_vectors
from ragbench.config import EMBEDDING_DIM


def test_smoke_selection_is_deterministic_and_disjoint():
    train = {f"t{i:02d}": {"d": 1} for i in range(40)}
    test = {"t01": {"d": 1}, "t02": {"d": 1}, "tx1": {"d": 1}}
    ids = evalrun.select_smoke_query_ids(train, test)
    assert len(ids) == 20
    assert not (set(ids) & set(test.keys()))
    assert evalrun.select_smoke_query_ids(train, test) == ids
    assert evalrun.select_smoke_query_ids(train, test, seed=43) != ids


def test_smoke_selection_fails_when_insufficient():
    train = {f"t{i:02d}": {"d": 1} for i in range(10)}
    with pytest.raises(evalrun.RunError):
        evalrun.select_smoke_query_ids(train, None)


def _fake_ctx():
    small_texts = {
        "raw_dense": ["alpha beta gamma", "delta epsilon", "zeta eta theta"],
        "title_dense": ["Title alpha beta gamma", "Title delta epsilon", "Title zeta eta theta"],
    }
    raw_entries = [
        SimpleNamespace(representation_id=f"r{i}", doc_id=f"d{i}", text=t)
        for i, t in enumerate(small_texts["raw_dense"])
    ]
    title_entries = [
        SimpleNamespace(representation_id=f"t{i}", doc_id=f"d{i}", text=t)
        for i, t in enumerate(small_texts["title_dense"])
    ]
    bm25 = Bm25Index("bm25", small_texts["raw_dense"], [f"r{i}" for i in range(3)], [f"d{i}" for i in range(3)])
    dense_raw = DenseIndex(
        "raw_dense", random_vectors(3, seed=5), [f"r{i}" for i in range(3)], [f"d{i}" for i in range(3)],
        {"dim": EMBEDDING_DIM, "embedding_model": "f", "embedding_revision": "v"},
    )
    dense_title = DenseIndex(
        "title_dense", random_vectors(3, seed=6), [f"t{i}" for i in range(3)], [f"d{i}" for i in range(3)],
        {"dim": EMBEDDING_DIM, "embedding_model": "f", "embedding_revision": "v"},
    )
    ctx = SimpleNamespace(
        arms=["bm25", "raw_dense", "title_dense", "hybrid"],
        query_ids=["q1", "q2", "q3"],
        chunk_seconds=1.23,
        index_timing={"bm25": {"timing": {"build_seconds": 0.1}}, "raw_dense": {"timing": {"build_seconds": 0.2}, "embedding": {"hit": False, "fresh_seconds": 0.3}}, "title_dense": {"timing": {"build_seconds": 0.2}, "embedding": {"hit": True, "fresh_seconds": None}}},
        bm25_index=bm25,
        dense_indexes={"raw_dense": dense_raw, "title_dense": dense_title},
    )
    return ctx


def _per_query_rows(arm_values=None):
    arm_values = arm_values or {
        "bm25": {"ndcg@10": 0.5, "recall@5": 0.4, "recall@10": 0.45, "n_relevant": 2, "best_relevant_rank": 1},
        "raw_dense": {"ndcg@10": 0.55, "recall@5": 0.4, "recall@10": 0.5, "n_relevant": 2, "best_relevant_rank": 1},
        "title_dense": {"ndcg@10": 0.6, "recall@5": 0.45, "recall@10": 0.5, "n_relevant": 2, "best_relevant_rank": 1},
        "hybrid": {"ndcg@10": 0.62, "recall@5": 0.45, "recall@10": 0.55, "n_relevant": 2, "best_relevant_rank": 1},
    }
    rows = []
    for qid in ("q1", "q2", "q3"):
        for arm, values in arm_values.items():
            rows.append({"query_id": qid, "arm": arm, **values})
    return rows


def test_arm_populations_are_identical_across_arms():
    ctx = _fake_ctx()
    rows = evalrun.assemble_metrics_csv(ctx, _per_query_rows(), {}, {})
    by_arm = {r["arm"]: r for r in rows}
    assert set(by_arm) == {"bm25", "raw_dense", "title_dense", "hybrid"}
    assert by_arm["hybrid"]["ndcg@10"] == pytest.approx(0.62)
    assert by_arm["hybrid"]["ndcg@10_mean_diff_vs_title_dense"] == pytest.approx(0.02)
    assert by_arm["hybrid"]["ndcg@10_ci_low_vs_title_dense"] <= 0.02 + 1e-9
    assert by_arm["hybrid"]["ndcg@10_ci_high_vs_title_dense"] + 1e-9 >= 0.02


def test_missing_scores_for_one_arm_query_raises():
    ctx = _fake_ctx()
    rows = _per_query_rows()
    rows = [r for r in rows if not (r["query_id"] == "q2" and r["arm"] == "raw_dense")]
    with pytest.raises(evalrun.RunError, match="identical across arms"):
        evalrun.assemble_metrics_csv(ctx, rows, {}, {})


def _example_ctx():
    chunks = [make_chunk(doc_id=f"d{i}") for i in range(3)]
    return SimpleNamespace(
        arms=["bm25", "raw_dense", "title_dense", "hybrid", "propositions", "questions", "multi_view"],
        generation_payloads={},
        chunks=chunks,
        queries={"q1": "first query", "q2": "second query", "q3": "third query", "q9": "ninth query"},
        dataset=SimpleNamespace(corpus={f"d{i}": CorpusDoc(f"d{i}", f"title{i}", "body") for i in range(3)}),
    )


def test_example_selection_rule_ties_by_query_id():
    ctx = _example_ctx()
    per_query = []
    ops = [
        ("q9", 0.1, 0.0),
        ("q1", 0.2, 0.0),
        ("q2", -0.05, 0.0),
        ("q3", -0.05, 0.0),
    ]
    for qid, other, base in ops:
        for arm in ("multi_view", "hybrid"):
            per_query.append({"query_id": qid, "arm": arm, "ndcg@10": other if arm == "multi_view" else base})
    examples = evalrun.select_examples(per_query, ctx, max_per_category=3)
    improvements = [e for e in examples if e["example_type"] == "improvement"]
    regressions = [e for e in examples if e["example_type"] == "regression"]
    assert [e["query_id"] for e in improvements] == ["q1", "q9"]
    assert [e["query_id"] for e in regressions] == ["q2", "q3"]


def test_ranking_json_rows_include_winning_representations():
    from ragbench import retrieval

    hits = [retrieval.DocHit("d1", 0.9, "d1::0000:propositions:01")]
    row = evalrun.ranking_json_rows("q1", "propositions", hits)
    assert row["results"][0]["winning_representation_id"] == "d1::0000:propositions:01"
    fused = [retrieval.FusedHit("d1", score=0.03, contributions={"title_dense": retrieval.ArmContribution(1, 1 / 61, "x")})]
    row_f = evalrun.ranking_json_rows("q1", "hybrid", fused)
    assert row_f["results"][0]["contributions"]["title_dense"]["rank"] == 1


def test_chunks_cache_suffix_changes_with_corpus_and_settings(monkeypatch):
    from ragbench.chunking import chunks_cache_suffix

    suffix_a = chunks_cache_suffix("corpus-hash-a")
    assert chunks_cache_suffix("corpus-hash-b") != suffix_a
    monkeypatch.setattr(evalrun.config, "CHUNK_SIZE_TOKENS", 128)
    assert chunks_cache_suffix("corpus-hash-a") != suffix_a


def test_index_fingerprint_changes_with_entries():
    from ragbench import retrieval

    e1 = [retrieval.Entry("a::0000:raw", "d1", "x")]
    e2 = [retrieval.Entry("b::0000:raw", "d2", "x")]
    assert evalrun.rep_ids_fingerprint(e1) != evalrun.rep_ids_fingerprint(e2)
    assert evalrun.rep_ids_fingerprint(e1) == evalrun.rep_ids_fingerprint([retrieval.Entry("a::0000:raw", "d1", "unused")])