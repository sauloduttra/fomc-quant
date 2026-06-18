"""The "hawkish, but not restrictive" read in numbers.

    PYTHONPATH=. python examples/real_rate_vs_taylor.py

Shows the real policy rate across three inflation gauges (SEP PCE, core PCE,
realized CPI) and the gap to the Taylor-rule prescription — the case that the
June 2026 hawkishness was rhetorical, not in the level of the rate.
"""
import os

from fomc import dotplot as dp
from fomc import metrics as m
from fomc.data import load_snapshot

HERE = os.path.dirname(__file__)
SNAP = load_snapshot(os.path.join(HERE, "..", "data", "fomc_2026-06-17.json"))


def main() -> None:
    mid = SNAP.current_midpoint
    pce = SNAP.sep.pce["2026"]
    core = SNAP.sep.core_pce["2026"]
    cpi = float(SNAP.context["realized_cpi_yoy"])

    print(f"Policy rate (target midpoint): {mid:.3f}%\n")
    print("Ex-ante real policy rate (Fisher) by deflator:")
    for label, pi in [("SEP PCE", pce), ("core PCE", core),
                      ("realized CPI (Bloomberg)", cpi)]:
        real = m.fisher_real_rate(mid, pi)
        naive = m.naive_real_rate(mid, pi)
        print(f"  vs {label:<26} {pi:>4.1f}% ->  {real:+.3f}% real "
              f"(naive {naive:+.3f}%, cross-term {naive - real:+.5f})")

    neutral = m.neutral_real_rate(float(dp.precise_median(SNAP.dots_for("LR"))),
                                  SNAP.inflation_target)
    gap = m.output_gap_proxy(SNAP.sep.gdp["2026"], SNAP.sep.gdp["LR"])
    print(f"\nTaylor rule (r* = {neutral:.4f} from the long-run dot, "
          f"output gap {gap:+.2f}):")
    for label, pi in [("SEP PCE", pce), ("core PCE", core)]:
        taylor = m.taylor_rate(pi, neutral, gap, SNAP.inflation_target)
        print(f"  i* vs {label:<10} = {taylor:.3f}%  ->  actual {mid:.3f}% sits "
              f"{m.taylor_gap(mid, taylor):+.3f}pp BELOW the rule")

    print("\nImplied path from the precise dot median (bp vs today):")
    for h in SNAP.horizons:
        med = float(dp.precise_median(SNAP.dots_for(h)))
        print(f"  {h}: median {med:.3f}% -> {m.implied_move_bp(med, mid):+.1f}bp")


if __name__ == "__main__":
    main()
