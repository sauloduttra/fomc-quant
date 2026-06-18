"""The quant lens: turning SEP levels into decision-grade policy signals.

The dot plot tells you *where* the committee thinks rates go; these functions
tell you what that *means* — how tight policy actually is (the real rate via
Fisher), what a textbook rule would prescribe (Taylor), and how far the median
dot sits from today (the implied path in basis points).  Each is a small piece
of exact arithmetic with the CFA/monetary-economics concept named in its
docstring; everything is in percentage points and nothing mutates a snapshot.

The June 2026 punchline lives in these numbers: the real policy rate is roughly
**zero** against SEP inflation (and negative against realized CPI) despite the
hawkish framing, and the funds rate sits **~3pp below** its own Taylor
benchmark.  "Hawkish" was the communication, not the level.

Concepts used:
  - Fisher equation (real vs nominal rates)        -> fisher_real_rate / naive_real_rate
  - breakeven inflation (Fisher inverse)           -> fisher_breakeven_inflation
  - dual-mandate gaps                              -> inflation_gap / okun_unemployment_gap
  - output gap                                     -> output_gap_proxy
  - neutral real rate r*                           -> neutral_real_rate
  - Taylor-type policy rule and the stance gap     -> taylor_rate / taylor_gap
  - the implied policy path                        -> implied_move_bp / implied_path_bp
"""
from __future__ import annotations

from typing import Sequence


# ---------------------------------------------------------------------------
#  Real interest rates (Fisher)
# ---------------------------------------------------------------------------

def fisher_real_rate(nominal: float, inflation: float) -> float:
    """Ex-ante real rate from the **Fisher equation**, in percentage points.

    ``(1 + i) = (1 + r)(1 + pi)``  ->  ``r = [(1+i/100)/(1+pi/100) - 1]*100``.

    The inflation measure is the caller's choice — feed SEP PCE (3.6), core PCE
    (3.3) or realized CPI (4.2) and read off how tight policy is against each.
    Against PCE the June 2026 policy rate is ~0% real; against realized CPI it is
    *negative* — not a restrictive level."""
    return ((1.0 + nominal / 100.0) / (1.0 + inflation / 100.0) - 1.0) * 100.0


def naive_real_rate(nominal: float, inflation: float) -> float:
    """The additive Fisher approximation ``r ~ i - pi``.

    Exposed deliberately to make the approximation error visible.  It relates to
    the exact rate by the signed cross-term ``naive - fisher == fisher*pi/100``;
    so ``naive >= fisher`` only when the real rate and inflation share a sign —
    when the real rate is negative (realized CPI 4.2), the naive rule actually
    *understates* it."""
    return nominal - inflation


def fisher_breakeven_inflation(nominal: float, real: float) -> float:
    """Inflation implied by a nominal/real pair — the Fisher inverse.

    ``pi = [(1+i/100)/(1+r/100) - 1]*100``.  Same closed form as
    :func:`fisher_real_rate` with the roles of ``pi`` and ``r`` swapped, so the
    two are exact algebraic inverses (round-trip to ~1e-13 absolute)."""
    return ((1.0 + nominal / 100.0) / (1.0 + real / 100.0) - 1.0) * 100.0


# ---------------------------------------------------------------------------
#  Dual-mandate gaps
# ---------------------------------------------------------------------------

def inflation_gap(inflation: float, target: float = 2.0) -> float:
    """Price-stability gap ``pi - pi*`` — projected inflation minus the 2% goal.

    Positive is an overshoot (June 2026 SEP PCE 3.6 -> +1.6)."""
    return inflation - target


def output_gap_proxy(growth: float, longrun_growth: float) -> float:
    """SEP-consistent output gap ``y - y*`` = projected growth minus the
    longer-run (potential) growth median (2.2 - 2.0 = 0.2)."""
    return growth - longrun_growth


def okun_unemployment_gap(unemployment: float, longrun_unemployment: float) -> float:
    """Maximum-employment gap ``u - u*`` — unemployment minus its longer-run
    (NAIRU-proxy) median.  Positive is labour-market slack; the employment-side
    complement to :func:`inflation_gap` (June 2026: 4.3 - 4.2 = +0.1)."""
    return unemployment - longrun_unemployment


# ---------------------------------------------------------------------------
#  Taylor rule
# ---------------------------------------------------------------------------

def neutral_real_rate(longrun_funds: float, target: float = 2.0) -> float:
    """The SEP-revealed neutral real rate ``r*`` = longer-run funds median minus
    the inflation target (3.0625 - 2.0 = 1.0625).

    Derived from the dots (``dotplot.precise_median(dots['LR'])``), never
    hard-coded; it is the intercept of the Taylor rule."""
    return longrun_funds - target


def taylor_rate(inflation: float, neutral_real: float, output_gap: float,
                target: float = 2.0, inflation_weight: float = 1.5,
                output_weight: float = 0.5) -> float:
    """A **Taylor-type rule** for the prescribed nominal policy rate, in pp.

    ``i* = r* + pi + inflation_weight*(pi - target) + output_weight*output_gap``

    The default ``inflation_weight=1.5`` is an *aggressive* response to the
    inflation gap (total slope on inflation = 1 + 1.5 = 2.5); Taylor's original
    1993 rule uses ``0.5`` on the gap (total slope 1.5), so pass
    ``inflation_weight=0.5`` to recover it.  With the default weights (1.5, 0.5)
    and the SEP-implied ``r* = 1.0625``, the June 2026 rule prescribes ~7.2%
    against SEP PCE — well above the actual 3.625.  A benchmark, not a forecast:
    it is sensitive to ``r*`` and the inflation input, so read only a direction
    from a gap that clears that
    specification error."""
    return (neutral_real + inflation
            + inflation_weight * (inflation - target)
            + output_weight * output_gap)


def taylor_gap(actual_rate: float, taylor_prescription: float) -> float:
    """Policy stance vs the rule = ``taylor_prescription - actual_rate``.

    Sign convention: **positive means the Fed is EASIER than the rule** (sits
    below its own prescription).  June 2026: +3.54 against PCE, +2.79 against
    core — rhetorically hawkish, but the *level* is well below Taylor."""
    return taylor_prescription - actual_rate


# ---------------------------------------------------------------------------
#  The implied policy path
# ---------------------------------------------------------------------------

def implied_move_bp(projected_rate: float, current_mid: float) -> float:
    """The desk translation of one dot: ``(year-end median - current mid)*100``
    basis points.

    **Feed the precise dot median, never the printed one** — the printed
    (rounded) median corrupts the path and flips the 2027 move from an exact 0 to
    -2.5bp.  June 2026 precise path: +12.5 / +0.0 / -25.0 bp."""
    return (projected_rate - current_mid) * 100.0


def implied_path_bp(projected_rates: Sequence[float], current_mid: float) -> list[float]:
    """The implied path across horizons — :func:`implied_move_bp` per year.

    The cumulative-from-today curve whose consecutive differences are the
    year-over-year increments."""
    return [implied_move_bp(r, current_mid) for r in projected_rates]
