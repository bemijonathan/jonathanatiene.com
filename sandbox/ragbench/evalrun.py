from __future__ import annotations

import csv
import importlib.metadata
import io
import json
import os
import random
import statistics
import time as _time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from ragbench import config, data, metrics, retrieval
from ragbench.chunking import ChunkRecord, ChunkStats
from ragbench.dense import DenseIndex, FaissIndexError
from ragbench.embedder import Embedder
from ragbench.lexical import Bm25Index


class RunError(RuntimeError):
    pass


class GenerationCoverageError(RunError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_run_id(kind: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    suffix = os.urandom(2).hex()
    return f"{ts}-{kind}-{suffix}"


def write_text_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def load_generation_payloads(chunks: list[ChunkRecord]) -> dict[str, dict[str, Any]]:
    from ragbench import generation as genmod

    cache = genmod.GenerationCache()
    out: dict[str, dict[str, Any]] = {}
    for chunk in chunks:
        payload = cache.load(genmod.generation_cache_key(chunk))
        if payload is not None:
            out[chunk.chunk_id] = payload
    return out


def check_generation_coverage(chunks: list[ChunkRecord]) -> list[str]:
    from ragbench import generation as genmod

    cache = genmod.GenerationCache()
    missing: list[str] = []
    for chunk in chunks:
        payload = cache.load(genmod.generation_cache_key(chunk))
        if not genmod.is_completed(payload):
            missing.append(chunk.chunk_id)
    return missing


def rep_ids_fingerprint(entries: list[retrieval.Entry]) -> str:
    return config.sha256_hex("\n".join(e.representation_id for e in entries))


@dataclass
class RunContext:
    kind: str
    run_id: str
    run_dir: Path
    arms: list[str]
    query_ids: list[str]
    queries: dict[str, str]
    qrels: dict[str, dict[str, int]]
    device: str
    batch_size: int
    offline: bool
    dataset: data.SciFactData
    chunks: list[ChunkRecord]
    chunk_stats: ChunkStats
    chunk_seconds: float
    embedder: Embedder
    dense_indexes: dict[str, DenseIndex]
    bm25_index: Bm25Index
    generation_payloads: dict[str, dict[str, Any]] = field(default_factory=dict)
    index_timing: dict[str, dict] = field(default_factory=dict)
    failures: list[dict] = field(default_factory=list)
    started_utc: str = ""
    finished_utc: str = ""


def build_entries(chunks: list[ChunkRecord], tokenizer) -> dict[str, list[retrieval.Entry]]:
    from ragbench.chunking import title_prefix_tokens

    bm25: list[retrieval.Entry] = []
    raw: list[retrieval.Entry] = []
    title: list[retrieval.Entry] = []
    for chunk in sorted(chunks, key=lambda c: c.chunk_id):
        prefix, _ = title_prefix_tokens(chunk.title, tokenizer)
        combined = f"{prefix}\n{chunk.source_text}" if prefix else chunk.source_text
        bm25.append(retrieval.Entry(f"{chunk.chunk_id}:bm25", chunk.doc_id, combined))
        raw.append(retrieval.Entry(f"{chunk.chunk_id}:raw", chunk.doc_id, chunk.source_text))
        title.append(retrieval.Entry(f"{chunk.chunk_id}:title", chunk.doc_id, combined))
    return {"bm25": bm25, "raw_dense": raw, "title_dense": title}


def generation_entries(
    payloads: list[dict[str, Any]], view_kind: str
) -> list[retrieval.Entry]:
    entries: list[retrieval.Entry] = []
    for payload in sorted(payloads, key=lambda p: p.get("cache_key", "")):
        if payload.get("status") != "valid":
            continue
        items = (payload.get("output") or {}).get(view_kind, []) or []
        for index, item in enumerate(items):
            entries.append(
                retrieval.Entry(
                    representation_id=f"{payload['chunk_id']}:{view_kind}:{index:02d}",
                    doc_id=payload["doc_id"],
                    text=item["text"],
                )
            )
    return entries


def build_or_load_bm25(name: str, entries: list[retrieval.Entry]) -> tuple[Bm25Index, dict[str, Any]]:
    index_dir = config.INDEX_DIR / name
    timing_path = index_dir / "timing.json"
    try:
        index = Bm25Index.load(index_dir, name)
        if index.ntotal != len(entries):
            raise FileNotFoundError("row count changed")
        timing = json.loads(timing_path.read_text("utf-8")) if timing_path.exists() else {}
        return index, {"cached": True, "timing": timing}
    except (FileNotFoundError, TypeError, ValueError, OSError):
        pass
    index = Bm25Index(
        name,
        [e.text for e in entries],
        [e.representation_id for e in entries],
        [e.doc_id for e in entries],
    )
    index_dir.mkdir(parents=True, exist_ok=True)
    build_s = index.save(index_dir)
    payload = {"built_utc": utc_now(), "build_seconds": build_s, "n": len(entries)}
    write_text_atomic(timing_path, json.dumps(payload, sort_keys=True))
    return index, {"cached": False, "timing": payload}


def build_or_load_dense(
    embedder: Embedder, name: str, entries: list[retrieval.Entry], offline: bool
) -> tuple[DenseIndex, dict[str, Any]]:
    index_dir = config.INDEX_DIR / name
    timing_path = index_dir / "timing.json"
    expected_meta: dict[str, Any] = {
        "name": name,
        "index_type": "IndexFlatIP",
        "dim": config.EMBEDDING_DIM,
        "normalized": True,
        "dtype": "float32",
        "embedding_model": config.EMBEDDING_MODEL,
        "embedding_revision": embedder.revision,
        "query_prefix_applied": False,
        "n": len(entries),
        "rep_ids_fingerprint": rep_ids_fingerprint(entries),
        "chunk_config_hash": config.chunk_config_hash(),
    }
    try:
        index = DenseIndex.load(index_dir, name, expected_meta)
        timing = json.loads(timing_path.read_text("utf-8")) if timing_path.exists() else {}
        return index, {
            "cached": True,
            "timing": timing,
            "embedding": {"hit": True, "fresh_seconds": None},
        }
    except (FaissIndexError, FileNotFoundError, KeyError, ValueError, OSError):
        pass
    texts = [e.text for e in entries]
    vectors, embed_meta = embedder.cached_encode(
        f"doc-{name}",
        texts,
        prefix=None,
        key_extra={"arm": name, "chunk_config_hash": config.chunk_config_hash()},
    )
    rep_ids = [e.representation_id for e in entries]
    doc_ids = [e.doc_id for e in entries]
    built_start = _time.perf_counter()
    index = DenseIndex(name, vectors, rep_ids, doc_ids, expected_meta)
    build_s = index.save(index_dir)
    total_s = _time.perf_counter() - built_start
    payload = {
        "built_utc": utc_now(),
        "build_seconds": build_s,
        "construction_seconds": build_s if not embed_meta["hit"] else None,
        "n": len(entries),
    }
    write_text_atomic(timing_path, json.dumps(payload, sort_keys=True))
    return index, {
        "cached": False,
        "timing": payload,
        "embedding": embed_meta,
    }


def per_arm_coverage(
    chunks: list[ChunkRecord], payloads: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    valid_chunks: set[str] = set()
    valid_docs: set[str] = set()
    completed = 0
    invalid = 0
    empty = 0
    for chunk in chunks:
        payload = payloads.get(chunk.chunk_id)
        if payload is None:
            continue
        completed += 1
        status = payload.get("status")
        if status == "invalid":
            invalid += 1
            continue
        if status == "valid_empty":
            empty += 1
        for view_kind in ("propositions", "questions"):
            items = (payload.get("output") or {}).get(view_kind, []) or []
            if items:
                valid_chunks.add(chunk.chunk_id)
                valid_docs.add(chunk.doc_id)
    n = max(len(chunks), 1)
    return {
        "chunks": len(chunks),
        "chunks_completed_attempts": completed,
        "chunks_invalid": invalid,
        "chunks_valid_empty": empty,
        "chunks_with_valid_items": len(valid_chunks),
        "docs_with_valid_items": len(valid_docs),
        "chunk_coverage": len(valid_chunks) / n,
        "doc_coverage": len(valid_docs) / max(len({c.doc_id for c in chunks}), 1),
    }


class Evaluator:
    def __init__(self, ctx: RunContext):
        self.ctx = ctx

    def single_arm(self, arm: str, qtext: str, qvec: np.ndarray) -> list[Any]:
        if arm == "bm25":
            return retrieval.bm25_ranking(self.ctx.bm25_index, qtext)
        return retrieval.dense_ranking(self.ctx.dense_indexes[arm], qvec)

    def arm_ranking(self, arm: str, qtext: str, qvec: np.ndarray) -> list[Any]:
        spec = config.ARMS[arm]
        if spec.kind == "fused":
            parts = {a: self.single_arm(a, qtext, qvec) for a in spec.fused_from}
            return retrieval.rrf_fuse(parts, keep=config.FUSION_KEEP)
        return self.single_arm(arm, qtext, qvec)


def ranking_json_rows(query_id: str, arm: str, ranking: list[Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for rank, hit in enumerate(ranking[: config.RANKING_KEEP], start=1):
        if isinstance(hit, retrieval.FusedHit):
            contributions: dict[str, Any] | None = {}
            for part, contrib in hit.contributions.items():
                contributions[part] = {
                    "rank": contrib.rank,
                    "rrf": contrib.rrf,
                    "winning_representation_id": contrib.winning_representation_id,
                }
            winning_rep: str | None = None
        else:
            contributions = None
            winning_rep = hit.winning_representation_id
        score = hit.score if isinstance(hit, retrieval.DocHit) else hit.score
        rows.append(
            {
                "rank": rank,
                "doc_id": hit.doc_id,
                "score": float(score),
                "winning_representation_id": winning_rep,
                "contributions": contributions,
            }
        )
    return {"query_id": query_id, "arm": arm, "n_results": len(rows), "results": rows}


def evaluate_quality(ctx: RunContext) -> tuple[list[dict], list[dict]]:
    evaluator = Evaluator(ctx)
    texts = [ctx.queries[qid] for qid in ctx.query_ids]
    qmatrix, _ = ctx.embedder.cached_encode(
        "queries", texts, prefix=config.QUERY_PREFIX
    )
    per_query: list[dict] = []
    rankings: list[dict] = []
    for row_index, qid in enumerate(ctx.query_ids):
        qtext = ctx.queries[qid]
        qvec = qmatrix[row_index]
        relevant = metrics.positive_judgments(ctx.qrels.get(qid))
        for arm in ctx.arms:
            ranking = evaluator.arm_ranking(arm, qtext, qvec)
            ranked_ids = [hit.doc_id for hit in ranking]
            per_query.append(
                {
                    "query_id": qid,
                    "arm": arm,
                    "ndcg@10": metrics.ndcg_at_k(ranked_ids, relevant, 10),
                    "recall@5": metrics.recall_at_k(ranked_ids, relevant, 5),
                    "recall@10": metrics.recall_at_k(ranked_ids, relevant, 10),
                    "n_relevant": len(relevant),
                    "best_relevant_rank": metrics.best_relevant_rank(
                        ranked_ids[: config.RANKING_KEEP], relevant
                    ),
                }
            )
            rankings.append(ranking_json_rows(qid, arm, ranking))
    return per_query, rankings


def bm25_hits_from_tokens(index: Bm25Index, tokens: list[str]):
    scores = index.get_scores(tokens)
    scored = [(index.rep_ids[i], index.doc_ids[i], float(scores[i])) for i in range(len(scores))]
    return retrieval.aggregate_doc_scores(scored)


def measure_latency(ctx: RunContext) -> dict[str, dict[str, float]]:
    embedder = ctx.embedder
    arms = ctx.arms
    all_test = [ctx.queries[qid] for qid in ctx.query_ids]
    prec_vecs = embedder.encode_queries(all_test)
    prec_tokens = [retrieval.lexical.tokenize(t) for t in all_test]
    arm_order = {arm: [] for arm in arms}

    def timed(fn):
        embedder.sync()
        start = _time.perf_counter()
        fn()
        embedder.sync()
        return (_time.perf_counter() - start) * 1000.0

    def dense_ranking_cached(arm: str, qvec: np.ndarray):
        return retrieval.dense_ranking(ctx.dense_indexes[arm], qvec)

    def search_only(arm: str, qvec: np.ndarray, tokens: list[str]) -> None:
        if arm == "bm25":
            bm25_hits_from_tokens(ctx.bm25_index, tokens)
        elif arm == "hybrid":
            b1 = bm25_hits_from_tokens(ctx.bm25_index, tokens)
            t1 = dense_ranking_cached("title_dense", qvec)
            retrieval.rrf_fuse({"bm25": b1, "title_dense": t1}, keep=config.FUSION_KEEP)
        elif arm == "multi_view":
            parts = {a: dense_ranking_cached(a, qvec) for a in config.ARMS[arm].fused_from}
            retrieval.rrf_fuse(parts, keep=config.FUSION_KEEP)
        else:
            dense_ranking_cached(arm, qvec)

    def e2e(arm: str, qtext: str, qvec: np.ndarray, tokens: list[str]) -> None:
        if arm == "bm25":
            bm25_hits_from_tokens(ctx.bm25_index, retrieval.lexical.tokenize(qtext))
        elif arm in ("raw_dense", "title_dense", "propositions", "questions"):
            fresh = embedder.encode_queries([qtext])[0]
            retrieval.dense_ranking(ctx.dense_indexes[arm], fresh)
        elif arm == "hybrid":
            b1 = bm25_hits_from_tokens(ctx.bm25_index, retrieval.lexical.tokenize(qtext))
            fresh = embedder.encode_queries([qtext])[0]
            t1 = retrieval.dense_ranking(ctx.dense_indexes["title_dense"], fresh)
            retrieval.rrf_fuse({"bm25": b1, "title_dense": t1}, keep=config.FUSION_KEEP)
        elif arm == "multi_view":
            fresh = embedder.encode_queries([qtext])[0]
            parts = {a: retrieval.dense_ranking(ctx.dense_indexes[a], fresh) for a in config.ARMS[arm].fused_from}
            retrieval.rrf_fuse(parts, keep=config.FUSION_KEEP)

    warmup_ids = sorted(ctx.dataset.train_qrels.keys())[: config.LATENCY_WARMUP_QUERIES]
    for qid in warmup_ids:
        qtext = ctx.queries.get(qid)
        if not qtext:
            continue
        for arm in arms:
            e2e(arm, qtext, None, retrieval.lexical.tokenize(qtext))

    rng = random.Random(config.SEED)
    order = sorted(ctx.query_ids)
    rng.shuffle(order)
    per_arm: dict[str, dict[str, list[float]]] = {
        arm: {"query_ms": [], "search_only_ms": []} for arm in arms
    }
    for _ in range(config.LATENCY_PASSES):
        for j, qid in enumerate(order):
            qtext = ctx.queries[qid]
            qvec = prec_vecs[j]
            tokens = prec_tokens[j]
            for arm in arms:
                per_arm[arm]["query_ms"].append(timed(lambda arm=arm, q=qtext, qv=qvec, tk=tokens: e2e(arm, q, qv, tk)))
                per_arm[arm]["search_only_ms"].append(timed(lambda arm=arm, qv=qvec, tk=tokens: search_only(arm, qv, tk)))
    result: dict[str, dict[str, float]] = {}
    for arm in arms:
        q = sorted(per_arm[arm]["query_ms"])
        s = sorted(per_arm[arm]["search_only_ms"])
        result[arm] = {
            "query_median_ms": statistics.median(q),
            "query_p95_ms": float(np.percentile(q, 95)) if q else float("nan"),
            "search_only_median_ms": statistics.median(s),
            "search_only_p95_ms": float(np.percentile(s, 95)) if s else float("nan"),
        }
    return result


def index_storage_bytes(arms: list[str]) -> dict[str, Any]:
    per_arm: dict[str, Any] = {}
    physical: set[Path] = set()

    def dir_bytes(arm: str) -> int:
        index_dir = config.INDEX_DIR / arm
        files = [p for p in index_dir.iterdir() if p.is_file()] if index_dir.exists() else []
        for path in files:
            physical.add(path)
        return sum(p.stat().st_size for p in files)

    for arm in arms:
        spec = config.ARMS[arm]
        if spec.kind == "fused":
            constituents = {a: dir_bytes(a) for a in spec.fused_from}
            per_arm[arm] = {
                "logical_bytes": sum(constituents.values()),
                "constituents": constituents,
            }
        else:
            per_arm[arm] = dir_bytes(arm)
    total_unique = sum(p.stat().st_size for p in physical)
    return {"per_arm_bytes": per_arm, "total_unique_bytes": total_unique}


def cache_bytes() -> tuple[int, int]:
    cache_total = 0
    model_total = 0
    for path in config.CACHE_DIR.rglob("*"):
        if path.is_file():
            try:
                size = path.stat().st_size
            except OSError:
                continue
            relative = path.relative_to(config.CACHE_DIR)
            if relative.parts and relative.parts[0] in {
                d.name for d in config.MODEL_DISK_DIRS
            }:
                model_total += size
            else:
                cache_total += size
    return cache_total, model_total


def select_examples(
    per_query: list[dict],
    ctx: RunContext,
    max_per_category: int | None = None,
) -> list[dict]:
    max_per_category = max_per_category or config.EXAMPLES_PER_CATEGORY
    by_query: dict[str, dict[str, float]] = {}
    for row in per_query:
        by_query.setdefault(row["query_id"], {})[row["arm"]] = row["ndcg@10"]

    payloads_by_doc: dict[str, dict[str, Any]] = {}
    for payload in ctx.generation_payloads.values():
        payloads_by_doc[payload["doc_id"]] = payload
    doc_chunks: dict[str, list[ChunkRecord]] = {}
    for chunk in ctx.chunks:
        doc_chunks.setdefault(chunk.doc_id, []).append(chunk)
    doc_titles: dict[str, str] = {}
    for doc in ctx.dataset.corpus.values():
        doc_titles[doc.doc_id] = doc.title

    def doc_payload(doc_id: str) -> dict[str, Any]:
        generated = payloads_by_doc.get(doc_id)
        chunks_info = [
            {"chunk_id": c.chunk_id, "source_text": c.source_text[:2000]}
            for c in (doc_chunks.get(doc_id) or [])[:2]
        ]
        return {
            "doc_id": doc_id,
            "title": doc_titles.get(doc_id, ""),
            "chunks": chunks_info,
            "generated_texts": (
                {
                    "propositions": (generated.get("output") or {}).get("propositions", []) or [],
                    "questions": (generated.get("output") or {}).get("questions", []) or [],
                }
                if generated
                else None
            ),
        }

    non_baseline = [
        arm for arm in ctx.arms if arm not in ("bm25", "raw_dense", "title_dense", "hybrid")
    ]

    examples: list[dict] = []
    for arm in non_baseline:
        positive: list[tuple[float, str]] = []
        negative: list[tuple[float, str]] = []
        for qid in sorted(by_query.keys()):
            base = by_query[qid].get("hybrid")
            other = by_query[qid].get(arm)
            if base is None or other is None:
                continue
            delta = other - base
            if delta > 0:
                positive.append((delta, qid))
            elif delta < 0:
                negative.append((delta, qid))
        positive.sort(key=lambda pair: (-pair[0], pair[1]))
        negative.sort(key=lambda pair: (pair[0], pair[1]))
        for kind, seq in (("improvement", positive[:max_per_category]), ("regression", negative[:max_per_category])):
            for delta, qid in seq:
                examples.append(
                    {
                        "example_type": kind,
                        "query_id": qid,
                        "arm": arm,
                        "query_text": ctx.queries[qid],
                        "arm_ndcg@10": by_query[qid].get(arm, float("nan")),
                        "hybrid_ndcg@10": by_query[qid].get("hybrid", float("nan")),
                        "delta": delta,
                        "docs": [],
                    }
                )
    for arm in non_baseline:
        shared: list[str] = [
            qid
            for qid in sorted(by_query.keys())
            if by_query[qid].get("hybrid") == 0.0
            and by_query[qid].get(arm) == 0.0
            and by_query[qid].get("hybrid") is not None
            and by_query[qid].get(arm) is not None
        ]
        for qid in shared[:max_per_category]:
            examples.append(
                {
                    "example_type": "shared_failure",
                    "query_id": qid,
                    "arm": arm,
                    "query_text": ctx.queries[qid],
                    "arm_ndcg@10": by_query[qid].get(arm, 0.0),
                    "hybrid_ndcg@10": by_query[qid].get("hybrid", 0.0),
                    "delta": 0.0,
                    "docs": [],
                }
            )
    return examples


def assemble_metrics_csv(ctx: RunContext, per_query: list[dict], latency: dict, coverage: dict[str, Any]) -> list[dict]:
    from ragbench import generation as genmod

    by_q: dict[str, dict[str, dict[str, float]]] = {}
    for row in per_query:
        by_q.setdefault(row["query_id"], {})[row["arm"]] = row
    rows: list[dict] = []
    for arm in ctx.arms:
        arm_queries = [q for q in ctx.query_ids if arm in by_q[q]]
        if len(arm_queries) != len(ctx.query_ids):
            raise RunError(
                f"arm {arm!r} missing scores for {len(ctx.query_ids) - len(arm_queries)} "
                "queries; evaluation populations must be identical across arms"
            )
        metric_names = ("ndcg@10", "recall@5", "recall@10")
        cols: dict[str, Any] = {"arm": arm, "stage": config.ARMS[arm].stage}
        for name in metric_names:
            cols[name] = metrics.mean([by_q[q][arm][name] for q in ctx.query_ids if arm in by_q[q]])
        for ref in ("title_dense", "hybrid"):
            if arm == ref:
                cols[f"ndcg@10_mean_diff_vs_{ref}"] = 0.0
                cols[f"ndcg@10_ci_low_vs_{ref}"] = 0.0
                cols[f"ndcg@10_ci_high_vs_{ref}"] = 0.0
                continue
            boot = metrics.paired_bootstrap_ndcg(
                {
                    qid: {
                        arm_sub: by_q[qid][arm_sub]["ndcg@10"]
                        for arm_sub in (arm, ref)
                        if arm_sub in by_q[qid]
                    }
                    for qid in ctx.query_ids
                    if arm in by_q[qid] and ref in by_q[qid]
                },
                arm,
                ref,
            )
            cols[f"ndcg@10_mean_diff_vs_{ref}"] = boot["mean_diff"]
            cols[f"ndcg@10_ci_low_vs_{ref}"] = boot["ci_low"]
            cols[f"ndcg@10_ci_high_vs_{ref}"] = boot["ci_high"]
        if latency:
            cols["query_latency_median_ms"] = latency.get(arm, {}).get("query_median_ms")
            cols["query_latency_p95_ms"] = latency.get(arm, {}).get("query_p95_ms")
            cols["search_only_median_ms"] = latency.get(arm, {}).get("search_only_median_ms")
            cols["search_only_p95_ms"] = latency.get(arm, {}).get("search_only_p95_ms")
        else:
            for col in ("query_latency_median_ms", "query_latency_p95_ms", "search_only_median_ms", "search_only_p95_ms"):
                cols[col] = ""
        timing = ctx.index_timing.get(arm, {})
        embed_meta = (timing.get("embedding") or {}) if isinstance(timing, dict) else {}
        cols["embedding_hit"] = embed_meta.get("hit", "")
        cols["embedding_seconds"] = embed_meta.get("fresh_seconds", "")
        index_timing = (timing.get("timing") or {}) if isinstance(timing, dict) else {}
        cols["index_build_seconds"] = index_timing.get("build_seconds", "")
        if config.ARMS[arm].uses_generation:
            cols["representation_seconds"] = ""
            cols["coverage_chunk"] = coverage.get("chunk_coverage", "")
            cols["coverage_doc"] = coverage.get("doc_coverage", "")
        else:
            cols["representation_seconds"] = ctx.chunk_seconds
            cols["coverage_chunk"] = 1.0
            cols["coverage_doc"] = 1.0
        if arm in ("bm25", "raw_dense", "title_dense", "propositions", "questions"):
            idx = ctx.bm25_index if arm == "bm25" else ctx.dense_indexes.get(arm)
            cols["index_entries"] = idx.ntotal if idx is not None else 0
            cols["indexed_documents"] = len({idx.doc_ids[i] for i in range(idx.ntotal)}) if idx is not None else 0
        else:
            cols["index_entries"] = ""
            cols["indexed_documents"] = ""
        rows.append(cols)
    return rows


def write_artifacts(ctx: RunContext, per_query: list[dict], rankings: list[dict], metrics_rows: list[dict], latency: dict, examples: list[dict]) -> None:
    from ragbench import generation as genmod
    from ragbench import report

    run_dir = ctx.run_dir
    figures_dir = run_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    per_query_path = run_dir / "per_query.csv"
    with open(per_query_path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["query_id", "arm", "ndcg@10", "recall@5", "recall@10", "n_relevant", "best_relevant_rank"])
        writer.writeheader()
        for row in per_query:
            writer.writerow({k: row.get(k) for k in writer.fieldnames})

    with open(run_dir / "metrics.csv", "w", newline="") as fh:
        fields = list(metrics_rows[0].keys())
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in metrics_rows:
            writer.writerow(row)

    with open(run_dir / "rankings.jsonl", "w") as fh:
        for row in rankings:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    with open(run_dir / "examples.jsonl", "w") as fh:
        for example in examples:
            fh.write(json.dumps(example, ensure_ascii=False) + "\n")

    if ctx.kind == "compare":
        usage = genmod.aggregate_usage(genmod.GenerationCache())
        write_text_atomic(run_dir / "generation_usage.json", json.dumps(usage, indent=2, sort_keys=True))
        review_path = run_dir / "generation_review.csv"
        genmod.write_review_csv(ctx.chunks, genmod.GenerationCache(), review_path)

    storage = index_storage_bytes(ctx.arms)
    cache_total, model_total = cache_bytes()
    review_rows: list[dict] = []
    review_path = run_dir / "generation_review.csv"
    if review_path.exists():
        with open(review_path, newline="") as fh:
            review_rows = list(csv.DictReader(fh))

    manifest = build_manifest(ctx, per_query, metrics_rows, latency, storage=storage, cache_bytes=(cache_total, model_total), review_rows=review_rows)
    artifact_checksums: dict[str, str] = {}
    for path in sorted(run_dir.rglob("*")):
        if path.is_file() and not path.name.endswith(".tmp"):
            artifact_checksums[str(path.relative_to(run_dir))] = config.sha256_hex(path.read_bytes())
    manifest["artifacts_sha256"] = artifact_checksums
    write_text_atomic(run_dir / "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True))

    report.regenerate(run_dir)


def sources_version_hash() -> str:
    files = [Path(__file__).parent.parent / "SPEC.md", Path(__file__).parent.parent / "pyproject.toml"]
    files.extend(sorted(Path(__file__).parent.glob("*.py")))
    block: list[str] = []
    for path in files:
        if path.exists():
            block.append(f"{path.resolve()}\n{path.read_bytes().hex()}")
    return config.sha256_hex("\n".join(block))


def dependency_versions() -> dict[str, str]:
    names = [
        "sentence-transformers",
        "transformers",
        "torch",
        "numpy",
        "faiss-cpu",
        "rank-bm25",
        "httpx",
        "pydantic",
        "matplotlib",
        "huggingface-hub",
    ]
    out: dict[str, str] = {}
    for name in names:
        try:
            out[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            out[name] = "unknown"
    return out


def build_manifest(
    ctx: RunContext,
    per_query: list[dict],
    metrics_rows: list[dict],
    latency: dict,
    storage: dict,
    cache_bytes: tuple[int, int],
    review_rows: list[dict],
) -> dict[str, Any]:
    from ragbench.dense import _faiss

    faiss_module = _faiss()
    faiss_threads = faiss_module.omp_get_max_threads()
    coverage = per_arm_coverage(ctx.chunks, ctx.generation_payloads)
    review_pending = 0
    review_reviewed = 0
    for row in review_rows:
        if str(row.get("review_status", "pending")).strip() == "reviewed":
            review_reviewed += 1
        else:
            review_pending += 1
    indexes = {arm: ctx.dense_indexes[arm].ntotal for arm in ctx.dense_indexes if arm in ctx.arms}
    indexes["bm25"] = ctx.bm25_index.ntotal if "bm25" in ctx.arms else None
    manifest: dict[str, Any] = {
        "config_version": config.CONFIG_VERSION,
        "run_id": ctx.run_id,
        "kind": ctx.kind,
        "started_utc": ctx.started_utc,
        "finished_utc": utc_now(),
        "completion_status": "completed",
        "command": f"python -m ragbench {ctx.kind}",
        "source_version_hash": sources_version_hash(),
        "dependency_versions": dependency_versions(),
        "resolved_config": {
            "device": ctx.device,
            "resolved_device": ctx.embedder.device,
            "batch_size": ctx.batch_size,
            "offline": ctx.offline,
            "arms": list(ctx.arms),
            "embedding_model": config.EMBEDDING_MODEL,
            "embedding_revision": ctx.embedder.revision,
            "embedding_dim": config.EMBEDDING_DIM,
            "max_model_input_tokens": config.MAX_MODEL_INPUT_TOKENS,
            "query_prefix": config.QUERY_PREFIX,
            "chunk_size_tokens": config.CHUNK_SIZE_TOKENS,
            "chunk_overlap_tokens": config.CHUNK_OVERLAP_TOKENS,
            "title_budget_tokens": config.TITLE_BUDGET_TOKENS,
            "chunk_config_hash": config.chunk_config_hash(),
            "bm25_k1": config.BM25_K1,
            "bm25_b": config.BM25_B,
            "bm25_token_pattern": config.BM25_TOKEN_PATTERN,
            "rrf_k": config.RRF_K,
            "fusion_keep": config.FUSION_KEEP,
            "ranking_keep": config.RANKING_KEEP,
            "primary_metric": config.PRIMARY_METRIC,
            "seed": config.SEED,
            "bootstrap_resamples": config.BOOTSTRAP_RESAMPLES,
            "groq_model": config.get_groq_model(),
            "groq_url": config.GROQ_API_URL,
            "groq_temperature": config.GROQ_TEMPERATURE,
            "groq_max_completion_tokens": config.GROQ_MAX_COMPLETION_TOKENS,
            "groq_max_transport_attempts": config.GROQ_MAX_TRANSPORT_ATTEMPTS,
            "groq_content_repair_attempts": config.GROQ_CONTENT_REPAIR_ATTEMPTS,
            "system_prompt_version": config.SYSTEM_PROMPT_VERSION,
            "system_prompt_sha256": config.system_prompt_sha256(),
            "response_schema_sha256": config.response_schema_sha256(),
        },
        "dataset": {
            "url": config.SCIFECT_URL,
            "archive_sha256": ctx.dataset.dataset.archive_sha256,
            "file_sha256": ctx.dataset.dataset.file_sha256,
            "download_date_utc": ctx.dataset.dataset.download_date_utc,
            "corpus_count": ctx.dataset.dataset.corpus_count,
            "expected_corpus_count": ctx.dataset.dataset.expected_corpus_count,
            "test_query_count": ctx.dataset.dataset.test_query_count,
            "expected_test_query_count": ctx.dataset.dataset.expected_test_query_count,
            "train_query_count": ctx.dataset.dataset.train_query_count,
            "license": ctx.dataset.dataset.license,
            "license_source": ctx.dataset.dataset.license_source,
            "task": "Document retrieval over scientific claims and abstracts (SciFact / BEIR)",
            "labels_type": "document-level relevance judgments",
            "pretraining_note": config.SCIFECT_PRETRAINING_NOTE,
        },
        "evaluation_population": {
            "split": "train" if ctx.kind == "smoke" else "test",
            "smoke_development_only": ctx.kind == "smoke",
            "query_ids": list(ctx.query_ids),
            "n_queries": len(ctx.query_ids),
        },
        "faiss": {
            "version": getattr(faiss_module, "__version__", "unknown"),
            "index_type": "IndexFlatIP",
            "dim": config.EMBEDDING_DIM,
            "cpu_threads": faiss_threads,
            "approximate": False,
            "quantization": "none",
        },
        "hardware": {
            "platform": __import__("platform").platform(),
            "machine": __import__("platform").machine(),
            "processor": __import__("platform").processor(),
        },
        "timings": {
            "entry_seconds": None,
            "model_load_seconds": ctx.embedder.model_load_seconds,
            "chunk_build_seconds": ctx.chunk_seconds,
            "per_arm": ctx.index_timing,
        },
        "cache_stats": {},
        "failures": ctx.failures,
        "coverage": coverage,
        "latency": latency,
        "storage": {
            "index": storage,
            "cache_bytes": cache_bytes[0],
            "model_disk_bytes": cache_bytes[1],
            "index_bytes_reported_per_arm": storage["per_arm_bytes"],
            "total_unique_index_bytes": storage["total_unique_bytes"],
        },
        "quality_note": "Score differences are observations, not proof of a causal mechanism.",
        "generation_review": {
            "sample_count": len(review_rows),
            "reviewed": review_reviewed,
            "pending": review_pending,
        },
    }
    return manifest


def collect_failures(ctx: RunContext, chunk_cache: dict) -> list[dict]:
    failures: list[dict] = []
    if not (chunk_cache or {}).get("hit"):
        failures.append(
            {"source": "chunks", "kind": "cache_miss", "message": "chunk cache miss; chunks rebuilt"}
        )
    for arm, timing in sorted(ctx.index_timing.items()):
        if not timing.get("cached"):
            failures.append(
                {"source": "indexes", "kind": "rebuilt", "arm": arm, "message": "index cache miss; index rebuilt"}
            )
        embed = (timing.get("embedding") or {}) if isinstance(timing, dict) else {}
        if embed.get("fresh_seconds") is not None:
            failures.append(
                {
                    "source": "embeddings",
                    "kind": "embedding_cache_miss",
                    "arm": arm,
                    "fresh_seconds": embed.get("fresh_seconds"),
                    "message": "query-independent text embeddings were recomputed (cache miss)",
                }
            )
    return failures


def select_smoke_query_ids(
    train_qrels: dict[str, dict[str, int]],
    test_qrels: dict[str, dict[str, int]] | None = None,
    seed: int | None = None,
) -> list[str]:
    import random

    excluded = set(test_qrels.keys()) if test_qrels else set()
    pool = [q for q in sorted(train_qrels.keys()) if q not in excluded]
    rng = random.Random(seed if seed is not None else config.SEED)
    rng.shuffle(pool)
    if len(pool) < config.SMOKE_QUERY_COUNT:
        raise RunError(
            f"not enough train queries for the smoke set: {len(pool)} < {config.SMOKE_QUERY_COUNT}"
        )
    return pool[: config.SMOKE_QUERY_COUNT]


def run_benchmark(
    kind: str,
    *,
    device: str = "auto",
    batch_size: int | None = None,
    offline: bool = False,
    compare_partial: bool = False,
) -> Path:
    if kind not in ("smoke", "baselines", "compare"):
        raise RunError(f"unknown run kind {kind!r}")
    batch_size = batch_size or config.EMBED_BATCH_SIZE_DEFAULT
    started = utc_now()
    run_id = new_run_id(kind)
    run_dir = config.RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    print(f"run {run_id} started")

    dataset = data.ensure_dataset(offline=offline)

    if kind == "smoke":
        from ragbench.chunking import title_prefix_tokens

        query_ids = select_smoke_query_ids(dataset.train_qrels, dataset.test_qrels)
        qrels = dataset.train_qrels
    else:
        query_ids = sorted(dataset.test_qrels.keys())
        qrels = dataset.test_qrels
        if kind in ("baselines", "compare") and len(query_ids) != config.SCIFECT_EXPECTED_TEST_QUERIES:
            raise RunError(f"expected {config.SCIFECT_EXPECTED_TEST_QUERIES} test queries, found {len(query_ids)}")

    embedder = Embedder(device=device, batch_size=batch_size, offline=offline)
    chunks, chunk_stats, chunk_seconds, chunk_cache = load_or_build_chunks_cached(dataset.corpus, offline)
    tokenizer = embedder.tokenizer

    arms = list(config.STAGE1_ARMS if kind != "compare" else config.ALL_ARMS)
    generation_payloads: dict[str, dict[str, Any]] = {}
    if kind == "compare":
        generation_payloads = load_generation_payloads(chunks)
        missing = check_generation_coverage(chunks)
        if missing and compare_partial:
            print(
                f"WARNING: compare with --partial; {len(missing)} chunks have no completed generation "
                f"attempt and are excluded. Stage-two arms score against incomplete corpora; "
                "per-arm chunk/doc coverage is recorded in metrics.csv and manifest.json."
            )
        elif missing:
            raise GenerationCoverageError(
                f"compare requires a completed generation attempt for every corpus chunk; "
                f"{len(missing)} chunks are missing or pending. Run `python -m ragbench generate --full` "
                "or retry with `--partial` to score with current coverage."
            )

    ctx = RunContext(
        kind=kind,
        run_id=run_id,
        run_dir=run_dir,
        arms=arms,
        query_ids=query_ids,
        queries=dataset.queries,
        qrels=qrels,
        device=device,
        batch_size=batch_size,
        offline=offline,
        dataset=dataset,
        chunks=chunks,
        chunk_stats=chunk_stats,
        chunk_seconds=chunk_seconds,
        embedder=embedder,
        dense_indexes={},
        bm25_index=None,
        generation_payloads=generation_payloads,
        started_utc=started,
    )

    entries = build_entries(chunks, tokenizer)
    print(f"chunks: {len(chunks)}, entries per stage-1 arm: {len(entries['raw_dense'])}")
    bm25_index, bm25_timing = build_or_load_bm25("bm25", entries["bm25"])
    ctx.bm25_index = bm25_index
    ctx.index_timing["bm25"] = bm25_timing
    for dense_arm in ("raw_dense", "title_dense"):
        if dense_arm not in ctx.arms:
            continue
        idx, timing = build_or_load_dense(embedder, dense_arm, entries[dense_arm], offline)
        ctx.dense_indexes[dense_arm] = idx
        ctx.index_timing[dense_arm] = timing

    if kind == "compare":
        payload_list = list(generation_payloads.values())
        for gen_arm in ("propositions", "questions"):
            gen_entries = generation_entries(payload_list, gen_arm)
            print(f"{gen_arm}: {len(gen_entries)} entries")
            idx, timing = build_or_load_dense(embedder, gen_arm, gen_entries, offline)
            ctx.dense_indexes[gen_arm] = idx
            ctx.index_timing[gen_arm] = timing

    per_query, rankings = evaluate_quality(ctx)
    latency: dict = {}
    if kind != "smoke":
        latency = measure_latency(ctx)

    metrics_rows = assemble_metrics_csv(ctx, per_query, latency, per_arm_coverage(ctx.chunks, ctx.generation_payloads))
    examples = select_examples(per_query, ctx)
    ctx.failures = collect_failures(ctx, chunk_cache)
    ctx.finished_utc = utc_now()
    write_artifacts(ctx, per_query, rankings, metrics_rows, latency, examples)

    with open(config.RUNS_DIR / "latest.json", "w") as fh:
        json.dump({"run_id": run_id, "kind": kind, "completed_utc": utc_now()}, fh)

    print(f"run {run_id} completed: {run_dir}")
    return run_dir


def load_or_build_chunks_cached(corpus, offline: bool = False):
    from ragbench.chunking import load_or_build_chunks

    return load_or_build_chunks(corpus, offline=offline)