"""metrics.py: Fisher / Taylor / implied-path identities, then golden vectors.

Tolerance policy (from the adversarial spec review): exact `==` only for
binary-exact dyadic results (midpoints, the implied path); `pytest.approx` with
an absolute floor for anything that suffers float cancellation (the Fisher
cross-term, taylor_gap) — a pure relative tolerance is provably too tight there.
"""
from __future__ import annotations

from fractions import Fraction

import pytest

from fomc import dotplot as dp
from fomc import metrics as m

MID = 3.625
LR_MEDIAN = 3.0625        # float(precise_median(dots['LR']))


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)


# ----- Fisher: zero, sign, round-trip (I1, I3) ------------------------------

def test_fisher_zero_when_nominal_equals_inflation():
    for x in (0.0, 2.0, 3.625, 4.2, -1.0):
        assert m.fisher_real_rate(x, x) == 0.0       # exact IEEE self-division


def test_fisher_sign_matches_nominal_minus_inflation():
    for n, pi in [(3.625, 3.6), (3.625, 4.2), (2.0, 5.0)]:
        assert (m.fisher_real_rate(n, pi) > 0) == (n > pi)


def test_fisher_breakeven_round_trip():
    # combined tolerance: pure relative blows up near zero, so floor with abs
    for n, pi in [(3.625, 3.6), (3.625, 3.3), (3.625, 4.2), (0.0, 0.0), (5.0, -2.0)]:
        r = m.fisher_real_rate(n, pi)
        assert m.fisher_breakeven_inflation(n, r) == pytest.approx(pi, rel=1e-12, abs=1e-9)
    for n, r in [(3.625, 0.0241), (3.625, 0.3146), (3.625, -0.5518)]:
        pi = m.fisher_breakeven_inflation(n, r)
        assert m.fisher_real_rate(n, pi) == pytest.approx(r, rel=1e-12, abs=1e-9)


# ----- Fisher cross-term & the CORRECTED directional bound (I2) -------------

def test_fisher_naive_signed_cross_term():
    # naive - fisher == fisher*pi/100 EXACTLY (abs floor for the cancellation)
    for n, pi in [(3.625, 3.6), (3.625, 3.3), (3.625, 4.2), (2.0, 2.0), (1.0, 5.0)]:
        f = m.fisher_real_rate(n, pi)
        naive = m.naive_real_rate(n, pi)
        assert (naive - f) == pytest.approx(f * pi / 100.0, abs=1e-12)


def test_fisher_naive_directional_bound_not_universal():
    # the universal "fisher <= naive" is FALSE; the sign of (naive-fisher)
    # equals the sign of fisher*pi
    for n, pi in [(3.625, 3.6), (3.625, 3.3), (3.625, 4.2), (2.0, 2.0), (1.0, 5.0)]:
        f = m.fisher_real_rate(n, pi)
        naive = m.naive_real_rate(n, pi)
        assert _sign(naive - f) == _sign(f * pi)
    # positive-real cases: fisher <= naive
    assert m.fisher_real_rate(3.625, 3.6) <= m.naive_real_rate(3.625, 3.6)
    # negative-real case (realized CPI 4.2): fisher > naive — refutes the blanket claim
    assert m.fisher_real_rate(3.625, 4.2) > m.naive_real_rate(3.625, 4.2)
    assert m.fisher_real_rate(1.0, 5.0) > m.naive_real_rate(1.0, 5.0)


def test_fisher_golden_values():
    assert m.fisher_real_rate(MID, 3.6) == pytest.approx(0.024131, abs=1e-5)
    assert m.fisher_real_rate(MID, 3.3) == pytest.approx(0.314618, abs=1e-5)
    assert m.fisher_real_rate(MID, 4.2) == pytest.approx(-0.551823, abs=1e-5)
    assert m.naive_real_rate(MID, 3.6) == pytest.approx(0.025)
    assert m.naive_real_rate(MID, 4.2) == pytest.approx(-0.575)


# ----- dual-mandate gaps ----------------------------------------------------

