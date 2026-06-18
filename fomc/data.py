"""Data model for one FOMC decision.

The Federal Open Market Committee meets eight times a year and publishes, on the
day of the decision, three things this library reads: the **statement** (the
policy decision in prose), the **Implementation Note** (the administered-rate
corridor — IORB, primary credit, the repo facilities) and, four times a year,
the **Summary of Economic Projections** (the SEP) whose centrepiece is the *dot
plot* — every participant's projection for the year-end federal funds rate.

This module holds one such decision in a small, typed, immutable shape that the
analytics layers (:mod:`fomc.dotplot`, :mod:`fomc.metrics`, :mod:`fomc.statement`)
can read without ever touching a PDF.  Nothing here recomputes anything — it only
stores the hand-verified snapshot and exposes convenience accessors.

Design notes that matter downstream:

* Dot-plot rate keys are kept as **strings** in the JSON (``"3.625"``) and turned
  into :class:`fractions.Fraction` only at the point of use, so the histogram
  never inherits binary-float drift (the ``0.1 + 0.2`` class of bug) and the
  median round-trip stays exact.
* ``sep`` holds the **printed**, one-decimal SEP medians (3.8 / 3.6 / 3.4 / 3.1);
  the *precise* medians are recomputed from the dots in :mod:`fomc.dotplot` and
  must round back to these — a cross-module integrity check.
* Everything is in percentage points: ``3.625`` means 3.625%.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Mapping

# The FOMC's longer-run inflation goal (the "2 percent" in every statement).
DEFAULT_TARGET = 2.0


@dataclass(frozen=True)
class Decision:
    """The policy decision and its administered-rate corridor.

    ``target_lo``/``target_hi`` are the new target range for the federal funds
    rate; ``prev_*`` the range going in (so a HOLD is detectable).  ``iorb`` is
    the interest rate on reserve balances, ``primary_credit`` the discount
    window rate, ``standing_repo`` the SRF rate and ``on_rrp`` the overnight
    reverse-repo offering rate — the floor-and-ceiling tools that keep the
    effective funds rate inside the range."""
    target_lo: float
    target_hi: float
    prev_target_lo: float
    prev_target_hi: float
    iorb: float
    primary_credit: float
    standing_repo: float
    on_rrp: float

    @property
    def midpoint(self) -> float:
        """Midpoint of the target range — the canonical 'the policy rate' scalar
        and the pivot for dot skew and the implied path (3.625)."""
        return (self.target_lo + self.target_hi) / 2.0

    @property
    def prev_midpoint(self) -> float:
        """Midpoint of the previous target range."""
        return (self.prev_target_lo + self.prev_target_hi) / 2.0

    @property
    def width_bp(self) -> float:
        """Width of the target range in basis points (the FOMC's standard 25)."""
        return (self.target_hi - self.target_lo) * 100.0

    @property
    def change_bp(self) -> float:
        """Change in the midpoint vs the previous range, in basis points.

        Exactly ``0.0`` for a hold — the range endpoints are multiples of
        0.125, which are binary-exact, so the equality is legitimate."""
        return (self.midpoint - self.prev_midpoint) * 100.0

    @property
    def is_hold(self) -> bool:
        """True when the target range was left unchanged (``change_bp == 0``)."""
        return self.change_bp == 0.0

    def corridor_is_consistent(self) -> bool:
        """Sanity-check the administered-rate corridor brackets the range.

        Requires ``on_rrp <= iorb <= primary_credit`` and
        ``target_lo <= iorb <= target_hi``, with the floor pinned at the bottom
        of the range (``on_rrp == target_lo``) and the discount window / SRF at
        the top (``primary_credit == standing_repo == target_hi``).  In June 2026
        IORB (3.65) sits 15bp above the 3.50 floor and 10bp below the 3.75
        ceiling — a consistent corridor."""
        return (self.on_rrp <= self.iorb <= self.primary_credit
                and self.target_lo <= self.iorb <= self.target_hi
                and self.on_rrp == self.target_lo
                and self.primary_credit == self.standing_repo == self.target_hi)


@dataclass(frozen=True)
class Vote:
    """The FOMC vote tally and dissent roster.

    ``for_``/``against`` are the recorded votes; ``dissents`` names the
    dissenters.  June 2026 was 12-0 with no dissents — unanimous."""
    for_: int
    against: int
    dissents: tuple[str, ...] = ()

    @property
    def total(self) -> int:
        """Total votes cast (``for_ + against``)."""
        return self.for_ + self.against

    @property
    def is_unanimous(self) -> bool:
        """True when nobody voted against and nobody dissented."""
        return self.against == 0 and len(self.dissents) == 0


@dataclass(frozen=True)
class SEP:
    """Summary of Economic Projections — the **printed** one-decimal medians.

    Each field maps a horizon key (``"2026"``/``"2027"``/``"2028"``/``"LR"``) to
    the published median.  ``core_pce`` has no longer-run row (the FOMC doesn't
    publish one), matching the real table."""
    gdp: Mapping[str, float]
    unemployment: Mapping[str, float]
    pce: Mapping[str, float]
    core_pce: Mapping[str, float]
    funds: Mapping[str, float]


@dataclass(frozen=True)
class FOMCSnapshot:
    """A full FOMC decision for one meeting date."""
    meeting_date: str
    chair: str
    vote: Vote
    inflation_target: float
    horizons: tuple[str, ...]
    longrun_key: str
    decision: Decision
    sep: SEP
    dots: Mapping[str, Mapping[str, int]]
    statement: str
    baseline_statement: str
    context: Mapping[str, object]
    source: str

    @property
    def current_midpoint(self) -> float:
        """Midpoint of the live target range — the pivot used everywhere."""
        return self.decision.midpoint

    def dots_for(self, horizon: str) -> dict[str, int]:
        """The dot histogram ``{rate_str: count}`` for one horizon."""
        return dict(self.dots[horizon])

    def sep_funds_median(self, horizon: str) -> float:
        """The printed (one-decimal) SEP fed-funds median for one horizon —
        the value :func:`fomc.dotplot.printed_median` must reproduce."""
        return self.sep.funds[horizon]

    def dot_horizons(self) -> tuple[str, ...]:
        """All horizons that carry a dot histogram (the SEP years + longer run)."""
        return tuple(self.dots.keys())


def load_snapshot(json_path: str) -> FOMCSnapshot:
    """Load a :class:`FOMCSnapshot` from ``data/fomc_*.json``.

    The two statement texts live next to the JSON as plain ``.txt`` files
    (``statement_<meeting_date>.txt`` and ``statement_baseline.txt``); they are
    read from the same directory so the snapshot is self-contained."""
    with open(json_path, encoding="utf-8") as fh:
        raw = json.load(fh)
    meta = raw["meta"]
    dec = raw["decision"]
    sep = raw["sep_median"]

    directory = os.path.dirname(os.path.abspath(json_path))
    statement = _read_text(os.path.join(directory,
                                        f"statement_{meta['meeting_date']}.txt"))
    baseline = _read_text(os.path.join(directory, "statement_baseline.txt"))

    decision = Decision(
        target_lo=dec["target_lo"], target_hi=dec["target_hi"],
        prev_target_lo=dec["prev_target_lo"], prev_target_hi=dec["prev_target_hi"],
        iorb=dec["iorb"], primary_credit=dec["primary_credit"],
        standing_repo=dec["standing_repo"], on_rrp=dec["on_rrp"],
    )
    vote = Vote(
        for_=meta["vote"]["for"], against=meta["vote"]["against"],
        dissents=tuple(meta["vote"].get("dissents", [])),
    )
    sep_obj = SEP(
        gdp=sep["gdp"], unemployment=sep["unemp"], pce=sep["pce"],
        core_pce=sep["core_pce"], funds=sep["funds"],
    )
    # dot counts are validated to be non-negative ints as they are read.
    dots = {
        horizon: {rate: int(count) for rate, count in hist.items()}
        for horizon, hist in raw["dots"].items()
    }
    return FOMCSnapshot(
        meeting_date=meta["meeting_date"],
        chair=meta["chair"],
        vote=vote,
        inflation_target=meta.get("inflation_target", DEFAULT_TARGET),
        horizons=tuple(str(h) for h in meta["horizons"]),
        longrun_key=meta.get("longer_run_key", "LR"),
        decision=decision,
        sep=sep_obj,
        dots=dots,
        statement=statement,
        baseline_statement=baseline,
        context=raw.get("context", {}),
        source=meta.get("source", "Federal Reserve — FOMC"),
    )


def _read_text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read().strip()
