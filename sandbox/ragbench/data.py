from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import httpx

from ragbench import config
from ragbench.config import canonical_json, sha256_hex


class DataError(RuntimeError):
    pass


@dataclass(frozen=True)
class CorpusDoc:
    doc_id: str
    title: str
    text: str


@dataclass
class DatasetInfo:
    archive_sha256: str
    file_sha256: dict[str, str]
    download_date_utc: str
    corpus_count: int
    expected_corpus_count: int
    test_query_count: int
    expected_test_query_count: int
    train_query_count: int
    license: str
    license_source: str


@dataclass
class SciFactData:
    corpus: dict[str, CorpusDoc]
    queries: dict[str, str]
    train_qrels: dict[str, dict[str, int]]
    test_qrels: dict[str, dict[str, int]]
    dataset: DatasetInfo


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _safe_member_suffix(member: str) -> str | None:
    if member == "":
        return None
    normalized = member.replace("\\", "/")
    parts = normalized.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return None
    alt = "/".join(parts[1:]) if parts[0] != "" else "/".join(parts[1:])
    for required in config.SCIFECT_REQUIRED_MEMBERS:
        if normalized == required or normalized.endswith("/" + required):
            return required
    if normalized.endswith(".md"):
        return None
    return None


def download_archive() -> Path:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    target = config.SCIFECT_ZIP
    if target.exists():
        return target
    tmp = config.DATA_DIR / "scifact.zip.tmp"
    print(f"Downloading SciFact archive from {config.SCIFECT_URL}")
    with httpx.stream(
        "GET", config.SCIFECT_URL, follow_redirects=True, timeout=120.0
    ) as resp:
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))
        seen = 0
        with open(tmp, "wb") as fh:
            for chunk in resp.iter_bytes(1 << 20):
                fh.write(chunk)
                seen += len(chunk)
                if total:
                    print(f"\r  {seen / 1e6:.1f} / {total / 1e6:.1f} MB", end="", flush=True)
        print()
    tmp.replace(target)
    return target


def extract_archive(zip_path: Path) -> dict[str, Path]:
    config.SCIFECT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Path] = {}
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            name = info.filename
            if name.endswith("/"):
                continue
            suffix = _safe_member_suffix(name)
            if suffix is None:
                continue
            if info.file_size > 1 << 30:
                raise DataError(f"member too large: {name}")
            data = zf.read(info)
            out = config.SCIFECT_DIR / suffix
            out.parent.mkdir(parents=True, exist_ok=True)
            with open(out, "wb") as fh:
                fh.write(data)
            manifest[suffix] = out
    for required in config.SCIFECT_REQUIRED_MEMBERS:
        if required not in manifest:
            raise DataError(f"archive missing required member: {required}")
    return manifest


