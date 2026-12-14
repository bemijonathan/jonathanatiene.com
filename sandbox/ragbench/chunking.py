from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from ragbench import config, data
from ragbench.config import canonical_json, sha256_hex


class ChunkingError(RuntimeError):
    pass


@dataclass(frozen=True)
class ChunkRecord:
    chunk_id: str
    doc_id: str
    title: str
    source_text: str
    source_char_start: int
    source_char_end: int
    source_sha256: str
    chunk_config_hash: str


@dataclass
class ChunkStats:
    n_docs: int
    n_chunks: int
    n_empty_abstracts: int
    n_titles_shortened: int
    total_abstract_tokens: int
    total_chunk_tokens: int


def load_tokenizer():
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(config.EMBEDDING_MODEL, use_fast=True)


def title_prefix_tokens(title: str, tokenizer) -> tuple[str, bool]:
    if not title:
        return "", False
    ids = tokenizer.encode(title, add_special_tokens=False)
    if len(ids) <= config.TITLE_BUDGET_TOKENS:
        return title, False
    truncated = tokenizer.decode(
        ids[: config.TITLE_BUDGET_TOKENS], clean_up_tokenization_spaces=False
    )
    return truncated, True


def chunk_corpus(corpus: dict[str, data.CorpusDoc], tokenizer) -> tuple[list[ChunkRecord], ChunkStats]:
    cfg_hash = config.chunk_config_hash()
    chunks: list[ChunkRecord] = []
    n_empty = 0
    n_shortened = 0
    total_abstract_tokens = 0
    total_chunk_tokens = 0

    for doc_id in sorted(corpus.keys()):
        doc = corpus[doc_id]
        text = doc.text
        if not text.strip():
            raise ChunkingError(
                f"empty abstract for document {doc_id}: explicit handling required, not a silent title-only replacement"
            )
        encoding = tokenizer(
            text,
            add_special_tokens=False,
            return_offsets_mapping=True,
            truncation=False,
        )
        ids = encoding["input_ids"]
        offsets = encoding["offset_mapping"]
        total_abstract_tokens += len(ids)
        if len(ids) == 0:
            raise ChunkingError(f"abstract for document {doc_id} tokenizes to zero tokens")

        title_prefix, shortened = title_prefix_tokens(doc.title, tokenizer)
        if shortened:
            n_shortened += 1

        start = 0
        chunk_index = 0
        while start < len(ids):
            end = min(start + config.CHUNK_SIZE_TOKENS, len(ids))
            char_start = offsets[start][0]
            char_end = offsets[end - 1][1]
            source_text = text[char_start:char_end]
            if source_text:
                chunk_id = f"{doc_id}::{chunk_index:04d}"
                token_count = end - start
                total_chunk_tokens += token_count
                chunks.append(
                    ChunkRecord(
                        chunk_id=chunk_id,
                        doc_id=doc_id,
                        title=doc.title[:5000],
                        source_text=source_text,
                        source_char_start=char_start,
                        source_char_end=char_end,
                        source_sha256=sha256_hex(source_text),
                        chunk_config_hash=cfg_hash,
                    )
                )
                chunk_index += 1
            if end >= len(ids):
                break
            start += config.CHUNK_SIZE_TOKENS - config.CHUNK_OVERLAP_TOKENS

    stats = ChunkStats(
        n_docs=len(corpus),
        n_chunks=len(chunks),
        n_empty_abstracts=n_empty,
        n_titles_shortened=n_shortened,
        total_abstract_tokens=total_abstract_tokens,
        total_chunk_tokens=total_chunk_tokens,
    )
    return chunks, stats


def chunks_cache_suffix(corpus_sha256: str) -> str:
    return sha256_hex(
        canonical_json(
            {
                "chunk_config_hash": config.chunk_config_hash(),
                "corpus_sha256": corpus_sha256,
                "schema_version": 1,
            }
        )
    )[:20]


def _corpus_sha256(corpus: dict[str, data.CorpusDoc]) -> str:
    block = []
    for doc_id in sorted(corpus.keys()):
        doc = corpus[doc_id]
        block.append(canonical_json([doc_id, doc.title, doc.text]))
    return sha256_hex("\n".join(block))


def load_or_build_chunks(
    corpus: dict[str, data.CorpusDoc], offline: bool = False
) -> tuple[list[ChunkRecord], ChunkStats, float, dict]:
    tokenizer = load_tokenizer()
    suffix = chunks_cache_suffix(_corpus_sha256(corpus))
    cache_path = config.CHUNK_CACHE_DIR / f"chunks-{suffix}.jsonl"
    meta_path = config.CHUNK_CACHE_DIR / f"chunks-{suffix}.meta.json"
    if cache_path.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text("utf-8"))
        chunks: list[ChunkRecord] = []
        with open(cache_path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                chunks.append(ChunkRecord(**json.loads(line)))
        stats = ChunkStats(**meta["stats"])
        return chunks, stats, 0.0, {"hit": True, "path": str(cache_path), "seconds": meta.get("seconds", None)}

    t0 = time.perf_counter()
    chunks, stats = chunk_corpus(corpus, tokenizer)
    elapsed = time.perf_counter() - t0
    config.CHUNK_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_suffix(".jsonl.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        for chunk in chunks:
            fh.write(json.dumps(asdict(chunk), ensure_ascii=False) + "\n")
    tmp.replace(cache_path)
    meta_tmp = meta_path.with_suffix(".meta.json.tmp")
    meta_tmp.write_text(
        json.dumps(
            {
                "stats": asdict(stats),
                "seconds": elapsed,
                "chunk_config_hash": config.chunk_config_hash(),
                "built_utc": datetime.now(timezone.utc).isoformat(),
            },
            ensure_ascii=True,
            sort_keys=True,
        )
    )
    meta_tmp.replace(meta_path)
    return chunks, stats, elapsed, {"hit": False, "path": str(cache_path), "seconds": elapsed}