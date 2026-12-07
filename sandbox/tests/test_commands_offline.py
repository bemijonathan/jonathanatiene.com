from __future__ import annotations

import os
from types import SimpleNamespace

import pytest

from ragbench import chunking as chunking_mod
from ragbench import commands
from ragbench import data as data_mod
from ragbench import generation as genmod
from ragbench.chunking import ChunkStats
from conftest import FakeTokenizer, make_chunk


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    ns = "test-ns-offline"
    monkeypatch.setenv("GROQ_CACHE_NAMESPACE", ns)
    monkeypatch.setattr(genmod.config, "GENERATION_DIR", tmp_path / "gen")
    monkeypatch.setattr(commands.config, "GENERATION_DIR", tmp_path / "gen")
    monkeypatch.setattr(commands.data, "ensure_dataset", lambda offline=False: SimpleNamespace(corpus={}))
    cache = genmod.GenerationCache(ns)
    return tmp_path, cache


def _fake_chunks():
    chunks = [make_chunk(doc_id=f"d{i}", text=f"source text for document {i}") for i in range(3)]
    stats = ChunkStats(3, 3, 0, 0, 0, 0)
    monkey = SimpleNamespace()
    monkey.chunks = chunks
    monkey.stats = stats
    return chunks, stats


def _register_fake_chunking(monkeypatch, chunks, stats):
    def fake_chunks(corpus, offline=False):
        return chunks, stats, 0.0, {"hit": True}

    monkeypatch.setattr(chunking_mod, "load_or_build_chunks", fake_chunks)
    monkeypatch.setattr(chunking_mod, "load_tokenizer", lambda: FakeTokenizer())


def test_offline_with_full_cache_never_calls_api(isolated, monkeypatch):
    _, cache = isolated
    chunks, stats = _fake_chunks()
    _register_fake_chunking(monkeypatch, chunks, stats)
    for chunk in chunks:
        key = genmod.generation_cache_key(chunk)
        cache.save(
            key,
            {
                "status": "valid",
                "chunk_id": chunk.chunk_id,
                "doc_id": chunk.doc_id,
                "output": {"propositions": [{"text": "p", "support_quote": "source"}], "questions": []},
                "attempts": [],
            },
        )

    def guard(*args, **kwargs):
        raise AssertionError("offline mode must not construct a Groq client")

    monkeypatch.setattr(genmod, "GroqClient", guard)
    summary = commands.run_generate(1, offline=True, device="cpu", batch_size=None)
    assert summary["estimate_remaining_chunks"] == 0


def test_offline_with_missing_chunk_fails_clearly(isolated, monkeypatch):
    _, cache = isolated
    chunks, stats = _fake_chunks()
    _register_fake_chunking(monkeypatch, chunks, stats)
    with pytest.raises(RuntimeError, match="offline"):
        commands.run_generate(1, offline=True, device="cpu", batch_size=None)


def test_generate_without_key_fails_clearly(isolated, monkeypatch):
    _, cache = isolated
    chunks, stats = _fake_chunks()
    _register_fake_chunking(monkeypatch, chunks, stats)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        commands.run_generate(1, offline=False, device="cpu", batch_size=None)


def _no_client(*args, **kwargs):
    raise AssertionError("a Groq client must not be constructed when all requests are cache hits")


def test_cache_hits_do_not_require_api_key(isolated, monkeypatch):
    _, cache = isolated
    chunks, stats = _fake_chunks()
    _register_fake_chunking(monkeypatch, chunks, stats)
    for chunk in chunks:
        key = genmod.generation_cache_key(chunk)
        cache.save(key, {"status": "invalid", "chunk_id": chunk.chunk_id, "doc_id": chunk.doc_id, "attempts": []})
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(genmod, "GroqClient", _no_client)
    summary = commands.run_generate(1, offline=False, device="cpu", batch_size=None)
    assert summary["estimate_remaining_chunks"] == 0


def test_api_key_never_appears_in_summary_or_usage(isolated, monkeypatch, capsys):
    _, cache = isolated
    chunks, stats = _fake_chunks()
    _register_fake_chunking(monkeypatch, chunks, stats)
    monkeypatch.setenv("GROQ_API_KEY", "super-secret-key-abc")
    for chunk in chunks:
        key = genmod.generation_cache_key(chunk)
        cache.save(key, {"status": "valid", "chunk_id": chunk.chunk_id, "doc_id": chunk.doc_id, "output": {"propositions": [], "questions": []}, "attempts": []})
    commands.run_generate(1, offline=True, device="cpu", batch_size=None)
    captured = capsys.readouterr()
    assert "super-secret-key-abc" not in captured.out
    assert "super-secret-key-abc" not in captured.err
    for payload in cache.iter_all():
        assert "super-secret-key-abc" not in repr(payload)