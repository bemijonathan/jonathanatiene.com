from __future__ import annotations

import numpy as np
import pytest

from ragbench import lexical, retrieval
from ragbench.config import EMBEDDING_DIM


def make_raw_hits(doc_ids, scores, reps):
    hits = []
    for i, doc in enumerate(doc_ids):
        hits.append(retrieval.DocHit(doc_id=doc, score=scores[i], winning_representation_id=reps[i]))
    return hits


def test_aggregate_duplicate_chunks_contribute_one_document():
    scored = [
        ("d1::0000:raw", "d1", 0.9),
        ("d1::0001:raw", "d1", 0.7),
        ("d1::0002:raw", "d1", 0.95),
        ("d2::0000:raw", "d2", 0.6),
    ]
    hits = retrieval.aggregate_doc_scores(scored)
    assert [h.doc_id for h in hits] == ["d1", "d2"]
    assert hits[0].score == 0.95
    assert hits[0].winning_representation_id == "d1::0002:raw"


def test_deterministic_tie_ordering():
    scored = [
        ("r1", "d2", 0.5),
        ("r2", "d1", 0.5),
        ("r3", "d3", 0.5),
    ]
    hits = retrieval.aggregate_doc_scores(scored)
    assert [h.doc_id for h in hits] == ["d1", "d2", "d3"]
    again = retrieval.aggregate_doc_scores(list(reversed(scored)))
    assert [h.doc_id for h in again] == ["d1", "d2", "d3"]


def test_equal_entry_scores_warn_by_rep_id():
    scored = [
        ("d1::0001:raw", "d1", 0.8),
        ("d1::0000:raw", "d1", 0.8),
    ]
    hits = retrieval.aggregate_doc_scores(scored)
    assert hits[0].winning_representation_id == "d1::0000:raw"


def test_relevant_doc_stays_below_top_k_despite_duplicates():
    scored = []
    for i in range(10):
        scored.append((f"e::chunk{i}", "e", 0.95 - i * 0.001))
    scored.append(("d::chunk0", "d", 0.9))
    hits = retrieval.rank_representations(scored)
    top5 = [h.doc_id for h in hits[:5]]
    assert "d" not in top5


def test_aggregate_doc_scores_greedy_best_per_doc():
    scored = [
        ("d1::0000:raw", "d1", 0.3),
        ("d1::0001:raw", "d1", 0.9),
        ("d2::0000:raw", "d2", 0.6),
    ]
    hits = retrieval.aggregate_doc_scores(scored)
    assert [h.doc_id for h in hits] == ["d1", "d2"]
    assert hits[0].winning_representation_id == "d1::0001:raw"


def test_rrf_contribution_uses_first_seen_representation():
    ranking = [
        retrieval.DocHit("d1", 0.9, "d1::0003:x"),
        retrieval.DocHit("d1", 0.8, "d1::0000:x"),
        retrieval.DocHit("d2", 0.7, "d2::0000:x"),
    ]
    fused = retrieval.rrf_fuse({"title_dense": ranking}, keep=10)
    d1 = next(h for h in fused if h.doc_id == "d1")
    assert d1.contributions["title_dense"].rank == 1
    assert d1.contributions["title_dense"].winning_representation_id == "d1::0003:x"


def test_rrf_fusion_duplicate_docs_vote_once_per_arm():
    title_ranking = [
        retrieval.DocHit("d1", 0.9, "t1"),
        retrieval.DocHit("d2", 0.8, "t2"),
        retrieval.DocHit("d3", 0.7, "t3"),
    ]
    bm25_ranking = [
        retrieval.DocHit("d3", 5.0, "b3"),
        retrieval.DocHit("d1", 4.0, "b1"),
    ]
    fused = retrieval.rrf_fuse({"title_dense": title_ranking, "bm25": bm25_ranking}, keep=10)
    assert {h.doc_id for h in fused} == {"d1", "d2", "d3"}
    for hit in fused:
        assert len(hit.contributions) <= 2
        distinct = {c.representation_id for c in ()}
    d1 = next(h for h in fused if h.doc_id == "d1")
    assert d1.contributions["title_dense"].rank == 1
    assert d1.contributions["bm25"].rank == 2
    assert d1.score == pytest.approx(1 / 61 + 1 / 62)


def test_rrf_fusion_keeps_only_first_100_per_arm():
    many = [retrieval.DocHit(f"d{i:04d}", -(i / 1000), f"r{i}") for i in range(200)]
    fused = retrieval.rrf_fuse({"a": many}, keep=100)
    assert len(fused) == 100
    assert fused[0].doc_id == "d0000"


def test_bm25_tokenization_regex():
    assert lexical.tokenize("The quick brown fox, ran!") == ["the", "quick", "brown", "fox", "ran"]
    assert lexical.tokenize("In-vitro data (n=3)") == ["in", "vitro", "data", "n", "3"]


def test_bm25_index_scores_and_load(tmp_path):
    from ragbench.lexical import Bm25Index

    index = Bm25Index(
        "bm25",
        ["the cat sat", "the dog ran", "bird flew away"],
        ["c1:bm25", "c2:bm25", "c3:bm25"],
        ["d1", "d2", "d3"],
    )
    scores = index.get_scores(lexical.tokenize("cat sat"))
    assert float(scores[0]) == max(float(s) for s in scores)
    index_dir = tmp_path / "bm25"
    index.save(index_dir)
    loaded = Bm25Index.load(index_dir, "bm25")
    assert loaded.rep_ids == index.rep_ids
    assert loaded.doc_ids == index.doc_ids
    again = loaded.get_scores(lexical.tokenize("cat sat"))
    assert np.allclose(again, scores)