def load_corpus(path: Path) -> dict[str, CorpusDoc]:
    corpus: dict[str, CorpusDoc] = {}
    with open(path, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise DataError(f"corpus line {lineno}: invalid JSON: {exc}") from exc
            doc_id = obj.get("_id") or obj.get("id") or obj.get("doc_id")
            if doc_id in corpus:
                raise DataError(f"duplicate corpus id: {doc_id}")
            if not isinstance(doc_id, str) or not doc_id:
                raise DataError(f"corpus line {lineno}: missing id")
            corpus[doc_id] = CorpusDoc(
                doc_id=doc_id,
                title=obj.get("title") or "",
                text=obj.get("text") or obj.get("abstract") or "",
            )
    return corpus


def load_queries(path: Path) -> dict[str, str]:
    queries: dict[str, str] = {}
    with open(path, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise DataError(f"queries line {lineno}: invalid JSON: {exc}") from exc
            query_id = obj.get("_id") or obj.get("id") or obj.get("query_id")
            if query_id in queries:
                raise DataError(f"duplicate query id: {query_id}")
            if not isinstance(query_id, str) or not query_id:
                raise DataError(f"queries line {lineno}: missing id")
            queries[query_id] = obj.get("text") or ""
    return queries


def load_qrels(path: Path) -> dict[str, dict[str, int]]:
    qrels: dict[str, dict[str, int]] = {}
    with open(path, "r", encoding="utf-8") as fh:
        reader = csv.reader(fh, delimiter="\t")
        header = next(reader, None)
        if header is None:
            raise DataError(f"empty qrels file: {path}")
        columns = [h.strip().lower() for h in header]
        # BEIR/TREC-ready format: query <tab> doc <tab> score.
        fields = {"query": 0, "doc": 1, "score": 2}
        for lineno, row in enumerate(reader, 2):
            row = [cell.strip() for cell in row]
            if not any(row):
                continue
            if len(row) < 3:
                raise DataError(f"qrels line {lineno}: expected 3 columns, got {len(row)}")
            query_id, score_text, doc_id = row[fields["query"]], row[fields["score"]], row[fields["doc"]]
            try:
                score = int(score_text)
            except ValueError as exc:
                raise DataError(f"qrels line {lineno}: non-integer score {score_text!r}") from exc
            qrels.setdefault(query_id, {})
            if doc_id in qrels[query_id]:
                raise DataError(f"duplicate judgment row {query_id}/{doc_id}")
            qrels[query_id][doc_id] = score
    return qrels


def validate_eval_qrels(
    qrels: dict[str, dict[str, int]],
    corpus: dict[str, CorpusDoc],
    queries: dict[str, str],
    expected_query_count: int | None,
    split_label: str,
) -> list[str]:
    eval_ids = sorted(qrels.keys())
    if expected_query_count is not None and len(eval_ids) != expected_query_count:
        raise DataError(
            f"{split_label}: expected {expected_query_count} evaluation queries, found {len(eval_ids)}"
        )
    for query_id in eval_ids:
        positives = {d: r for d, r in qrels[query_id].items() if r > 0}
        if not positives:
            raise DataError(f"{split_label}: query {query_id} has no positive judgments")
        for doc_id in qrels[query_id]:
            if doc_id not in corpus:
                raise DataError(f"{split_label}: {query_id} has dangling doc id {doc_id!r}")
        if query_id not in queries:
            raise DataError(f"{split_label}: query {query_id} missing from queries.jsonl")
        if not queries[query_id].strip():
            raise DataError(f"{split_label}: query {query_id} has empty text")
    return eval_ids


def smoke_query_ids(train_qrels: dict[str, dict[str, int]]) -> list[str]:
    import random

    ids = sorted(train_qrels.keys())
    rng = random.Random(config.SEED)
    rng.shuffle(ids)
    if len(ids) < config.SMOKE_QUERY_COUNT:
        raise DataError(
            f"not enough train queries for smoke set: {len(ids)} < {config.SMOKE_QUERY_COUNT}"
        )
    return ids[: config.SMOKE_QUERY_COUNT]


def ensure_dataset(offline: bool = False) -> SciFactData:
    download_date = datetime.now(timezone.utc).isoformat()
    zip_path = config.SCIFECT_ZIP
    if offline:
        if not zip_path.exists():
            raise DataError("offline mode requires an existing SciFact archive")
    else:
        zip_path = download_archive()
    archive_sha = sha256_file(zip_path)
    if not all((config.SCIFECT_DIR / m).exists() for m in config.SCIFECT_REQUIRED_MEMBERS):
        extract_archive(zip_path)

    file_sha: dict[str, str] = {}
    files: dict[str, Path] = {}
    for member in config.SCIFECT_REQUIRED_MEMBERS:
        path = config.SCIFECT_DIR / member
        files[member] = path
        file_sha[member] = sha256_file(path)

    corpus = load_corpus(files["corpus.jsonl"])
    queries = load_queries(files["queries.jsonl"])
    train_qrels = load_qrels(files["qrels/train.tsv"])
    test_qrels = load_qrels(files["qrels/test.tsv"])

    if len(corpus) != config.SCIFECT_EXPECTED_CORPUS:
        raise DataError(
            f"corpus count {len(corpus)} != expected {config.SCIFECT_EXPECTED_CORPUS}"
        )
    validate_eval_qrels(
        train_qrels, corpus, queries, None, "train"
    )
    validate_eval_qrels(
        test_qrels, corpus, queries, config.SCIFECT_EXPECTED_TEST_QUERIES, "test"
    )

    dataset = DatasetInfo(
        archive_sha256=archive_sha,
        file_sha256=file_sha,
        download_date_utc=download_date,
        corpus_count=len(corpus),
        expected_corpus_count=config.SCIFECT_EXPECTED_CORPUS,
        test_query_count=len(test_qrels),
        expected_test_query_count=config.SCIFECT_EXPECTED_TEST_QUERIES,
        train_query_count=len(train_qrels),
        license=config.SCIFECT_LICENSE,
        license_source=config.SCIFECT_LICENSE_SOURCE,
    )
    return SciFactData(
        corpus=corpus,
        queries=queries,
        train_qrels=train_qrels,
        test_qrels=test_qrels,
        dataset=dataset,
    )