"""report.py: the signals dict and the deterministic markdown brief."""
from __future__ import annotations

import os

import pytest

from fomc.data import load_snapshot
from fomc.report import render_markdown, signals

SNAP = load_snapshot(os.path.join(os.path.dirname(__file__), "..", "data",
                                  "fomc_2026-06-17.json"))
SIG = signals(SNAP)


# ----- signals: the published numbers all trace here ------------------------

def test_signals_decision_block():
    assert SIG["midpoint"] == 3.625
    assert SIG["width_bp"] == 25.0
    assert SIG["is_hold"] is True
    assert SIG["corridor_ok"] is True
    assert SIG["unanimous"] is True


def test_signals_dotplot_block():
    assert SIG["mode"]["2026"] == 3.625
    assert SIG["median"]["2026"] == 3.75
    assert SIG["printed_median"] == {"2026": 3.8, "2027": 3.6, "2028": 3.4, "LR": 3.1}
    assert SIG["split_2026"] == (9, 8, 1)
    assert SIG["skew_2026"] == pytest.approx(0.4444444444444444)
    assert SIG["range_2026"] == (3.375, 4.5, 1.125)


def test_signals_real_rate_and_taylor():
    assert SIG["real_pce"] == pytest.approx(0.024131, abs=1e-5)
    assert SIG["real_cpi"] == pytest.approx(-0.551823, abs=1e-5)
    assert SIG["neutral_real"] == 1.0625
    assert SIG["taylor_pce"] == pytest.approx(7.1625, rel=1e-12)
    assert SIG["taylor_gap_pce"] == pytest.approx(3.5375, abs=1e-9)


def test_signals_implied_path_precise():
    assert SIG["implied_bp"] == {"2026": 12.5, "2027": 0.0, "2028": -25.0}


def test_signals_statement_block():
    assert SIG["words"] == 114
    assert SIG["base_words"] == 225
    assert SIG["fg_score"] == 0
    assert SIG["fg_removed"] == 8


# ----- render_markdown ------------------------------------------------------

def test_report_is_deterministic():
    assert render_markdown(SNAP) == render_markdown(SNAP)


def test_report_mentions_the_key_reads():
    md = render_markdown(SNAP)
    assert "2026-06-17" in md
    assert "Kevin Warsh" in md
    assert "HOLD" in md
    assert "price stability" in md
    # the contrarian headline: mode hold below median hike
    assert "3.625" in md and "3.750" in md


def test_report_flags_context_as_non_official():
    md = render_markdown(SNAP)
    assert "Bloomberg" in md
    assert "não é recomendação" in md.lower()


def test_negativo_label_is_sign_conditional():
    import dataclasses
    # shipped snapshot: CPI 4.2 > policy rate -> real rate negative -> labelled NEGATIVO
    assert "NEGATIVO" in render_markdown(SNAP)
    # a sub-policy CPI gives a POSITIVE real rate -> must NOT be labelled NEGATIVO
    pos = dataclasses.replace(SNAP, context={**SNAP.context, "realized_cpi_yoy": 2.0})
    md = render_markdown(pos)
    assert "CPI realizado 2.0%" in md
    assert "NEGATIVO" not in md
