from __future__ import annotations

import argparse
import sys

from ragbench import config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m ragbench",
        description="RAG representation benchmark (SciFact, BGE small embeddings, FAISS, Groq generation).",
    )
    global_options = argparse.ArgumentParser(add_help=False)
    global_options.add_argument(
        "--device",
        choices=["auto", "cpu", "mps"],
        default="auto",
        help="Embedding device. FAISS always uses CPU.",
    )
    global_options.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="Embedding batch size (default %(default)s); reduce on memory errors.",
    )
    global_options.add_argument(
        "--offline",
        action="store_true",
        help="Use only existing downloads, indexes, and cached representations. Never call Groq or other services.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_smoke = subparsers.add_parser("smoke", parents=[global_options], help="Development correctness run on 20 train queries.")
    p_smoke.set_defaults(func=_cmd_smoke)

    p_baselines = subparsers.add_parser("baselines", parents=[global_options], help="Stage-one baselines over all test queries with timing.")
    p_baselines.set_defaults(func=_cmd_baselines)

    p_compare = subparsers.add_parser("compare", parents=[global_options], help="All seven arms with full generation coverage accounting.")
    p_compare.add_argument(
        "--partial",
        action="store_true",
        help="Allow scoring with incomplete generation coverage (missing/pending chunks are excluded, coverage is still reported).",
    )
    p_compare.set_defaults(func=_cmd_compare)

    p_generate = subparsers.add_parser("generate", parents=[global_options], help="Generate propositions/questions via Groq.")
    p_generate.add_argument("--limit-chunks", type=int, default=None, help="Process only the first N chunks in deterministic hash order (pilot).")
    p_generate.add_argument("--full", action="store_true", help="Resume generation across every corpus chunk.")
    p_generate.set_defaults(func=_cmd_generate)

    p_report = subparsers.add_parser("report", help="Regenerate tables, figures, and prose from saved artifacts only.")
    p_report.add_argument("--run", default="latest", help="Run directory name or 'latest'.")
    p_report.set_defaults(func=_cmd_report)

    return parser


def _shared(args: argparse.Namespace) -> dict:
    return {
        "device": args.device,
        "batch_size": args.batch_size or config.EMBED_BATCH_SIZE_DEFAULT,
        "offline": getattr(args, "offline", False),
    }


def _cmd_smoke(args: argparse.Namespace) -> int:
    from ragbench.evalrun import run_benchmark

    run_benchmark("smoke", **_shared(args))
    return 0


def _cmd_baselines(args: argparse.Namespace) -> int:
    from ragbench.evalrun import run_benchmark

    run_benchmark("baselines", **_shared(args))
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    from ragbench.evalrun import run_benchmark

    run_benchmark("compare", **_shared(args), compare_partial=getattr(args, "partial", False))
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    from ragbench.commands import run_generate

    if getattr(args, "full", False) and getattr(args, "limit_chunks", None) is not None:
        raise SystemExit("--full and --limit-chunks are mutually exclusive; use one.")
    limit = None if getattr(args, "full", False) else getattr(args, "limit_chunks", None)
    run_generate(limit, offline=getattr(args, "offline", False), device=args.device, batch_size=args.batch_size)
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    from ragbench.commands import run_report

    run_dir = run_report(args.run)
    print(f"regenerated report artifacts for run: {run_dir}")
    return 0


def main(argv=None) -> int:
    config.configure_local_caches()
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    except Exception as exc:  # noqa: BLE001 - top-level CLI reporting
        from ragbench import generation as genmod

        if isinstance(exc, genmod.GroqCheckpointExit):
            print(f"checkpoint: {exc}", file=sys.stderr)
            return 2
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1