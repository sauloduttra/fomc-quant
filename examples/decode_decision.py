"""Decode the June 17 2026 FOMC decision end to end.

    PYTHONPATH=. python examples/decode_decision.py

Prints the didactic markdown brief, then the auto-generated PT thread + EN post.
Every number is live from the snapshot — nothing is hand-typed.
"""
import os

from fomc.content import render_all
from fomc.data import load_snapshot
from fomc.report import render_markdown

HERE = os.path.dirname(__file__)
SNAP = load_snapshot(os.path.join(HERE, "..", "data", "fomc_2026-06-17.json"))


def main() -> None:
    print(render_markdown(SNAP))
    print("\n\n" + "=" * 70 + "\n")
    print(render_all(SNAP))


if __name__ == "__main__":
    main()
