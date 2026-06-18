"""The dot plot as an exact weighted multiset.

The SEP dot plot is a frequency table: one dot is one participant projecting one
year-end rate.  Every summary here is exact arithmetic over that multiset —
central tendency, dispersion, quantiles, and a hawkish/dovish skew around an
explicit pivot.  Two deliberate choices keep it exact and honest:

* **Fractions, not floats.**  Rates parse to :class:`fractions.Fraction`
  (``"3.625" -> 29/8``) so the median of an even-sized committee — the mean of
  the two central dots — is an exact rational, and ``mean * n`` round-trips to
  the integer-weighted sum with no drift.
* **SEP rounding is Decimal half-up, not** :func:`round`.  The Fed prints
  one-decimal medians; :func:`printed_median` reproduces that with
  ``ROUND_HALF_UP`` so the cross-check against the published table
  (:func:`fomc.data.FOMCSnapshot.sep_funds_median`) is reproducing the Fed's
  own rule, not Python's banker's rounding.

The headline read of June 2026 falls straight out of these: the **mode** is a
hold (3.625%, 8 dots) but the **median** is one hike higher (3.75%) — a
right-skewed, hawkish-tailed committee.  That's `dot_mode < precise_median`, an
arithmetic fact, not a narrative.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Mapping


def expand_dots(hist: Mapping[str, int]) -> list[Fraction]:
    """Frequency table -> sorted multiset of :class:`Fraction` dots.

    Each rate (parsed exactly from its string key) repeated by its integer
    count.  This is the brute-force oracle every closed form is tested against."""
    out: list[Fraction] = []
    for rate, count in hist.items():
        if count < 0:
            raise ValueError(f"negative dot count for {rate!r}")
        out.extend([Fraction(rate)] * count)
    out.sort()
    return out


def dot_count(hist: Mapping[str, int]) -> int:
    """Number of participants ``n`` = sum of the counts."""
    return sum(hist.values())


def precise_median(hist: Mapping[str, int]) -> Fraction:
    """Exact median of the dot multiset as a :class:`Fraction`.

    Even ``n``: the mean of the two central order statistics (so the June 2026
    median is the un-printed 3.75 = 15/4, sitting between the 9th dot 3.625 and
    the 10th dot 3.875).  Odd ``n``: the single central order statistic.  Kept
    unrounded so the report layer owns display rounding and the printed-median
    integrity story survives."""
    xs = expand_dots(hist)
    n = len(xs)
    if n == 0:
        raise ValueError("empty dot histogram has no median")
    if n % 2:
        return xs[n // 2]
    return (xs[n // 2 - 1] + xs[n // 2]) / 2


def round_half_up(value: Fraction, ndigits: int = 1) -> Decimal:
    """Round a :class:`Fraction` to ``ndigits`` decimals, **half away from zero**.

    Built from a string-exact :class:`Decimal` so it never inherits a binary
    float's ``3.05 -> 3.0499...`` representation.  This is the SEP's publication
    rule; deliberately *not* :func:`round` (which is half-to-even:
    ``round(3.05, 1) == 3.0``, ``round(2.675, 2) == 2.67``)."""
    quantum = Decimal(1).scaleb(-ndigits)            # 0.1 for ndigits=1
    dec = Decimal(value.numerator) / Decimal(value.denominator)
    return dec.quantize(quantum, rounding=ROUND_HALF_UP)


def printed_median(hist: Mapping[str, int], ndigits: int = 1) -> float:
    """The SEP's **printed** one-decimal median (3.8 / 3.6 / 3.4 / 3.1).

    ``round_half_up(precise_median(hist), ndigits)`` as a float.  For a correctly
    transcribed dot plot this equals the published SEP funds median; if any count
    were wrong the unrounded median would not round back to the printed value."""
    return float(round_half_up(precise_median(hist), ndigits))


def dot_mode(hist: Mapping[str, int]) -> float:
    """Modal projection — the most-subscribed rate node.

    June 2026 -> 3.625 (8 dots, a HOLD).  Ties break to the **lowest** rate (a
    documented, deterministic convention).  When the mode is below the median the
    multiset is right-skewed (a hawkish tail)."""
    if not hist:
        raise ValueError("empty dot histogram has no mode")
    best = max(hist.values())
    winners = [Fraction(rate) for rate, count in hist.items() if count == best]
    return float(min(winners))


def dot_range(hist: Mapping[str, int]) -> tuple[float, float, float]:
    """Dispersion as ``(min, max, max - min)`` over participants with a dot.

    June 2026 -> ``(3.375, 4.500, 1.125)`` — the width of disagreement / the
    tail-risk span.  Rates with a zero count don't exist on the plot and are
    ignored."""
    rates = [Fraction(rate) for rate, count in hist.items() if count > 0]
    if not rates:
        raise ValueError("empty dot histogram has no range")
    lo, hi = min(rates), max(rates)
    return (float(lo), float(hi), float(hi - lo))


def dot_quantile(hist: Mapping[str, int], q: float) -> Fraction:
    """Linear-interpolated (type-7) quantile of the dot multiset.

    ``q = 0`` -> min, ``q = 1`` -> max, ``q = 0.5`` agrees exactly with
    :func:`precise_median` (including the even-``n`` interpolated midpoint).
    Linear interpolation is required: a nearest-rank quantile would return 3.625
    instead of 3.75 for the even-sized 2026 plot.  ``q`` outside ``[0, 1]``
    raises :class:`ValueError`."""
    if not 0.0 <= q <= 1.0:
        raise ValueError(f"quantile q must be in [0, 1], got {q}")
    xs = expand_dots(hist)
    n = len(xs)
    if n == 0:
        raise ValueError("empty dot histogram has no quantile")
    if n == 1:
        return xs[0]
    h = (n - 1) * Fraction(str(q))
    lo = int(h)                       # floor (h >= 0)
    if lo >= n - 1:
        return xs[-1]
    frac = h - lo
    return xs[lo] + frac * (xs[lo + 1] - xs[lo])


def vote_split(hist: Mapping[str, int], pivot: float) -> tuple[int, int, int]:
    """Partition the participants into ``(above, hold, below)`` a pivot rate.

    The dot 'order book': how many project a rate above the pivot, exactly at it
    (a hold), and below it.  Exposed so ``above + hold + below == n`` is itself a
    pinnable conservation identity.  The pivot comparison is done in exact
    :class:`Fraction` space, so the 8 dots sitting *exactly* at 3.625 land in
    ``hold`` and never leak into ``above``/``below``."""
    p = Fraction(str(pivot))
    above = hold = below = 0
    for rate, count in hist.items():
        r = Fraction(rate)
        if r > p:
            above += count
        elif r == p:
            hold += count
        else:
            below += count
    return (above, hold, below)


def hawkish_skew(hist: Mapping[str, int], pivot: float) -> float:
    """Directional vote-share skew ``(above - below) / n`` around a pivot.

    Bounded in ``[-1, 1]``.  Hold votes (exactly at the pivot) are excluded from
    the numerator but counted in ``n`` — which is why the June 2026 skew around
    the 3.625 midpoint is ``(9 - 1) / 18 = 0.444``, not ``8 / 10``.  Positive is
    hawkish.  By construction the sign equals ``sign(above - below)``; it tracks
    ``sign(median - pivot)`` but *not* ``sign(mean - pivot)`` (the count measure
    ignores how far the dots sit)."""
    n = dot_count(hist)
    if n == 0:
        raise ValueError("empty dot histogram has no skew")
    above, _hold, below = vote_split(hist, pivot)
    return (above - below) / n


def dot_mean(hist: Mapping[str, int]) -> Fraction:
    """Participant-weighted average dot as an exact :class:`Fraction`.

    ``sum(rate * count) / n``; computed in :class:`Fraction` so ``mean * n``
    round-trips to the integer-weighted sum with no drift."""
    n = dot_count(hist)
    if n == 0:
        raise ValueError("empty dot histogram has no mean")
    total = sum(Fraction(rate) * count for rate, count in hist.items())
    return total / n


def central_tendency(hist: Mapping[str, int]) -> dict[str, Fraction]:
    """Bundle ``median``, ``mode`` and ``mean`` (all exact) for the report layer."""
    return {
        "median": precise_median(hist),
        "mode": Fraction(str(dot_mode(hist))),
        "mean": dot_mean(hist),
    }
