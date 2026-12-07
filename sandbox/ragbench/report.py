from __future__ import annotations

import csv
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text("utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _save_figure(fig, run_dir: Path, stem: str) -> None:
    out_dir = run_dir / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.png", dpi=150, bbox_inches="tight")
    fig.savefig(out_dir / f"{stem}.svg", bbox_inches="tight")
    plt.close(fig)


def write_quality_figure(run_dir: Path) -> None:
    rows = _read_csv(run_dir / "metrics.csv")
    arms = [r.get("arm", "") for r in rows]
    try:
        ndcg = [float(r.get("ndcg@10", "nan")) for r in rows]
    except (TypeError, ValueError):
        return
    if not arms:
        return
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(arms))
    ax.bar(x, ndcg, color="#4a6a8a")
    for i, value in enumerate(ndcg):
        ax.text(i, value + 0.005, f"{value:.4f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(arms, rotation=20, ha="right")
    ax.set_ylabel("nDCG@10")
    ax.set_ylim(0, max(1.0, max(ndcg) * 1.15))
    ax.grid(axis="y", alpha=0.3)
    ax.set_title("Document nDCG@10 by retrieval arm")
    fig.tight_layout()
    _save_figure(fig, run_dir, "quality")


def write_latency_figure(run_dir: Path) -> None:
    rows = _read_csv(run_dir / "metrics.csv")
    arms = [r.get("arm", "") for r in rows if r.get("query_latency_median_ms", "") != ""]
    medians = []
    p95s = []
    for r in rows:
        if r.get("query_latency_median_ms", "") == "":
            continue
        medians.append(float(r.get("query_latency_median_ms", "nan")))
        p95s.append(float(r.get("query_latency_p95_ms", "nan")))
    if not arms:
        return
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(arms))
    ax.bar(x - 0.18, medians, 0.36, label="median", color="#8a6a4a")
    ax.bar(x + 0.18, p95s, 0.36, label="p95", color="#c4a06a")
    for i in range(len(arms)):
        ax.text(i - 0.18, medians[i] + 0.2, f"{medians[i]:.1f}", ha="center", fontsize=7)
        ax.text(i + 0.18, p95s[i] + 0.2, f"{p95s[i]:.1f}", ha="center", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(arms, rotation=20, ha="right")
    ax.set_ylabel("milliseconds")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    ax.set_title("End-to-end query latency per arm (3 serial passes, fixed shuffled order)")
    fig.tight_layout()
    _save_figure(fig, run_dir, "latency")


def write_storage_figure(run_dir: Path) -> None:
    manifest = _read_json(run_dir / "manifest.json")
    storage = manifest.get("storage", {})
    per_arm = storage.get("index", {}).get("per_arm_bytes", {})
    if not isinstance(per_arm, dict) or not per_arm:
        return
    labels: list[str] = []
    values: list[float] = []
    for arm in sorted(per_arm.keys()):
        value = per_arm[arm]
        if isinstance(value, dict):
            continue
        labels.append(arm)
        values.append(float(value))
    if not labels:
        return
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(values))
    ax.bar(x, [v / 1024.0 for v in values], color="#6a8a6a")
    for i, value in enumerate(values):
        ax.text(i, (value / 1024.0) + 1, f"{value / 1024.0:.0f}", ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=20, ha="right")
    ax.set_ylabel("serialized index KiB")
    ax.grid(axis="y", alpha=0.3)
    ax.set_title("Serialized index storage per arm (unique physical bytes shared across fused arms counted once)")
    fig.tight_layout()
    _save_figure(fig, run_dir, "storage")


def write_figures(run_dir: Path) -> None:
    write_quality_figure(run_dir)
    write_latency_figure(run_dir)
    write_storage_figure(run_dir)


def _fmt(value: Any) -> str:
    if value is None or value == "":
        return "—"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if number != number:
        return "—"
    return f"{number:.4f}"


