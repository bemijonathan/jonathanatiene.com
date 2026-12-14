from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ragbench import lexical


@dataclass(frozen=True)
class Entry:
    representation_id: str
    doc_id: str
    text: str


@dataclass
class DocHit:
    doc_id: str
    score: float
    winning_representation_id: str


@dataclass
class ArmContribution:
    rank: int
    rrf: float
    winning_representation_id: str | None


@dataclass
class FusedHit:
    doc_id: str
    score: float
    contributions: dict[str, ArmContribution]


def aggregate_doc_scores(
    scored_entries: list[tuple[str, str, float]]
) -> list[DocHit]:
    """Collapse a scored representation list to one DocHit per doc, using the
    highest-scoring representation (ties broken by representation id)."""
    best: dict[str, tuple[float, str]] = {}
    for rep_id, doc_id, score in scored_entries:
        current = best.get(doc_id)
        if current is None or score > current[0] or (score == current[0] and rep_id < current[1]):
            best[doc_id] = (score, rep_id)
    hits = [
        DocHit(doc_id=doc_id, score=score, winning_representation_id=rep_id)
        for doc_id, (score, rep_id) in best.items()
    ]
    hits.sort(key=lambda hit: (-hit.score, hit.doc_id))
    return hits


def rank_representations(
    scored_entries: list[tuple[str, str, float]]
) -> list[DocHit]:
    """Sorted representation-level ranking unchanged: duplicate rows for the
    same doc are retained, so chunk multiplicity can push other docs out of
    top-k. Metrics dedupe first-occurrence per doc when they consume this."""
    ordered = sorted(scored_entries, key=lambda item: (-item[2], item[0]))
    return [
        DocHit(doc_id=doc_id, score=score, winning_representation_id=rep_id)
        for rep_id, doc_id, score in ordered
    ]


def dedupe_docs(hits: list[DocHit]) -> list[DocHit]:
    """First occurrence per doc ordered by the input ranking; the repr kept
    is the one at that first index."""
    first: dict[str, DocHit] = {}
    for hit in hits:
        if hit.doc_id in first:
            continue
        first[hit.doc_id] = hit
    return list(first.values())


def dense_ranking(
    index: Any, query_vec: np.ndarray, k: int | None = None
) -> list[DocHit]:
    if index.ntotal == 0:
        return []
    scores, idxs = index.search(query_vec, k=k if k is not None else index.ntotal)
    scored = [(index.rep_ids[idx], index.doc_ids[idx], score) for score, idx in zip(scores, idxs)]
    return rank_representations(scored)


def bm25_ranking(index: Any, query_text: str) -> list[DocHit]:
    tokens = lexical.tokenize(query_text)
    scores = index.get_scores(tokens)
    scored = [(index.rep_ids[i], index.doc_ids[i], float(scores[i])) for i in range(len(scores))]
    return rank_representations(scored)


def rrf_fuse(
    rankings: dict[str, list[DocHit]], keep: int = 100
) -> list[FusedHit]:
    from ragbench import config

    acc: dict[str, float] = {}
    contributions: dict[str, dict[str, ArmContribution]] = {}
    for arm, hits in rankings.items():
        for rank, hit in enumerate(dedupe_docs(hits)[:keep], start=1):
            score = 1.0 / (float(config.RRF_K + rank))
            if hit.doc_id not in acc:
                acc[hit.doc_id] = 0.0
                contributions[hit.doc_id] = {}
            acc[hit.doc_id] += score
            contributions[hit.doc_id][arm] = ArmContribution(
                rank=rank,
                rrf=score,
                winning_representation_id=hit.winning_representation_id,
            )
    fused = [
        FusedHit(doc_id=doc_id, score=score, contributions=contributions[doc_id])
        for doc_id, score in acc.items()
    ]
    fused.sort(key=lambda hit: (-hit.score, hit.doc_id))
    return fused[:keep]