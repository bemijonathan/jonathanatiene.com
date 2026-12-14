from __future__ import annotations

import math
import random
from typing import Callable, Iterable, Sequence

from ragbench import config


def positive_judgments(qrels_row: dict[str, int] | None) -> dict[str, int]:
    if not qrels_row:
        return {}
    return {doc_id: rel for doc_id, rel in qrels_row.items() if rel > 0}


def recall_at_k(
    ranking: Sequence[str], relevant: dict[str, int], k: int
) -> float:
    if not relevant:
        return 0.0
    top = set(ranking[:k])
    hit = sum(1 for doc_id in relevant if doc_id in top)
    return hit / len(relevant)


def _log2_discount(rank: int) -> float:
    return math.log2(rank + 1)


def ndcg_at_k(ranking: Sequence[str], relevant: dict[str, int], k: int) -> float:
    if not relevant:
        return 0.0
    dcg = 0.0
    seen: set[str] = set()
    for rank, doc_id in enumerate(ranking[:k], start=1):
        rel = relevant.get(doc_id, 0)
        if rel > 0 and doc_id not in seen:
            dcg += (2.0 ** rel - 1.0) / _log2_discount(rank)
            seen.add(doc_id)
    ideal = sorted((rel for rel in relevant.values()), reverse=True)
    idcg = sum((2.0 ** rel - 1.0) / _log2_discount(rank) for rank, rel in enumerate(ideal[:k], start=1))
    if idcg <= 0:
        return 0.0
    return dcg / idcg


def best_relevant_rank(ranking: Sequence[str], relevant: dict[str, int]) -> int | None:
    for rank, doc_id in enumerate(ranking, start=1):
        if relevant.get(doc_id, 0) > 0:
            return rank
    return None


def mean(values: Sequence[float]) -> float:
    if not values:
        return float("nan")
    return sum(values) / len(values)


def aggregate_metrics(per_query: dict[str, dict[str, float]]) -> dict[str, float]:
    return {name: mean([row[name] for row in per_query.values()]) for name in ("ndcg@10", "recall@5", "recall@10")}


def _pairwise_differences(
    per_query: dict[str, dict[str, float]],
    arm: str,
    reference: str,
    metric: str = config.PRIMARY_METRIC,
) -> list[float]:
    diffs: list[float] = []
    for query_id in sorted(per_query.keys()):
        row = per_query[query_id]
        if arm in row and reference in row:
            diffs.append(row[arm] - row[reference])
    return diffs


def paired_bootstrap_ndcg(
    per_query: dict[str, dict[str, float]],
    arm: str,
    reference: str,
    n: int | None = None,
    seed: int | None = None,
) -> dict:
    metric = config.PRIMARY_METRIC
    diffs = _pairwise_differences(per_query, arm, reference, metric)
    query_ids = sorted(per_query.keys())
    n = n or config.BOOTSTRAP_RESAMPLES
    rng = random.Random(seed if seed is not None else config.SEED)
    if not diffs:
        return {
            "metric": metric,
            "arm": arm,
            "reference": reference,
            "n_resamples": 0,
            "n_queries": 0,
            "mean_diff": float("nan"),
            "ci_low": float("nan"),
            "ci_high": float("nan"),
        }
    base = list(diffs)
    sample_means: list[float] = []
    for _ in range(n):
        total = 0.0
        for _ in range(len(base)):
            total += rng.choice(base)
        sample_means.append(total / len(base))
    sample_means.sort()
    low_index = int(round((config.BOOTSTRAP_ALPHA / 2.0) * (n - 1)))
    high_index = int(round((1.0 - config.BOOTSTRAP_ALPHA / 2.0) * (n - 1)))
    return {
        "metric": metric,
        "arm": arm,
        "reference": reference,
        "n_resamples": n,
        "n_queries": len(query_ids),
        "mean_diff": sum(base) / len(base),
        "ci_low": sample_means[low_index],
        "ci_high": sample_means[min(high_index, n - 1)],
    }