def write_report(run_dir: Path) -> None:
    manifest = _read_json(run_dir / "manifest.json")
    metrics_rows = _read_csv(run_dir / "metrics.csv")
    examples = _read_jsonl(run_dir / "examples.jsonl")
    review_rows = _read_csv(run_dir / "generation_review.csv")
    usage = _read_json(run_dir / "generation_usage.json")

    lines: list[str] = []
    run_id = manifest.get("run_id", "?")
    kind = manifest.get("kind", "?")
    started = manifest.get("started_utc", "?")
    finished = manifest.get("finished_utc", "?")
    lines.append(f"# RAG representation benchmark — run `{run_id}`")
    lines.append("")
    if kind == "smoke":
        lines.append("> **This report is development-only.** It evaluates 20 training queries and is not test-holdout evidence.")
        lines.append("")
    lines.append(f"- Run kind: `{kind}`")
    lines.append(f"- Started / finished (UTC): `{started}` / `{finished}`")
    lines.append(f"- Completion status: {manifest.get('completion_status', '?')}")
    lines.append("")

    cfg = manifest.get("resolved_config", {})
    lines.append("## Task and population")
    lines.append("")
    ds = manifest.get("dataset", {})
    lines.append(f"- Task: {ds.get('task', 'Document retrieval (SciFact / BEIR)')}.")
    lines.append(f"- Corpus: {ds.get('corpus_count')} documents; labels are document-level; short scientific abstracts.")
    pop = manifest.get("evaluation_population", {})
    lines.append(f"- Population: {'train' if pop.get('smoke_development_only') else 'test'} split; {pop.get('n_queries')} evaluation queries.")
    if manifest.get("dataset", {}).get("pretraining_note"):
        lines.append(f"- {manifest['dataset']['pretraining_note']}")
    lines.append("")

    lines.append("## Fixed configuration")
    lines.append("")
    lines.append("| Setting | Value |")
    lines.append("| --- | --- |")
    rows_to_record = [
        ("Embedding model", cfg.get("embedding_model")),
        ("Embedding revision (HF commit)", cfg.get("embedding_revision")),
        ("Embedding dimension", cfg.get("embedding_dim")),
        ("Max model input (tokens)", cfg.get("max_model_input_tokens")),
        ("Query prefix", f"`{cfg.get('query_prefix')}`"),
        ("Chunk size / overlap (tokens)", f"{cfg.get('chunk_size_tokens')} / {cfg.get('chunk_overlap_tokens')}"),
        ("Title budget (tokens)", cfg.get("title_budget_tokens")),
        ("Emb. device / batch", f"{cfg.get('resolved_device')} / {cfg.get('batch_size')}"),
        ("BM25", f"BM25Okapi k1={cfg.get('bm25_k1')}, b={cfg.get('bm25_b')}"),
        ("Fusion", f"RRF k={cfg.get('rrf_k')}, equal weight, top {cfg.get('fusion_keep')} unique documents"),
        ("Generation model", cfg.get("groq_model")),
        ("Evaluation seed / bootstrap", f"{cfg.get('seed')} / {cfg.get('bootstrap_resamples')} resamples"),
        ("Config version", manifest.get("config_version")),
        ("Source version hash", f"`{str(manifest.get('source_version_hash', ''))[:16]}…`"),
    ]
    for name, value in rows_to_record:
        lines.append(f"| {name} | {value} |")
    lines.append("")

    lines.append("## Arm scores")
    lines.append("")
    lines.append("| Arm | nDCG@10 | Recall@5 | Recall@10 | vs title_dense CI | vs hybrid CI |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for row in metrics_rows:
        arm = row.get("arm", "")
        ndcg = _fmt(row.get("ndcg@10"))
        r5 = _fmt(row.get("recall@5"))
        r10 = _fmt(row.get("recall@10"))
        ci_t = "—"
        if row.get("ndcg@10_ci_low_vs_title_dense", "") not in ("", "nan", "0"):
            ci_t = f"[{float(row['ndcg@10_ci_low_vs_title_dense']):.4f}, {float(row['ndcg@10_ci_high_vs_title_dense']):.4f}]"
        ci_h = "—"
        if row.get("ndcg@10_ci_low_vs_hybrid", "") not in ("", "nan", "0"):
            ci_h = f"[{float(row['ndcg@10_ci_low_vs_hybrid']):.4f}, {float(row['ndcg@10_ci_high_vs_hybrid']):.4f}]"
        lines.append(f"| {arm} | {ndcg} | {r5} | {r10} | {ci_t} | {ci_h} |")
    lines.append("")
    lines.append("Bootstrap intervals are 95% percentile intervals from 1,000 paired resamples (seed 42) applied to per-query nDCG@10 differences; they are exploratory and small differences overlapping zero are not decisive.")

    coverage = manifest.get("coverage", {})
    if coverage:
        lines.append("")
        lines.append(f"## Coverage (stage-two generated views: {coverage.get('chunks_with_valid_items', 0)}/{coverage.get('chunks', 0)} chunks with valid items, {coverage.get('docs_with_valid_items', 0)} documents; invalid {coverage.get('chunks_invalid', 0)}, valid-empty {coverage.get('chunks_valid_empty', 0)})")
        lines.append("")
        lines.append("Failed or empty views do not remove documents from other arms. Coverage losses remain visible here and in `metrics.csv`.")
        lines.append("")

    if any(row.get("query_latency_median_ms", "") != "" for row in metrics_rows):
        lines.append("## Latency")
        lines.append("")
        lines.append("| Arm | query median (ms) | query p95 (ms) | search-only median (ms) | search-only p95 (ms) |")
        lines.append("| --- | --- | --- | --- | --- |")
        for row in metrics_rows:
            if row.get("query_latency_median_ms", "") == "":
                continue
            lines.append(
                f"| {row.get('arm')} | {_fmt(row.get('query_latency_median_ms'))} | "
                f"{_fmt(row.get('query_latency_p95_ms'))} | {_fmt(row.get('search_only_median_ms'))} | "
                f"{_fmt(row.get('search_only_p95_ms'))} |"
            )
        lines.append("")
        lines.append("Measured with query-embedding caches disabled, a loaded model and index, 5 warm-up train queries, then 3 serial passes over all test queries in a fixed shuffled order (seed 42). Fusion latency includes all constituent retrievals and one freshly computed query embedding.")

    storage = manifest.get("storage", {})
    lines.append("## Compute and storage")
    lines.append("")
    lines.append(f"- Index storage (unique physical bytes): {storage.get('total_unique_index_bytes')} bytes.")
    lines.append(f"- Per-arm stored index bytes: `{json.dumps(storage.get('index_bytes_reported_per_arm', {}))}`")
    lines.append(f"- Cache bytes (embeddings / generation / chunks, excluding model weights): {storage.get('cache_bytes')} bytes.")
    lines.append(f"- Model download bytes: {storage.get('model_disk_bytes')} bytes (reported separately; excluded from index/cache figures).")
    timings = manifest.get("timings", {})
    lines.append(f"- Embedding model load: {_fmt(timings.get('model_load_seconds'))} s (reported separately).")
    lines.append(f"- Document chunking (fresh): {_fmt(timings.get('chunk_build_seconds'))} s.")
    if usage:
        lines.append("")
        lines.append("### Generation API usage")
        lines.append("")
        lines.append(f"- Requests / logical attempts / transport attempts: {usage.get('requests')} / {usage.get('logical_attempts')} / {usage.get('transport_attempts_total')}.")
        lines.append(f"- Tokens (input / output / reasoning): {usage.get('tokens_input')} / {usage.get('tokens_output')} / {usage.get('tokens_reasoning')}.")
        lines.append(f"- Unknown-usage (timed-out) requests: {usage.get('unknown_usage_requests')}.")
        latency = usage.get("latency_seconds", [])
        if latency:
            import statistics as _s

            lines.append(f"- API latency median / p95: {_s.median(latency):.2f}s / {np.percentile(latency, 95):.2f}s.")
        waits = usage.get("rate_limit_waits", [])
        lines.append(f"- Rate-limit waits: {len(waits)} events, total {sum(waits):.1f}s.")
        lines.append(f"- Cost: {usage.get('cost', 'unknown')}.")
        lines.append("")

    faiss_info = manifest.get("faiss", {})
    lines.append(f"## Search configuration")
    lines.append("")
    lines.append(f"- FAISS version {faiss_info.get('version')}, {faiss_info.get('index_type')}, dimension {faiss_info.get('dim')}, {faiss_info.get('cpu_threads')} CPU threads. Exact search only; no approximation or quantization.")
    from ragbench.config import BM25_NOTE
    lines.append(f"- {BM25_NOTE}")
    lines.append("")

    lines.append("## Selected examples")
    lines.append("")
    if not examples:
        lines.append("No example selections: example extraction applies to non-baseline arms (stage two), which were not evaluated in this run.")
    else:
        lines.append("Examples are selected after scoring by a fixed rule: up to three largest positive and three largest negative per-query nDCG@10 changes against `hybrid` (ties by query ID), plus three shared zero-nDCG failures in query-ID order. Selection does not feed prompt tuning.")
        lines.append("")
        for example in examples:
            kind_ex = example.get("example_type", "")
            lines.append(f"- **{kind_ex}** (`{example.get('arm')}`) query `{example.get('query_id')}`: arm nDCG@10 {example.get('arm_ndcg@10'):.4f} vs hybrid {example.get('hybrid_ndcg@10'):.4f} (Δ {example.get('delta'):.4f}). Text: `{example.get('query_text', '')[:120]}`")
        lines.append("")
        lines.append("Full details, original source chunks, and generated representations are in `examples.jsonl`.")
        lines.append("")

    if review_rows:
        pending = sum(1 for r in review_rows if str(r.get("review_status", "pending")).strip() != "reviewed")
        lines.append("## Semantic review status")
        lines.append("")
        lines.append(f"- Review sample: {len(review_rows)} generated views; **{pending} pending human semantic review**. This report does not claim human validation.")
        lines.append("- Review CSV: `generation_review.csv` (unsupported statements / missing qualifiers / invalid question premises columns are entered by a human reviewer).")
        lines.append("")

    lines.append("## Limitations")
    lines.append("")
    for limitation in [
        "One dataset (SciFact), one embedding model (BGE small), and short scientific abstracts; results do not generalize automatically.",
        "Document-level relevance labels; gold chunk labels are not evaluated here.",
        "Public-data pretraining contamination cannot be ruled out.",
        "Generated propositions and questions are limited to three per chunk, so extraction coverage is itself an experimental choice.",
        "Generated text can drift; quotes validate provenance (exact substring) only, not entailment.",
        "No answer-quality measurement.",
        "Index budgets are unequal across arms (more views mean more retrieval opportunities); this is not a compute-matched comparison.",
        "Temperature 0 does not guarantee identical Groq outputs; cached responses preserve what was actually returned.",
        "Score differences are observations, not proof of a causal mechanism.",
    ]:
        lines.append(f"- {limitation}")
    lines.append("")

    lines.append("## Reproduce")
    lines.append("")
    lines.append("```bash")
    lines.append(f"uv run python -m ragbench {kind}")
    lines.append(f"uv run python -m ragbench report --run {run_id}")
    lines.append("```")
    lines.append("")
    out_path = run_dir / "report.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def regenerate(run_dir: Path) -> None:
    write_figures(run_dir)
    write_report(run_dir)