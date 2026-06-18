"""statement.py: forward-guidance removal as exact integer text identities (I16)."""
from __future__ import annotations

import os

import pytest

from fomc import statement as st
from fomc.data import load_snapshot

SNAP = load_snapshot(os.path.join(os.path.dirname(__file__), "..", "data",
                                  "fomc_2026-06-17.json"))
JUNE = SNAP.statement
BASE = SNAP.baseline_statement


# ----- phrase_count: case-insensitive, non-overlapping ----------------------

def test_phrase_count_case_insensitive():
    assert st.phrase_count("Price Stability and price stability", "price stability") == 2
    assert st.phrase_count(JUNE, "price stability") == 1


# ----- the forward-guidance lexicon: zero in June, present in baseline ------

def test_every_guidance_phrase_dropped():
    for phrase in st.FORWARD_GUIDANCE:
        assert st.phrase_count(JUNE, phrase) == 0
        assert st.phrase_count(BASE, phrase) == 1       # exactly once each


def test_forward_guidance_score():
    assert st.forward_guidance_score(JUNE) == 0
    assert st.forward_guidance_score(BASE) == len(st.FORWARD_GUIDANCE) == 8


def test_has_forward_guidance():
    assert st.has_forward_guidance(JUNE) is False
    assert st.has_forward_guidance(BASE) is True


def test_guidance_removed_deltas():
    removed = st.guidance_removed(JUNE, BASE)
    assert removed == {p: 1 for p in st.FORWARD_GUIDANCE}
    assert len(removed) == 8


# ----- length compression ---------------------------------------------------

def test_word_counts():
    assert st.word_count(JUNE) == 114
    assert st.word_count(BASE) == 225
    assert st.word_count(JUNE) < st.word_count(BASE)


def test_compression_ratio():
    assert st.compression_ratio(JUNE, BASE) == pytest.approx(1 - 114 / 225)
    assert st.compression_ratio(JUNE, BASE) > 0


def test_compression_ratio_empty_baseline_raises():
    with pytest.raises(ValueError):
        st.compression_ratio(JUNE, "")
