from __future__ import annotations

import math

import pytest

from ragbench import metrics


def test_recall_at_k_hand_calculated_multipositive():
    relevant = {"a": 1, "b": 1, "c": 2}
    ranking = ["x", "a", "y", "b"]
    assert metrics.recall_at_k(ranking, relevant, 2) == 1 / 3
    assert metrics.recall_at_k(ranking, relevant, 4) == 2 / 3
    assert metrics.recall_at_k(ranking, relevant, 1) == 0.0
    assert metrics.recall_at_k(ranking, relevant, 10) == 2 / 3


def test_recall_with_missing_result():
    relevant = {"a": 1, "b": 1, "c": 2}
    ranking = ["x", "a"]
    assert metrics.recall_at_k(ranking, relevant, 10) == 1 / 3


def test_ndcg_at_k_hand_calculated_multipositive():
    relevant = {"a": 1, "b": 1, "c": 2}
    ranking = ["x", "a", "y", "b"]
    dcg = (2 ** 1 - 1) / math.log2(3) + (2 ** 1 - 1) / math.log2(5)
    idcg = (2 ** 2 - 1) / math.log2(2) + (2 ** 1 - 1) / math.log2(3) + (2 ** 1 - 1) / math.log2(4)
    assert metrics.ndcg_at_k(ranking, relevant, 10) == pytest.approx(dcg / idcg)
    assert metrics.ndcg_at_k(ranking, relevant, 1) == pytest.approx(0.0)
    assert metrics.ndcg_at_k(ranking, relevant, 2) == pytest.approx(
        (2 ** 1 - 1) / math.log2(3) / ((2 ** 2 - 1) / math.log2(2) + (2 ** 1 - 1) / math.log2(3))
    )


def test_ndcg_unjudged_documents_gain_zero():
    relevant = {"a": 1}
    ranking = ["unjudged1", "a"]
    dcg = (2 ** 1 - 1) / math.log2(3)
    idcg = (2 ** 1 - 1) / math.log2(2)
    assert metrics.ndcg_at_k(ranking, relevant, 10) == pytest.approx(dcg / idcg)


def test_best_relevant_rank():
    relevant = {"a": 1, "d": 3}
    assert metrics.best_relevant_rank(["x", "a", "y"], relevant) == 2
    assert metrics.best_relevant_rank(["x", "y", "z"], relevant) is None
    assert metrics.best_relevant_rank(["d"], relevant) == 1


def test_positive_judgments_excludes_zero_rows():
    assert metrics.positive_judgments({"a": 0, "b": 2, "c": 0}) == {"b": 2}
    assert metrics.positive_judgments(None) == {}


def test_aggregate_is_mean_over_exact_population():
    per_query = {
        "q1": {"ndcg@10": 1.0, "recall@5": 1.0, "recall@10": 1.0},
        "q2": {"ndcg@10": 0.0, "recall@5": 0.0, "recall@10": 0.0},
        "q3": {"ndcg@10": 0.5, "recall@5": 0.5, "recall@10": 0.5},
    }
    agg = metrics.aggregate_metrics(per_query)
    assert agg["ndcg@10"] == pytest.approx(0.5)
    assert agg["recall@5"] == pytest.approx(0.5)


def test_bootstrap_returns_zero_interval_for_identical_scores():
    per_query = {f"q{i}": {"a": 0.4 + i / 100, "b": 0.4 + i / 100} for i in range(20)}
    boot = metrics.paired_bootstrap_ndcg(per_query, "a", "b", n=100)
    assert boot["mean_diff"] == pytest.approx(0.0)
    assert boot["ci_low"] <= boot["mean_diff"] <= boot["ci_high"]


def test_bootstrap_gap_reflects_constant_offset():
    per_query = {f"q{i}": {"a": 0.5, "b": 0.3} for i in range(20)}
    boot = metrics.paired_bootstrap_ndcg(per_query, "a", "b", n=200)
    assert boot["mean_diff"] == pytest.approx(0.2)
    assert boot["ci_low"] == pytest.approx(0.2, abs=1e-6)
    assert boot["ci_high"] == pytest.approx(0.2, abs=1e-6)