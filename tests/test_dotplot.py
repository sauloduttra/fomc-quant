"""dotplot.py: algebraic identities over the dot multiset, then golden vectors
from the June 17 2026 SEP."""
from __future__ import annotations

import os
from fractions import Fraction

import pytest

from fomc import dotplot as dp
from fomc.data import load_snapshot

SNAP = load_snapshot(os.path.join(os.path.dirname(__file__), "..", "data",
                                  "fomc_2026-06-17.json"))
DOTS = {h: SNAP.dots_for(h) for h in SNAP.dot_horizons()}
MID = SNAP.current_midpoint                       # 3.625

# Exact precise medians (Fractions) — the golden anchors.
PRECISE = {"2026": Fraction(15, 4), "2027": Fraction(29, 8),
           "2028": Fraction(27, 8), "LR": Fraction(49, 16)}
PRINTED = {"2026": 3.8, "2027": 3.6, "2028": 3.4, "LR": 3.1}


# ----- expand_dots / count: the brute-force oracle --------------------------

def test_expand_dots_is_sorted_multiset():
    xs = dp.expand_dots(DOTS["2026"])
    assert xs == sorted(xs)
    assert len(xs) == dp.dot_count(DOTS["2026"]) == 18
    # one Fraction per participant, repeated by count
    assert xs.count(Fraction("3.625")) == 8


def test_dot_count_per_horizon():
    assert [dp.dot_count(DOTS[h]) for h in ("2026", "2027", "2028", "LR")] == [18, 18, 17, 18]


def test_negative_count_rejected():
    with pytest.raises(ValueError):
        dp.expand_dots({"3.625": -1})


# ----- precise_median == brute force, even/odd parity (I9) ------------------

def test_precise_median_matches_brute_force_all_horizons():
    for h, hist in DOTS.items():
        xs = dp.expand_dots(hist)
        n = len(xs)
        ref = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
        assert dp.precise_median(hist) == ref            # exact Fraction equality


def test_precise_median_golden_fractions():
    for h in DOTS:
        assert dp.precise_median(DOTS[h]) == PRECISE[h]
    # the even-n 2026 median is an interpolated value not on the plot
    assert dp.precise_median(DOTS["2026"]) == Fraction(15, 4) == 3.75


def test_median_differs_from_mode_2026():
    # a lower-middle median bug would silently equal the mode (3.625)
    assert dp.precise_median(DOTS["2026"]) != Fraction(str(dp.dot_mode(DOTS["2026"])))


def test_precise_median_empty_raises():
    with pytest.raises(ValueError):
        dp.precise_median({})


# ----- round_half_up must be Decimal half-up, NOT round() (I8) --------------

def test_round_half_up_is_half_away_from_zero():
    from decimal import Decimal
    assert dp.round_half_up(Fraction("3.05"), 1) == Decimal("3.1")
    assert dp.round_half_up(Fraction("2.675"), 2) == Decimal("2.68")
    assert dp.round_half_up(Fraction("0.5"), 0) == Decimal("1")


def test_python_round_would_disagree():
    # documents WHY the routine cannot be "simplified" back to round()
    assert round(3.05, 1) == 3.0
    assert round(2.675, 2) == 2.67
    assert round(0.5) == 0


# ----- KEYSTONE: printed_median == published SEP funds median (I7) ----------

def test_printed_median_reproduces_sep():
    for h in DOTS:
        assert dp.printed_median(DOTS[h]) == PRINTED[h] == SNAP.sep_funds_median(h)


def test_printed_median_uses_half_up_through_a_tie():
    # the four real medians aren't 0.1 half-ties, so the keystone above can't tell
    # half-up from round(); a single 3.05 dot is a true tie and pins the rule
    # THROUGH printed_median: half-up -> 3.1, Python round() -> 3.0
    assert dp.precise_median({"3.05": 1}) == Fraction(61, 20)
    assert dp.printed_median({"3.05": 1}) == 3.1
    assert round(3.05, 1) == 3.0


# ----- mode / range ---------------------------------------------------------

def test_dot_mode_2026_is_the_hold():
    assert dp.dot_mode(DOTS["2026"]) == 3.625      # 8 dots, the modal HOLD


