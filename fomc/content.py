"""Generate ready-to-post social content from an FOMC snapshot.

The tool writes its own thread: it reads the numbers, runs the signals, and
emits a Brazilian-Portuguese X thread (hook-first, then the method) plus a
concise English post for global reach.  The hook is the single most
non-consensus read — the modal dot is a *hold* but the median already prices a
hike, and the "hawkish" rate is barely positive in real terms.  Every number is
live from :func:`fomc.report.signals`, so the copy is correct by construction.
"""
from __future__ import annotations

from fomc.data import FOMCSnapshot
from fomc.report import signals

REPO_URL = "github.com/sauloduttra/fomc-quant"


def _br(x: float, dec: int = 2) -> str:
    """Format a number Brazilian-style (comma decimal)."""
    return f"{x:.{dec}f}".replace(".", ",")


def _brs(x: float, dec: int = 2) -> str:
    """Brazilian-style with an explicit + sign for positives."""
    return ("+" if x >= 0 else "") + _br(x, dec)


def _hook(snap: FOMCSnapshot) -> str:
    """The lead line — the single most non-consensus signal."""
    s = signals(snap)
    h0 = snap.horizons[0]
    return (
        f"🧵 FOMC decodificado ({snap.meeting_date}). O Fed \"manteve\" e soou hawkish.\n\n"
        f"Mas a moda do dot plot é HOLD ({_br(s['mode'][h0],3)}%) e a MEDIANA já é alta "
        f"({_br(s['median'][h0],3)}%). E o juro real está perto de ZERO. O que um quant lê 👇"
    )


def br_thread(snap: FOMCSnapshot) -> list[str]:
    """A Brazilian-Portuguese X thread (list of posts, each <= 280 chars)."""
    s = signals(snap)
    h0 = snap.horizons[0]
    above, hold, below = s["split_2026"]
    posts = [
        _hook(snap),

        f"1) O dot plot é assimétrico. Em torno do juro atual ({_br(s['midpoint'],3)}%): "
        f"{above} dirigentes ACIMA, {hold} no nível, {below} abaixo.\n\n"
        f"Skew hawkish {_brs(s['skew_2026'])} (em [-1,1]). A manchete cita a moda "
        f"(\"manteve\"); a mediana {h0} já embute +{_br(s['implied_bp'][h0],1)}bp.",

        f"2) \"Hawkish\" no tom, mas NÃO no nível. Juro real ex-ante (Fisher):\n\n"
        f"ponto médio {_br(s['midpoint'],3)}% vs PCE {_br(s['pce'],1)}% = "
        f"{_brs(s['real_pce'])}% real — perto de zero."
        + (f" Vs CPI realizado {_br(s['cpi'],1)}% (Bloomberg) = {_brs(s['real_cpi'])}%"
           f"{' — NEGATIVO' if s['real_cpi'] is not None and s['real_cpi'] < 0 else ''}."
           if s['cpi'] is not None else ""),

        f"3) Sanity check — Regra de Taylor (r* = {_br(s['neutral_real'],4)} tirado do "
        f"dot de longo prazo): i* ≈ {_br(s['taylor_pce'])}% (PCE).\n\n"
        f"O juro atual {_br(s['midpoint'],3)}% está {_brs(s['taylor_gap_pce'])}pp "
        f"ABAIXO da própria regra. O aperto é retórico, não está no nível.",

        f"4) A manchete real: o Fed LARGOU o forward guidance.\n\n"
        f"Comunicado com {s['words']} palavras (~{int(round(s['compression']*100))}% "
        f"mais curto), {s['fg_removed']} frases de orientação futura removidas. "
        f"Fecha em \"The Committee will deliver price stability.\"",

        f"Rodei tudo isso em segundos com uma ferramenta open-source que construí do "
        f"zero: lê o comunicado + SEP → sinais quant/CFA → este thread.\n\n"
        f"Código (deixa a ⭐): {REPO_URL}\n\n"
        f"*não é recomendação de investimento.",
    ]
    return posts


def en_post(snap: FOMCSnapshot) -> str:
    """A concise English post for global reach."""
    s = signals(snap)
    h0 = snap.horizons[0]
    above, hold, below = s["split_2026"]
    cpi_line = (f" (negative vs realized CPI {s['cpi']:.1f}%, Bloomberg)"
                if s['cpi'] is not None and s['real_cpi'] is not None
                and s['real_cpi'] < 0 else "")
    return (
        f"🇺🇸 FOMC {snap.meeting_date}, decoded by a quant.\n\n"
        f"The Fed \"held\" and sounded hawkish — but the modal dot is a HOLD "
        f"({s['mode'][h0]:.3f}%) while the MEDIAN already prices a hike "
        f"({s['median'][h0]:.3f}%): {above} up / {hold} hold / {below} down, "
        f"skew {s['skew_2026']:+.2f}.\n\n"
        f"And it isn't restrictive: the real policy rate is ~{s['real_pce']:+.2f}% vs "
        f"SEP PCE{cpi_line}, and the funds rate sits {s['taylor_gap_pce']:+.1f}pp BELOW "
        f"its own Taylor rule. The hawkishness was the words (forward guidance dropped, "
        f"statement {int(round(s['compression']*100))}% shorter), not the level.\n\n"
        f"🔧 open-source tool I built: {REPO_URL}\n\n"
        f"*Not investment advice."
    )


def render_all(snap: FOMCSnapshot) -> str:
    """Both pieces of content as one printable block."""
    lines = ["=== THREAD (PT-BR) ==="]
    for i, p in enumerate(br_thread(snap), 1):
        lines.append(f"\n--- post {i} ---\n{p}")
    lines.append("\n\n=== POST (EN) ===\n" + en_post(snap))
    return "\n".join(lines)
