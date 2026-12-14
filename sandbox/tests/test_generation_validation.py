from __future__ import annotations

import json

import pytest

from ragbench import generation as genmod
from ragbench.config import MAX_VIEW_ITEMS
from conftest import FakeTokenizer, make_chunk


@pytest.fixture
def tokenizer():
    return FakeTokenizer(tokens_per_char=1)


def test_validate_rejects_non_object():
    chunk = make_chunk()
    output, errors, rejected = genmod.validate_output(["not", "an", "object"], chunk, FakeTokenizer())
    assert output is None
    assert errors
    assert "not a JSON object" in "; ".join(errors)


def test_validate_rejects_extra_fields(tokenizer):
    chunk = make_chunk()
    raw = {"propositions": [{"text": "a", "support_quote": "alpha"}], "questions": [], "extra": 1}
    output, errors, rejected = genmod.validate_output(raw, chunk, tokenizer)
    assert output is None
    assert any("extra" in e for e in errors)


def test_validate_rejects_too_many_items(tokenizer):
    chunk = make_chunk()
    items = [{"text": f"t{i}", "support_quote": "alpha"} for i in range(MAX_VIEW_ITEMS + 1)]
    output, errors, rejected = genmod.validate_output({"propositions": items, "questions": []}, chunk, tokenizer)
    assert output is None
    assert any("propositions" in e for e in errors)


def test_validate_drops_non_source_quote(tokenizer):
    chunk = make_chunk(text="alpha beta gamma delta")
    raw = {
        "propositions": [{"text": "claim one", "support_quote": "alpha"}],
        "questions": [{"text": "q?", "support_quote": "NOT IN SOURCE"}],
    }
    output, errors, rejected = genmod.validate_output(raw, chunk, tokenizer)
    assert output["propositions"] == [{"text": "claim one", "support_quote": "alpha"}]
    assert output["questions"] == []
    assert any("exact substring" in e for e in errors)


def test_validate_deduplicates_identical_text(tokenizer):
    chunk = make_chunk(text="alpha beta gamma delta")
    raw = {
        "propositions": [
            {"text": "same", "support_quote": "alpha"},
            {"text": "same", "support_quote": "beta"},
            {"text": "other", "support_quote": "gamma"},
        ],
        "questions": [],
    }
    output, errors, rejected = genmod.validate_output(raw, chunk, tokenizer)
    assert [p["text"] for p in output["propositions"]] == ["same", "other"]


def test_validate_rejects_oversized_text():
    tokenizer = FakeTokenizer(tokens_per_char=2)
    chunk = make_chunk(text="alpha beta gamma delta")
    long_text = "y" * 300
    raw = {
        "propositions": [{"text": "ok", "support_quote": "alpha"}, {"text": long_text, "support_quote": "beta"}],
        "questions": [],
    }
    output, errors, rejected = genmod.validate_output(raw, chunk, tokenizer)
    assert output["propositions"] == [{"text": "ok", "support_quote": "alpha"}]
    assert any("tokens >" in r["reason"] for r in rejected)


def test_generation_cache_key_changes_on_prompt_version(monkeypatch):
    chunk = make_chunk()
    before = genmod.generation_cache_key(chunk)
    monkeypatch.setattr(genmod.config, "SYSTEM_PROMPT_VERSION", "9.9.9")
    after = genmod.generation_cache_key(chunk)
    assert before != after


def test_generation_cache_key_changes_on_model(monkeypatch):
    chunk = make_chunk()
    before = genmod.generation_cache_key(chunk)
    monkeypatch.setenv("GROQ_MODEL", "another/model")
    after = genmod.generation_cache_key(chunk)
    assert before != after


def test_generation_cache_key_changes_on_source():
    chunk_a = make_chunk()
    chunk_b = make_chunk(text="completely different source text here")
    assert genmod.generation_cache_key(chunk_a) != genmod.generation_cache_key(chunk_b)


def test_generation_cache_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(genmod.config, "GENERATION_DIR", tmp_path)
    cache = genmod.GenerationCache(namespace="ns1")
    payload = {"status": "valid", "cache_key": "k1"}
    cache.save("k1", payload)
    assert cache.load("k1") == payload
    assert cache.load("missing") is None
    assert genmod.is_completed(cache.load("k1")) is True


def test_chunk_config_hash_changes_with_settings(monkeypatch):
    original = genmod.config.chunk_config_hash()
    monkeypatch.setattr(genmod.config, "CHUNK_SIZE_TOKENS", 256)
    assert genmod.config.chunk_config_hash() != original
    monkeypatch.setattr(genmod.config, "CHUNK_OVERLAP_TOKENS", 24)
    assert genmod.config.chunk_config_hash() != original


def test_coverage_tracks_invalid_and_empty_views():
    from ragbench.evalrun import per_arm_coverage
    from conftest import make_chunk

    chunks = [make_chunk(text=f"source {i} has enough content", doc_id=f"d{i}") for i in range(4)]
    payloads = {
        chunks[0].chunk_id: {"status": "valid", "output": {"propositions": [{"text": "p"}], "questions": []}},
        chunks[1].chunk_id: {"status": "invalid"},
        chunks[2].chunk_id: {"status": "valid_empty", "output": {"propositions": [], "questions": []}},
    }
    coverage = per_arm_coverage(chunks, payloads)
    assert coverage["chunks_completed_attempts"] == 3
    assert coverage["chunks_invalid"] == 1
    assert coverage["chunks_valid_empty"] == 1
    assert coverage["chunks_with_valid_items"] == 1
    assert coverage["chunk_coverage"] == pytest.approx(1 / 4)


def test_generation_entries_preserve_corpus_counts():
    from ragbench.evalrun import generation_entries

    payloads = [
        {"status": "valid", "chunk_id": "d1::0000", "doc_id": "d1", "output": {"propositions": [{"text": "a"}, {"text": "b"}], "questions": [{"text": "q1"}]}},
        {"status": "invalid", "chunk_id": "d2::0000", "doc_id": "d2", "output": None},
        {"status": "valid_empty", "chunk_id": "d3::0000", "doc_id": "d3", "output": {"propositions": [], "questions": []}},
    ]
    entries = generation_entries(payloads, "propositions")
    assert [e.representation_id for e in entries] == ["d1::0000:propositions:00", "d1::0000:propositions:01"]