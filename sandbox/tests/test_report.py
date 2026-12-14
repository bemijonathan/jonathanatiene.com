from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from ragbench import report


def _fixture_run(tmp_path: Path) -> Path:
    run_dir = tmp_path / "fixture-run"
    run_dir.mkdir(parents=True)
    (run_dir / "figures").mkdir()
    manifest = {
        "run_id": "fixture-run",
        "kind": "baselines",
        "started_utc": "2026-09-22T00:00:00+00:00",
        "finished_utc": "2026-09-22T01:00:00+00:00",
        "completion_status": "completed",
        "config_version": "test",
        "source_version_hash": "abc123",
        "resolved_config": {
            "embedding_model": "BAAI/bge-small-en-v1.5",
            "embedding_revision": "rev0",
            "embedding_dim": 384,
            "max_model_input_tokens": 512,
            "query_prefix": "Represent this sentence for searching relevant passages: ",
            "chunk_size_tokens": 320,
            "chunk_overlap_tokens": 48,
            "title_budget_tokens": 64,
            "resolved_device": "cpu",
            "batch_size": 32,
            "bm25_k1": 1.5,
            "bm25_b": 0.75,
            "rrf_k": 60,
            "fusion_keep": 100,
            "groq_model": "openai/gpt-oss-20b",
            "seed": 42,
            "bootstrap_resamples": 1000,
        },
        "dataset": {
            "task": "Document retrieval over scientific claims and abstracts (SciFact / BEIR)",
            "corpus_count": 5183,
            "pretraining_note": "public-data contamination cannot be ruled out",
        },
        "evaluation_population": {"smoke_development_only": False, "n_queries": 300},
        "coverage": {"chunks_with_valid_items": 0, "chunks": 5183, "docs_with_valid_items": 0, "chunks_invalid": 0, "chunks_valid_empty": 0},
        "faiss": {"version": "1.8.0", "index_type": "IndexFlatIP", "dim": 384, "cpu_threads": 8},
        "timings": {"model_load_seconds": 4.5, "chunk_build_seconds": 1.2},
        "storage": {
            "index": {
                "per_arm_bytes": {"raw_dense": 1024, "title_dense": 2048, "bm25": 300},
                "total_unique_bytes": 4096,
            },
            "index_bytes_reported_per_arm": {"raw_dense": 1024, "title_dense": 2048, "bm25": 300},
            "total_unique_index_bytes": 4096,
            "cache_bytes": 100000,
            "model_disk_bytes": 5000000,
        },
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest))
    metrics = [
        {"arm": "bm25", "stage": 1, "ndcg@10": 0.5, "recall@5": 0.3, "recall@10": 0.4,
         "ndcg@10_ci_low_vs_title_dense": -0.05, "ndcg@10_ci_high_vs_title_dense": 0.01,
         "ndcg@10_ci_low_vs_hybrid": -0.02, "ndcg@10_ci_high_vs_hybrid": 0.03,
         "query_latency_median_ms": "12.3", "query_latency_p95_ms": "45.6",
         "search_only_median_ms": "3.1", "search_only_p95_ms": "9.9"},
        {"arm": "raw_dense", "stage": 1, "ndcg@10": 0.6, "recall@5": 0.35, "recall@10": 0.45,
         "ndcg@10_ci_low_vs_title_dense": -0.03, "ndcg@10_ci_high_vs_title_dense": 0.02,
         "ndcg@10_ci_low_vs_hybrid": -0.01, "ndcg@10_ci_high_vs_hybrid": 0.01,
         "query_latency_median_ms": "8.0", "query_latency_p95_ms": "20.1",
         "search_only_median_ms": "2.0", "search_only_p95_ms": "4.0"},
        {"arm": "title_dense", "stage": 1, "ndcg@10": 0.62, "recall@5": 0.37, "recall@10": 0.46,
         "ndcg@10_ci_low_vs_title_dense": "0", "ndcg@10_ci_high_vs_title_dense": "0",
         "ndcg@10_ci_low_vs_hybrid": -0.01, "ndcg@10_ci_high_vs_hybrid": 0.01,
         "query_latency_median_ms": "9.0", "query_latency_p95_ms": "22.0",
         "search_only_median_ms": "2.5", "search_only_p95_ms": "5.0"},
        {"arm": "hybrid", "stage": 1, "ndcg@10": 0.63, "recall@5": 0.38, "recall@10": 0.47,
         "ndcg@10_ci_low_vs_title_dense": -0.01, "ndcg@10_ci_high_vs_title_dense": 0.04,
         "ndcg@10_ci_low_vs_hybrid": "0", "ndcg@10_ci_high_vs_hybrid": "0",
         "query_latency_median_ms": "15.0", "query_latency_p95_ms": "50.0",
         "search_only_median_ms": "4.0", "search_only_p95_ms": "9.0"},
    ]
    fields = list(metrics[0].keys())
    with open(run_dir / "metrics.csv", "w", newline="") as fh:
        import csv

        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(metrics)
    with open(run_dir / "per_query.csv", "w") as fh:
        fh.write("query_id,arm,ndcg@10,recall@5,recall@10,n_relevant,best_relevant_rank\nq1,bm25,0.5,0.3,0.4,2,1\n")
    with open(run_dir / "rankings.jsonl", "w") as fh:
        fh.write('{"query_id":"q1","arm":"bm25","results":[]}\n')
    with open(run_dir / "examples.jsonl", "w") as fh:
        fh.write("")
    with open(run_dir / "generation_review.csv", "w", newline="") as fh:
        fh.write(
            "chunk_id,doc_id,title,status,n_propositions,n_questions,propositions_json,questions_json,"
            "source_text,unsupported_statements,missing_qualifiers,invalid_question_premises,semantic_notes,review_status\n"
            "d1::0000,d1,t,valid,1,1,[],[] ,alpha,beta,gamma,notes,pending\n"
        )
    with open(run_dir / "generation_usage.json", "w") as fh:
        json.dump({"requests": 2, "logical_attempts": 2, "transport_attempts_total": 2, "tokens_input": 50,
                   "tokens_output": 60, "tokens_reasoning": 0, "unknown_usage_requests": 0,
                   "latency_seconds": [0.4, 0.6], "rate_limit_waits": [], "cost": "unknown"}, fh)
    return run_dir


def test_report_from_fixtures_without_inference(tmp_path):
    import builtins

    real_import = builtins.__import__

    def guard(name, *args, **kwargs):
        if name in ("torch", "sentence_transformers", "transformers"):
            raise AssertionError(f"report generation must not import {name}")
        if name.split(".")[0] in ("torch", "sentence_transformers", "transformers"):
            raise AssertionError(f"report generation must not import {name}")
        return real_import(name, *args, **kwargs)

    builtins.__import__ = guard
    try:
        run_dir = _fixture_run(tmp_path)
        report.regenerate(run_dir)
    finally:
        builtins.__import__ = real_import

    for stem in ("quality", "latency", "storage"):
        assert (run_dir / "figures" / f"{stem}.png").exists()
        assert (run_dir / "figures" / f"{stem}.svg").exists()
    report_md = run_dir / "report.md"
    assert report_md.exists()
    text = report_md.read_text()
    assert "fixture-run" in text
    assert "Limitations" in text
    assert "pending" in text
    assert "0.6300" in text


def test_report_works_with_empty_examples(tmp_path):
    run_dir = _fixture_run(tmp_path)
    report.write_report(run_dir)
    assert "No example selections" in (run_dir / "report.md").read_text()