"""Render the SEP dot plot as ASCII, with the mode and median marked.

    PYTHONPATH=. python examples/dotplot_ascii.py

Shows, per horizon, one dot (#) per participant at each rate, the modal node,
the precise median and where it rounds to in the printed SEP — the whole
"mode is a hold, median is a hike" story in one picture.
"""
import os
from fractions import Fraction

from fomc import dotplot as dp
from fomc.data import load_snapshot

HERE = os.path.dirname(__file__)
SNAP = load_snapshot(os.path.join(HERE, "..", "data", "fomc_2026-06-17.json"))


def render_horizon(horizon: str, hist: dict[str, int], pivot: float) -> str:
    lines = [f"  {horizon}  (n={dp.dot_count(hist)})"]
    for rate in sorted(hist, key=lambda r: Fraction(r), reverse=True):
        count = hist[rate]
        tag = ""
        if Fraction(rate) == Fraction(str(dp.dot_mode(hist))):
            tag += " <- mode"
        lines.append(f"    {float(Fraction(rate)):.3f} | {'#' * count:<10} {count}{tag}")
    median = dp.precise_median(hist)
    printed = dp.printed_median(hist)
    above, hold, below = dp.vote_split(hist, pivot)
    lines.append(f"    median {float(median):.4f} -> printed {printed:.1f}  "
                 f"| skew {dp.hawkish_skew(hist, pivot):+.3f} "
                 f"(above {above} / hold {hold} / below {below})")
    return "\n".join(lines)


def main() -> None:
    pivot = SNAP.current_midpoint
    print(f"FOMC dot plot — {SNAP.meeting_date} "
          f"(pivot = current midpoint {pivot:.3f}%)\n")
    for horizon in SNAP.dot_horizons():
        print(render_horizon(horizon, SNAP.dots_for(horizon), pivot))
        print()


if __name__ == "__main__":
    main()
