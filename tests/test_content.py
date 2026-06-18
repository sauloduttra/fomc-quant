"""content.py: the auto-generated thread/post — format guarantees and that every
number is live from the signals, never hand-typed (I17)."""
from __future__ import annotations

import os

import pytest

from fomc.content import br_thread, en_post, render_all, _hook
from fomc.data import load_snapshot

SNAP = load_snapshot(os.path.join(os.path.dirname(__file__), "..", "data",
                                  "fomc_2026-06-17.json"))
THREAD = br_thread(SNAP)
EN = en_post(SNAP)


# ----- thread shape ---------------------------------------------------------

def test_every_tweet_within_280_chars():
    assert all(len(t) <= 280 for t in THREAD)


def test_hook_is_first():
    assert THREAD[0] == _hook(SNAP)


def test_thread_has_six_posts():
    assert len(THREAD) == 6


def test_thread_and_post_carry_disclaimer():
    assert "não é recomendação de investimento" in THREAD[-1].lower()
    assert "not investment advice" in EN.lower()


# ----- determinism ----------------------------------------------------------

def test_content_is_deterministic():
    assert br_thread(SNAP) == THREAD
    assert en_post(SNAP) == EN
    assert render_all(SNAP) == render_all(SNAP)


# ----- numbers are live from the data (no hand-typed figures) ---------------

def test_thread_numbers_are_sourced():
    blob = "\n".join(THREAD)
    # mode 3,625 (hold) and median 3,750 (hike) — the contrarian hook
    assert "3,625" in blob and "3,750" in blob
    # 2026 dot split 9 / 8 / 1 and the hawkish skew +0,44
    assert "+0,44" in blob
    # the implied +12,5bp and the dropped-guidance word count
    assert "12,5bp" in blob
    assert "114 palavras" in blob


def test_en_post_numbers_are_sourced():
    # English formatting (period decimals): mode/median, skew, Taylor gap
    assert "3.625" in EN and "3.750" in EN
    assert "+0.44" in EN
    assert "BELOW its own Taylor rule" in EN


def test_realized_cpi_labelled_bloomberg():
    blob = "\n".join(THREAD)
    # the desk-observed CPI must be marked as Bloomberg, not presented as FOMC-official
    assert "CPI realizado 4,2% (Bloomberg)" in blob


def test_negativo_label_is_sign_conditional():
    import dataclasses
    assert "NEGATIVO" in "\n".join(br_thread(SNAP))          # CPI 4.2 -> real < 0
    pos = dataclasses.replace(SNAP, context={**SNAP.context, "realized_cpi_yoy": 2.0})
    assert "NEGATIVO" not in "\n".join(br_thread(pos))       # CPI 2.0 -> real > 0