def test_inflation_gap():
    assert m.inflation_gap(3.6, 2.0) == pytest.approx(1.6)
    assert m.inflation_gap(2.0, 2.0) == 0.0
    assert m.inflation_gap(3.6) == pytest.approx(1.6)     # default target=2.0 (the 2% goal)


def test_output_gap_proxy_float_trap():
    # 2.2 - 2.0 prints 0.20000000000000018 — never use bare ==
    assert m.output_gap_proxy(2.2, 2.0) == pytest.approx(0.2)


def test_okun_unemployment_gap():
    assert m.okun_unemployment_gap(4.3, 4.2) == pytest.approx(0.1)


# ----- neutral real rate is DERIVED, not magic (I4) -------------------------

def test_neutral_real_rate_from_longrun_dot():
    assert m.neutral_real_rate(LR_MEDIAN, 2.0) == 1.0625
    assert m.neutral_real_rate(LR_MEDIAN) == 1.0625       # default target=2.0 pinned
    # perturbing the LR multiset must move r* (proves it isn't hardcoded)
    perturbed = {"3.000": 6, "3.125": 2, "3.875": 2, "2.875": 2, "3.250": 1,
                 "3.375": 2, "3.500": 1, "3.625": 1, "3.750": 1}
    shifted = float(dp.precise_median(perturbed))
    assert m.neutral_real_rate(shifted, 2.0) != 1.0625


# ----- Taylor: decomposition, slope, gap (I4, I5) ---------------------------

def test_taylor_zero_weight_collapses_to_neutral_plus_inflation():
    assert m.taylor_rate(3.6, 1.0625, 0.2, 2.0, 0.0, 0.0) == pytest.approx(1.0625 + 3.6)


def test_taylor_additive_decomposition():
    assert m.taylor_rate(3.6, 1.0625, 0.2) == pytest.approx(
        1.0625 + 3.6 + 1.5 * (3.6 - 2.0) + 0.5 * 0.2, rel=1e-12)


def test_taylor_slopes():
    # exact slope 1+inflation_weight = 2.5 per pp of inflation; 0.5 per pp of gap
    assert (m.taylor_rate(3.6, 1.0625, 0.2) - m.taylor_rate(3.3, 1.0625, 0.2)) \
        == pytest.approx(2.5 * 0.3, rel=1e-12)
    assert (m.taylor_rate(3.6, 1.0625, 1.2) - m.taylor_rate(3.6, 1.0625, 0.2)) \
        == pytest.approx(0.5 * 1.0, rel=1e-12)


def test_taylor_golden_and_gap():
    assert m.taylor_rate(3.6, 1.0625, 0.2) == pytest.approx(7.1625, rel=1e-12)
    assert m.taylor_rate(3.3, 1.0625, 0.2) == pytest.approx(6.4125, rel=1e-12)
    # taylor_gap is float-inexact (7.1625-3.625 = 3.5374999...96) — isclose, not ==
    assert m.taylor_gap(MID, 7.1625) == pytest.approx(3.5375, abs=1e-9)
    assert m.taylor_gap(MID, 6.4125) == pytest.approx(2.7875, abs=1e-9)
    assert m.taylor_gap(MID, 7.1625) == 7.1625 - MID      # tautology holds exactly


# ----- implied path uses the PRECISE median (I6) ----------------------------

def test_implied_move_zero_at_current_rate():
    assert m.implied_move_bp(MID, MID) == 0.0


def test_implied_path_precise_golden():
    medians = [float(dp.precise_median({"3.375": 1, "3.625": 8, "3.875": 3, "4.125": 5, "4.500": 1})),
               float(dp.precise_median({"2.875": 1, "3.125": 4, "3.375": 3, "3.625": 2, "3.875": 5, "4.125": 2, "4.500": 1})),
               float(dp.precise_median({"2.875": 1, "3.125": 6, "3.375": 2, "3.625": 5, "3.875": 3}))]
    assert m.implied_path_bp(medians, MID) == [12.5, 0.0, -25.0]    # exact (dyadic)


def test_printed_median_corrupts_the_path():
    # feeding the printed (rounded) median flips the 2027 move off its exact zero
    assert m.implied_move_bp(3.6, MID) != 0.0
    assert m.implied_move_bp(3.6, MID) == pytest.approx(-2.5)
