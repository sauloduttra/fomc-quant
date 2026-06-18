"""Statement text analytics: forward-guidance removal as a measurable signal.

For a decade the FOMC statement carried *forward guidance* — sentences telling
markets what it expected to do next ("in determining the timing and size of
future adjustments...", "the Committee would be prepared to adjust...").  The
June 2026 statement dropped all of it and ran short.  That is a hawkish-by-
omission signal you can count: this module measures, with the standard library
only, how many canonical guidance phrases survive (zero, in June 2026) and how
much shorter the statement got.

Counts are exact integers, so the identities are exact equalities, not
approximations.  Two definitions are pinned, because the numbers depend on them:

* ``word_count(text) == len(text.split())`` — a whitespace token count.
* ``phrase_count(text, phrase) == text.lower().count(phrase.lower())`` — a
  case-insensitive, non-overlapping substring count.

The baseline (``statement_baseline.txt``) is a *representative* forward-guidance-
era template, not a verbatim historical release; :func:`guidance_removed`
honestly measures structure removed relative to that template.
"""
from __future__ import annotations

from typing import Sequence

# The canonical forward-guidance lexicon: phrases that signalled a pre-commitment
# to a future path.  Each appears once in the baseline template and zero times in
# the June 2026 statement.
FORWARD_GUIDANCE: tuple[str, ...] = (
    "additional adjustments",
    "extent and timing",
    "timing and size",
    "prepared to adjust",
    "carefully assess",
    "wide range of information",
    "balance of risks",
    "attentive to the risks",
)


def phrase_count(text: str, phrase: str) -> int:
    """Case-insensitive, non-overlapping substring count of one phrase."""
    return text.lower().count(phrase.lower())


def forward_guidance_hits(text: str,
                          phrases: Sequence[str] = FORWARD_GUIDANCE) -> dict[str, int]:
    """Per-phrase counts of the forward-guidance lexicon in ``text``."""
    return {phrase: phrase_count(text, phrase) for phrase in phrases}


def forward_guidance_score(text: str,
                           phrases: Sequence[str] = FORWARD_GUIDANCE) -> int:
    """Forward-guidance intensity — the total guidance-phrase count.

    June 2026 statement -> 0; the baseline template -> ``len(phrases)`` (each
    canonical phrase appears exactly once)."""
    return sum(forward_guidance_hits(text, phrases).values())


def has_forward_guidance(text: str,
                         phrases: Sequence[str] = FORWARD_GUIDANCE) -> bool:
    """True iff any guidance phrase appears (False for June 2026, True baseline)."""
    return forward_guidance_score(text, phrases) > 0


def guidance_removed(new_text: str, base_text: str,
                     phrases: Sequence[str] = FORWARD_GUIDANCE) -> dict[str, int]:
    """Per-phrase removal delta: ``baseline_count - new_count`` for each phrase
    that the new statement dropped (present in baseline, fewer in new).

    For June 2026 vs the template every canonical phrase has a delta of 1 — the
    whole forward-guidance scaffold removed."""
    removed: dict[str, int] = {}
    for phrase in phrases:
        delta = phrase_count(base_text, phrase) - phrase_count(new_text, phrase)
        if delta > 0:
            removed[phrase] = delta
    return removed


def word_count(text: str) -> int:
    """Statement length as a whitespace-token count (``len(text.split())``)."""
    return len(text.split())


def compression_ratio(new_text: str, base_text: str) -> float:
    """Length compression ``1 - words(new)/words(base)``.

    Positive means terser; the June 2026 statement is ~49% shorter than the
    forward-guidance-era template."""
    base = word_count(base_text)
    if base == 0:
        raise ValueError("baseline text has no words")
    return 1.0 - word_count(new_text) / base
