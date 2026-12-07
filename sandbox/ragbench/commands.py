from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from ragbench import config, data


def run_generate(
    limit_chunks: int | None,
    *,
    offline: bool,
    device: str,
    batch_size: int | None,
) -> dict[str, Any]:
    from ragbench import chunking, generation, generation as genmod

    dataset = data.ensure_dataset(offline=offline)
    chunks, stats, seconds, chunk_cache = chunking.load_or_build_chunks(dataset.corpus, offline)
    tokenizer = chunking.load_tokenizer()
    cache = genmod.GenerationCache()

    api_key = os.environ.get("GROQ_API_KEY")
    model = config.get_groq_model()
    ordered = genmod.pilot_chunk_order(chunks)
    if limit_chunks is not None:
        targets = ordered[:limit_chunks]
        label = f"pilot ({limit_chunks} chunks)"
    else:
        targets = ordered
        label = "full corpus"

    already_completed = sum(1 for c in targets if genmod.is_completed(cache.load(genmod.generation_cache_key(c))))
    remaining = len(targets) - already_completed
    print(f"generate ({label}): {len(targets)} chunks total, {already_completed} already completed, {remaining} to process")

    client = None
    if remaining > 0:
        if offline:
            raise RuntimeError(
                "offline mode requested but generation is needed for "
                f"{remaining} chunks; offline allows only cached completions"
            )
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set: generation requires Groq credentials. "
                "Set GROQ_API_KEY (and optionally GROQ_MODEL) in the environment."
            )
        client = genmod.GroqClient(api_key, model)

    started = time.perf_counter()
    completed = {"valid": 0, "valid_empty": 0, "invalid": 0}
    pending = 0
    cache_hits = 0
    try:
        for index, chunk in enumerate(targets, 1):
            key = genmod.generation_cache_key(chunk)
            payload = cache.load(key)
            if genmod.is_completed(payload):
                cache_hits += 1
                print(
                    f"[{index}/{len(targets)}] cache hit {chunk.chunk_id} "
                    f"(status={payload.get('status')}, elapsed={time.perf_counter() - started:.0f}s)",
                    flush=True,
                )
                continue
            result = genmod.generate_for_chunk(client, chunk, tokenizer, key)
            if result["status"] == "pending":
                pending += 1
                print(
                    f"[{index}/{len(targets)}] PENDING {chunk.chunk_id} — transport exhausted; "
                    f"will resume on the next run (elapsed={time.perf_counter() - started:.0f}s)",
                    flush=True,
                )
                continue
            cache.save(key, result)
            completed[result["status"]] += 1
            print(
                f"[{index}/{len(targets)}] {result['status']} {chunk.chunk_id} "
                f"({len((result.get('output') or {}).get('propositions', []) or [])}p/"
                f"{len((result.get('output') or {}).get('questions', []) or [])}q, "
                f"elapsed={time.perf_counter() - started:.0f}s)",
                flush=True,
            )
    except genmod.GroqCheckpointExit as exc:
        usage = genmod.aggregate_usage(cache)
        write_usage(cache, usage)
        print(
            f"Rate-limit wait {exc.wait_seconds:.1f}s exceeds the resume threshold; "
            "checkpointed. Completed work is cached; rerun `generate --full` to resume.",
            file=sys.stderr,
        )
        raise

    elapsed = time.perf_counter() - started
    usage = genmod.aggregate_usage(cache)
    write_usage(cache, usage)
    remaining_total = len(chunks) - usage["chunks_completed"]
    summary = genmod.usage_summary(usage, remaining_chunks=remaining_total)
    print("")
    print(f"generate {label}: done in {elapsed:.1f}s")
    print(f"  this run: valid={completed['valid']} valid_empty={completed['valid_empty']} "
          f"invalid={completed['invalid']} pending={pending} cache_hits={cache_hits}")
    print(f"  totals: completed chunks={usage['chunks_completed']} pending in cache={usage['chunks_pending_in_cache']}")
    print(f"  tokens (in/out/reasoning): {usage['tokens_input']}/{usage['tokens_output']}/{usage['tokens_reasoning']}")
    print(f"  api latency median/p95: {_fmt(summary.get('latency_median_s'))} / {_fmt(summary.get('latency_p95_s'))}")
    print(f"  rate-limit waits: {len(usage['rate_limit_waits'])} events, total {sum(usage['rate_limit_waits']):.1f}s")
    print(f"  unknown-usage (timed-out) requests: {usage['unknown_usage_requests']}")
    if remaining_total > 0:
        print("  full-run estimate (remaining):")
        for name, value in summary.items():
            print(f"    {name}: {value}")
    else:
        print("  full-run estimate: complete (no chunks remaining)")
    print("  cost: unknown (no input/output prices configured)")
    return summary


def _fmt(value: Any) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def write_usage(cache, usage: dict[str, Any]) -> None:
    path = config.GENERATION_DIR / "usage.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(usage, indent=2, sort_keys=True))
    tmp.replace(path)


def run_report(run_spec: str) -> Path:
    from ragbench import report

    if run_spec == "latest":
        latest_path = config.RUNS_DIR / "latest.json"
        if not latest_path.exists():
            raise FileNotFoundError(
                "no runs/latest.json pointer; pass an explicit run id, e.g. `report --run <run-id>`"
            )
        run_id = json.loads(latest_path.read_text("utf-8")).get("run_id")
    else:
        run_id = run_spec
    run_dir = config.RUNS_DIR / run_id
    if not run_dir.exists():
        available = sorted(p.name for p in config.RUNS_DIR.iterdir() if p.is_dir()) if config.RUNS_DIR.exists() else []
        raise FileNotFoundError(f"run {run_id!r} not found; available runs: {available}")
    report.regenerate(run_dir)
    return run_dir