def test_dot_mode_tie_breaks_to_lowest():
    assert dp.dot_mode({"3.50": 2, "3.75": 2, "4.00": 1}) == 3.50


def test_dot_range_2026_golden():
    assert dp.dot_range(DOTS["2026"]) == (3.375, 4.5, 1.125)


def test_dot_range_ignores_zero_count_bins():
    assert dp.dot_range({"3.50": 0, "3.75": 3, "4.00": 1}) == (3.75, 4.0, 0.25)


# ----- quantile: linear interpolation, endpoints, median (I13) --------------

def test_quantile_endpoints_and_median():
    for h, hist in DOTS.items():
        lo, hi, _ = dp.dot_range(hist)
        assert dp.dot_quantile(hist, 0.0) == Fraction(str(lo))
        assert dp.dot_quantile(hist, 1.0) == Fraction(str(hi))
        assert dp.dot_quantile(hist, 0.5) == dp.precise_median(hist)


def test_quantile_is_linear_not_nearest_rank():
    # nearest-rank would give 3.625 for even-n 2026; linear gives the 3.75 median
    assert dp.dot_quantile(DOTS["2026"], 0.5) == Fraction(15, 4)


def test_quantile_out_of_range_raises():
    for q in (-0.1, 1.5):
        with pytest.raises(ValueError):
            dp.dot_quantile(DOTS["2026"], q)


# ----- partition conservation + skew bounds/sign (I10) ----------------------

def test_vote_split_conserves_n():
    for h, hist in DOTS.items():
        above, hold, below = dp.vote_split(hist, MID)
        assert above + hold + below == dp.dot_count(hist)


def test_vote_split_2026_golden():
    # the 8 dots exactly at 3.625 land in 'hold', never above/below
    assert dp.vote_split(DOTS["2026"], MID) == (9, 8, 1)


def test_hawkish_skew_2026_golden_and_bounded():
    skew = dp.hawkish_skew(DOTS["2026"], MID)
    assert skew == (9 - 1) / 18 == pytest.approx(0.4444444444444444)
    assert -1.0 <= skew <= 1.0


def test_skew_sign_tracks_median_not_mean():
    # sign(skew) == sign(above-below) and sign(median - pivot) at every horizon;
    # the mean-based claim is FALSE for 2027 (skew 0 but mean < pivot)
    for h, hist in DOTS.items():
        skew = dp.hawkish_skew(hist, MID)
        above, _hold, below = dp.vote_split(hist, MID)
        med = dp.precise_median(hist)
        assert _sign(skew) == _sign(above - below)
        assert _sign(skew) == _sign(float(med) - MID)
    # the specific 2027 trap: skew exactly 0, mean strictly below pivot
    assert dp.hawkish_skew(DOTS["2027"], MID) == 0.0
    assert float(dp.dot_mean(DOTS["2027"])) < MID


def test_skew_extremes_and_empty():
    assert dp.hawkish_skew({"4.0": 5}, MID) == 1.0      # all above
    assert dp.hawkish_skew({"3.0": 5}, MID) == -1.0     # all below
    assert dp.hawkish_skew({"3.625": 5}, MID) == 0.0    # all at pivot
    with pytest.raises(ValueError):
        dp.hawkish_skew({}, MID)


# ----- mode < median right-skew triple consistency (I11) --------------------

def test_mode_below_median_right_skew_2026():
    assert dp.dot_mode(DOTS["2026"]) < float(dp.precise_median(DOTS["2026"]))
    assert dp.hawkish_skew(DOTS["2026"], MID) > 0
    assert dp.dot_range(DOTS["2026"])[2] == 1.125 > 0


# ----- mean as exact weighted average + bounds (I12) ------------------------

def test_mean_weighted_average_round_trips():
    for h, hist in DOTS.items():
        n = dp.dot_count(hist)
        mean = dp.dot_mean(hist)
        assert mean * n == sum(Fraction(r) * c for r, c in hist.items())
        lo, hi, _ = dp.dot_range(hist)
        assert Fraction(str(lo)) <= mean <= Fraction(str(hi))


def test_central_tendency_bundle():
    ct = dp.central_tendency(DOTS["2026"])
    assert ct["median"] == Fraction(15, 4)
    assert ct["mode"] == Fraction("3.625")
    assert ct["mean"] == dp.dot_mean(DOTS["2026"])


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)
