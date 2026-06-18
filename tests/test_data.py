"""data.py: snapshot loading, the decision/vote model and structural invariants."""
from __future__ import annotations

import dataclasses
import os

import pytest

from fomc.data import Decision, Vote, load_snapshot

SNAP = load_snapshot(os.path.join(os.path.dirname(__file__), "..", "data",
                                  "fomc_2026-06-17.json"))


# ----- loading --------------------------------------------------------------

def test_snapshot_header_fields():
    assert SNAP.meeting_date == "2026-06-17"
    assert SNAP.chair == "Kevin Warsh"
    assert SNAP.inflation_target == 2.0
    assert SNAP.horizons == ("2026", "2027", "2028")
    assert SNAP.longrun_key == "LR"
    assert SNAP.dot_horizons() == ("2026", "2027", "2028", "LR")


def test_statement_texts_loaded():
    assert "deliver price stability" in SNAP.statement
    assert "forward" not in SNAP.statement.lower()  # the June text dropped guidance
    assert "prepared to adjust" in SNAP.baseline_statement


def test_dot_counts_are_ints():
    for hist in SNAP.dots.values():
        assert all(isinstance(c, int) for c in hist.values())


# ----- Decision: exact midpoint / width / change / hold (I14) ---------------

def test_decision_midpoint_width_change_exact():
    d = SNAP.decision
    assert d.midpoint == 3.625            # binary-exact multiple of 0.125
    assert d.width_bp == 25.0
    assert d.change_bp == 0.0
    assert d.is_hold is True


def test_decision_change_nonzero_when_range_moves():
    hike = dataclasses.replace(SNAP.decision, target_lo=3.75, target_hi=4.00)
    assert hike.change_bp == 25.0
    assert hike.is_hold is False


# ----- corridor consistency (I15) -------------------------------------------

def test_corridor_consistent_for_real_decision():
    assert SNAP.decision.corridor_is_consistent() is True


def test_corridor_inconsistent_when_iorb_above_ceiling():
    broke = dataclasses.replace(SNAP.decision, iorb=3.80)   # above the 3.75 ceiling
    assert broke.corridor_is_consistent() is False


def test_corridor_inconsistent_when_iorb_below_floor():
    broke = dataclasses.replace(SNAP.decision, iorb=3.45)   # below the 3.50 floor
    assert broke.corridor_is_consistent() is False


def test_corridor_inconsistent_when_floor_unpinned():
    # ON RRP no longer equal to target_lo (still inside the ordering) -> floor pin
    broke = dataclasses.replace(SNAP.decision, on_rrp=3.55)
    assert broke.corridor_is_consistent() is False


def test_corridor_inconsistent_when_floor_below_range():
    broke = dataclasses.replace(SNAP.decision, on_rrp=3.40)
    assert broke.corridor_is_consistent() is False


def test_corridor_inconsistent_when_srf_unpinned():
    broke = dataclasses.replace(SNAP.decision, standing_repo=3.90)   # SRF != ceiling
    assert broke.corridor_is_consistent() is False


def test_iorb_sits_inside_the_range():
    d = SNAP.decision
    # 15bp above the floor, 10bp below the ceiling
    assert round((d.iorb - d.target_lo) * 100, 6) == 15.0
    assert round((d.target_hi - d.iorb) * 100, 6) == 10.0


# ----- Vote -----------------------------------------------------------------

def test_vote_unanimous():
    assert SNAP.vote == Vote(for_=12, against=0, dissents=())
    assert SNAP.vote.total == 12
    assert SNAP.vote.is_unanimous is True


def test_vote_not_unanimous_with_dissent():
    assert Vote(for_=11, against=1).is_unanimous is False
    assert Vote(for_=12, against=0, dissents=("Someone",)).is_unanimous is False


# ----- SEP medians ----------------------------------------------------------

def test_sep_funds_printed_medians():
    assert SNAP.sep_funds_median("2026") == 3.8
    assert SNAP.sep_funds_median("2027") == 3.6
    assert SNAP.sep_funds_median("2028") == 3.4
    assert SNAP.sep_funds_median("LR") == 3.1


def test_sep_macro_medians():
    assert SNAP.sep.gdp == {"2026": 2.2, "2027": 2.3, "2028": 2.2, "LR": 2.0}
    assert SNAP.sep.unemployment["LR"] == 4.2
    assert SNAP.sep.pce["2026"] == 3.6
    assert SNAP.sep.core_pce["2026"] == 3.3
