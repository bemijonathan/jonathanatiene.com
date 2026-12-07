from __future__ import annotations

import pytest

from ragbench.chunking import ChunkingError, chunk_corpus, load_tokenizer, title_prefix_tokens
from ragbench.config import CHUNK_SIZE_TOKENS, TITLE_BUDGET_TOKENS
from ragbench.data import CorpusDoc


@pytest.fixture(scope="session")
def bge_tokenizer():
    return load_tokenizer()


def test_source_offset_round_trips(bge_tokenizer):
    abstract = "This abstract studies the effect of a drug on blood pressure in adults. " * 40
    corpus = {"d1": CorpusDoc("d1", "A real title", abstract)}
    chunks, stats = chunk_corpus(corpus, bge_tokenizer)
    assert len(chunks) >= 1
    assert stats.n_chunks == len(chunks)
    for chunk in chunks:
        assert abstract[chunk.source_char_start : chunk.source_char_end] == chunk.source_text
        assert chunk.source_text
        tokens = len(bge_tokenizer(chunk.source_text, add_special_tokens=False).input_ids)
        assert tokens <= CHUNK_SIZE_TOKENS


def test_overlap_and_nonempty_tail_window(bge_tokenizer):
    abstract = "The quick brown fox jumps over the lazy dog. " * 60
    corpus = {"d2": CorpusDoc("d2", "T", abstract)}
    chunks, stats = chunk_corpus(corpus, bge_tokenizer)
    assert len(chunks) >= 2
    for chunk in chunks:
        assert chunk.source_text
    assert chunks[1].source_char_start < chunks[0].source_char_end


def test_chunking_is_deterministic(bge_tokenizer):
    abstract = "Repeated measurement produces identical windows every time. " * 30
    corpus = {"d3": CorpusDoc("d3", "Title", abstract)}
    first, _ = chunk_corpus(corpus, bge_tokenizer)
    second, _ = chunk_corpus(corpus, bge_tokenizer)
    assert [c.chunk_id for c in first] == [c.chunk_id for c in second]
    assert [c.source_char_start for c in first] == [c.source_char_start for c in second]


def test_empty_abstract_is_error(bge_tokenizer):
    corpus = {"d4": CorpusDoc("d4", "Title", "   ")}
    with pytest.raises(ChunkingError, match="empty abstract"):
        chunk_corpus(corpus, bge_tokenizer)


def test_title_prefix_budget_and_shortening_flag(bge_tokenizer):
    short = title_prefix_tokens("Short title", bge_tokenizer)
    assert short == ("Short title", False)
    long_title = " ".join(f"word{i}" for i in range(500))
    prefix, shortened = title_prefix_tokens(long_title, bge_tokenizer)
    assert shortened is True
    tokens = len(bge_tokenizer(prefix, add_special_tokens=False).input_ids)
    assert tokens <= TITLE_BUDGET_TOKENS


def test_short_titles_are_not_shortened(bge_tokenizer):
    corpus = {"d5": CorpusDoc("d5", "Molecular classification of glioblastoma", "some text here. " * 20)}
    chunks, stats = chunk_corpus(corpus, bge_tokenizer)
    assert stats.n_titles_shortened == 0
    assert all(c.title == "Molecular classification of glioblastoma" for c in chunks)


def test_title_prefixes_match_across_evalrun_and_chunking(bge_tokenizer):
    from ragbench import evalrun
    from ragbench.chunking import title_prefix_tokens as chunk_fn

    title = "A " * 400 + "long title"
    corpus = {"d6": CorpusDoc("d6", title, "Body text with enough tokens. " * 40)}
    chunks, _ = chunk_corpus(corpus, bge_tokenizer)
    entries = evalrun.build_entries(chunks, bge_tokenizer)
    expected, _ = chunk_fn(title, bge_tokenizer)
    preview = entries["title_dense"][0].text
    assert preview.startswith(expected)