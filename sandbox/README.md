# RAG representation experiment

Produce measured results for **What Should We Embed? Rethinking Representation in RAG** using a small local embedding model.

Use **Groq** to generate alternative text representations, **BGE small** to create embeddings locally, and **FAISS** to search those vectors locally.

**Status: implemented.** The CLI, stage-one benchmark, tests, report generator, and resumable Groq stage-two generation are implemented. `smoke` and `baselines` have run; see [Results so far](#results-so-far) for measured numbers and remaining blockers.

Read [SPEC.md](SPEC.md) for the experiment, evaluation rules, and acceptance criteria.

## Give this to OpenCode

```text
Implement sandbox/SPEC.md. Keep implementation and generated artifacts inside sandbox/.
Read the repository's applicable instructions before making changes.

Build the Python CLI and stage-one benchmark first. Use local
BAAI/bge-small-en-v1.5 embeddings, SciFact relevance labels, and exact FAISS
IndexFlatIP search. No web app, hosted embeddings, vector server, or agent framework.

Implement the specified smoke, baselines, generate, compare, and report commands.
Run the meaningful correctness tests and the smoke benchmark. Then run the
full stage-one benchmark and generate its CSV, figures, and Markdown report.
Keep test queries out of corpus preparation and representation generation.

Implement stage two using the Groq API, structured output validation,
source references, and resumable caching. Read GROQ_API_KEY from the environment
and GROQ_MODEL from configuration, defaulting to openai/gpt-oss-20b.
Run the 20-chunk generation pilot if credentials are configured. Report token
usage, rate-limit waits, and the estimate for a full generation run; do not
silently start the full API run. Never print or persist the API key.

Never manufacture benchmark numbers, replace failed generated views with
raw text without disclosure, or select only examples where the new method wins.
Preserve the experiment's fixed settings. Report negative and inconclusive
results honestly. Do not edit or publish the blog article.

Finish with the commands used, checks passed, actual measured results,
artifact paths, and any remaining blockers.
```

## Planned workflow

Prerequisites: Python 3.11 or 3.12 and `uv`. Stage one needs internet for dependency, dataset, and model downloads. BGE embedding inference and FAISS search run locally. Stage two needs a Groq API key and internet access.

From the repository root, after implementation:

```bash
cd sandbox
uv sync
uv run pytest
uv run python -m ragbench smoke
uv run python -m ragbench baselines
uv run python -m ragbench report --run latest
```

The smoke command checks the pipeline with 20 training queries. The baseline command evaluates all 300 test queries against the full corpus. Both use the same four methods:

| Method | Representation |
| --- | --- |
| BM25 | Title and original chunk text |
| Raw dense | Original chunk text |
| Title dense | Title prepended to original chunk text |
| Hybrid | BM25 and title-dense rankings combined |

Stage two adds propositions, synthetic questions, and fusion of the four dense views. Groq generates these texts from the public dataset's titles and chunks. BGE then embeds them locally; FAISS indexes the resulting vectors.

Set your [Groq API key](https://console.groq.com/keys) in your shell environment. Replace the example value locally; do not paste a real key into the spec, source code, or report. The default model supports Groq's strict structured outputs. Model availability still depends on your account.

```bash
export GROQ_API_KEY="your-groq-api-key"
export GROQ_MODEL="openai/gpt-oss-20b"
uv run python -m ragbench generate --limit-chunks 20
```

Inspect the pilot's generated text, failures, token usage, and runtime estimate. When ready to process the full corpus:

```bash
uv run python -m ragbench generate --full
uv run python -m ragbench compare
uv run python -m ragbench report --run latest
```

Generate resumes from cached valid outputs. Groq usage is subject to your account's quotas and billing. The pilot estimates full-run tokens and elapsed time, including rate-limit waits; it must not claim a dollar cost without configured prices. No local text-generation runtime is required.

## Results so far

Verified with `uv run pytest` (72 tests) and live runs:

- `runs/20260922T125158Z-smoke-0e01/` — smoke run (20 train queries, task correctness).
- `runs/20260922T125238Z-baselines-aa44/` — full stage-one evaluation over all 300 test queries (also `runs/latest.json`).

Stage-one nDCG@10 (test holdout, 300 queries):

| Arm | nDCG@10 | Recall@5 | Recall@10 | 95% CI vs raw_dense |
| --- | --- | --- | --- | --- |
| bm25 | 0.6393 | 0.7109 | 0.7607 | — |
| raw_dense | 0.6817 | 0.7443 | 0.8044 | [0.000, 0.000] |
| title_dense | 0.7055 | 0.7482 | 0.8104 | [-0.0427, -0.0048] |
| hybrid | 0.7024 | 0.7667 | 0.8179 | [-0.0207, 0.0107] |

Title prepended to raw chunk text is the only change between `raw_dense` and `title_dense`. The measured result: changing the indexed text matters — prepending a 64-token title shifts nDCG@10 upward versus raw chunks, and the bootstrap interval on the pairwise difference does not include zero ([-0.0427, -0.0048]). Hybrid does not clearly beat title_dense. These are document-retrieval numbers only, not answer quality.

Remaining (stage two) requires a live Groq key: `generate --limit-chunks 20` then `generate --full` and `compare`. None of that has run yet, so the stage-two arms are absent from `metrics.csv`/`rankings.jsonl` and `examples.jsonl` is empty; `generation_usage.json` will only appear once generation runs.

## Where results will appear

Each completed evaluation creates `runs/<run-id>/` with:

- `report.md`: method, measured findings, limitations, and examples.
- `metrics.csv` and `per_query.csv`: aggregate and query-level measurements.
- `rankings.jsonl`: retrieved document IDs and supporting representation IDs.
- `manifest.json`: dataset checksums, settings, model revisions, hardware, and software versions.
- `generation_usage.json`: API token usage, attempts, timings, and rate-limit waits when generation ran.
- `figures/`: retrieval quality, latency, and storage charts as PNG and SVG.
- `examples.jsonl`: wins, regressions, and shared failures selected by a fixed rule.

Generated representations and embeddings live in `cache/`; serialized FAISS indexes live in `indexes/`; original data lives in `data/`. The implementation must ignore these directories, model downloads, `.venv/`, `runs/`, and local `.env` files in a sandbox-local `.gitignore`.

## What the results can support

This is a **document-retrieval experiment on scientific claims and abstracts**. It does not measure factual answer accuracy, clinical usefulness, or recovery of a specific gold passage.

Title enrichment tests an inexpensive metadata addition. It is not a reproduction of LLM-generated contextual retrieval. Keep that distinction in the eventual blog update.

Publish the actual outcome, including a simple baseline winning. Retain the report and manifest so readers can reproduce the comparison.
