"""Turn an FOMC snapshot into a didactic, decision-grade brief.

:func:`signals` distills the snapshot into the handful of numbers a desk acts on
(computed once, shared with :mod:`fomc.content`); :func:`render_markdown` writes
them up the way you'd brief a desk — what the headline says, and what the dot
plot says underneath it.  This layer owns **all** display rounding; the metric
and dot-plot layers stay unrounded.
"""
from __future__ import annotations

from fomc import dotplot as dp
from fomc import metrics as m
from fomc import statement as st
from fomc.data import FOMCSnapshot


def signals(snap: FOMCSnapshot) -> dict:
    """Compute the headline signals once, for both the report and the content.

    Every published number elsewhere traces back to a value in this dict, so the
    copy can never drift from the analytics."""
    dec = snap.decision
    mid = snap.current_midpoint
    horizons = snap.horizons
    lr = snap.longrun_key

    # --- inflation gauges (SEP official + desk-observed realized CPI) ---
    pce = snap.sep.pce[horizons[0]]
    core = snap.sep.core_pce[horizons[0]]
    cpi = float(snap.context.get("realized_cpi_yoy")) if snap.context.get(
        "realized_cpi_yoy") is not None else None

    # --- Taylor inputs, all derived (nothing hard-coded) ---
    neutral = m.neutral_real_rate(float(dp.precise_median(snap.dots_for(lr))),
                                  snap.inflation_target)
    out_gap = m.output_gap_proxy(snap.sep.gdp[horizons[0]], snap.sep.gdp[lr])
    taylor_pce = m.taylor_rate(pce, neutral, out_gap, snap.inflation_target)
    taylor_core = m.taylor_rate(core, neutral, out_gap, snap.inflation_target)

    median = {h: float(dp.precise_median(snap.dots_for(h)))
              for h in snap.dot_horizons()}

    sig = {
        # decision
        "midpoint": mid,
        "width_bp": dec.width_bp,
        "change_bp": dec.change_bp,
        "is_hold": dec.is_hold,
        "corridor_ok": dec.corridor_is_consistent(),
        "iorb": dec.iorb,
        "primary_credit": dec.primary_credit,
        "on_rrp": dec.on_rrp,
        "floor_offset_bp": (dec.iorb - dec.target_lo) * 100.0,
        "ceil_offset_bp": (dec.target_hi - dec.iorb) * 100.0,
        "unanimous": snap.vote.is_unanimous,
        "vote_for": snap.vote.for_,
        "vote_against": snap.vote.against,
        # dot plot
        "median": median,
        "printed_median": {h: dp.printed_median(snap.dots_for(h))
                           for h in snap.dot_horizons()},
        "mode": {h: dp.dot_mode(snap.dots_for(h)) for h in snap.dot_horizons()},
        "skew_2026": dp.hawkish_skew(snap.dots_for(horizons[0]), mid),
        "split_2026": dp.vote_split(snap.dots_for(horizons[0]), mid),
        "range_2026": dp.dot_range(snap.dots_for(horizons[0])),
        # real rates
        "pce": pce, "core": core, "cpi": cpi,
        "real_pce": m.fisher_real_rate(mid, pce),
        "real_core": m.fisher_real_rate(mid, core),
        "real_cpi": m.fisher_real_rate(mid, cpi) if cpi is not None else None,
        "naive_pce": m.naive_real_rate(mid, pce),
        # Taylor
        "neutral_real": neutral,
        "output_gap": out_gap,
        "taylor_pce": taylor_pce,
        "taylor_core": taylor_core,
        "taylor_gap_pce": m.taylor_gap(mid, taylor_pce),
        "taylor_gap_core": m.taylor_gap(mid, taylor_core),
        # implied path (PRECISE median, SEP horizons)
        "implied_bp": {h: m.implied_move_bp(median[h], mid) for h in horizons},
        # statement
        "words": st.word_count(snap.statement),
        "base_words": st.word_count(snap.baseline_statement),
        "compression": st.compression_ratio(snap.statement, snap.baseline_statement),
        "fg_score": st.forward_guidance_score(snap.statement),
        "fg_base": st.forward_guidance_score(snap.baseline_statement),
        "fg_removed": len(st.guidance_removed(snap.statement,
                                              snap.baseline_statement)),
    }
    return sig


def _pp(x: float, dec: int = 2) -> str:
    return f"{x:+.{dec}f}"


def render_markdown(snap: FOMCSnapshot) -> str:
    """A full didactic markdown brief of the decision."""
    s = signals(snap)
    h0 = snap.horizons[0]
    L: list[str] = []
    L.append(f"# FOMC decodificado — {snap.meeting_date}")
    L.append(f"*{snap.source}. Chair: {snap.chair}. Meta de inflação "
             f"{snap.inflation_target:.0f}%.*\n")

    # 1. the decision + corridor
    above, hold, below = s["split_2026"]
    L.append("## 1. A decisão")
    L.append(f"- Faixa-alvo mantida em **{snap.decision.target_lo:.2f}–"
             f"{snap.decision.target_hi:.2f}%** (ponto médio {s['midpoint']:.3f}%, "
             f"largura {s['width_bp']:.0f}bp). Variação {s['change_bp']:.0f}bp → "
             f"{'**HOLD**' if s['is_hold'] else 'ajuste'}.")
    L.append(f"- Voto **{s['vote_for']}–{s['vote_against']}** "
             f"({'unânime' if s['unanimous'] else 'com dissidência'}). Corredor "
             f"IORB {s['iorb']:.2f}% / discount {s['primary_credit']:.2f}% / ON RRP "
             f"{s['on_rrp']:.2f}% {'consistente' if s['corridor_ok'] else 'INCONSISTENTE'} "
             f"(IORB {s['floor_offset_bp']:.0f}bp acima do piso, "
             f"{s['ceil_offset_bp']:.0f}bp abaixo do teto).\n")

    # 2. the dot plot — mode vs median
    L.append("## 2. O dot plot: a moda é HOLD, a mediana já é ALTA")
    L.append(f"- {h0}: moda **{s['mode'][h0]:.3f}%** ({hold} dirigentes, manutenção) "
             f"mas mediana **{s['median'][h0]:.3f}%** — a distribuição é assimétrica "
             f"à direita (cauda hawkish).")
    L.append(f"- Em torno do ponto médio atual ({s['midpoint']:.3f}%): **{above} acima, "
             f"{hold} no nível, {below} abaixo** → skew hawkish "
             f"**{_pp(s['skew_2026'])}** (em [-1, 1]).")
    L.append(f"- Dispersão {h0}: {s['range_2026'][0]:.3f}–{s['range_2026'][1]:.3f}% "
             f"(amplitude {s['range_2026'][2]:.3f}pp). Mediana precisa arredonda para "
             f"o SEP impresso: " +
             ", ".join(f"{h} {s['median'][h]:.4f}→{s['printed_median'][h]:.1f}"
                       for h in snap.dot_horizons()) + ".\n")

    # 3. real rate + Taylor
    L.append("## 3. \"Hawkish\", mas não restritiva")
    L.append(f"- Juro real ex-ante (Fisher), ponto médio {s['midpoint']:.3f}% vs PCE "
             f"{s['pce']:.1f}%: **{_pp(s['real_pce'])}% real** — perto de ZERO. "
             f"Vs core {s['core']:.1f}%: {_pp(s['real_core'])}%."
             + (f" Vs CPI realizado {s['cpi']:.1f}% (Bloomberg): "
                f"**{_pp(s['real_cpi'])}% real"
                f"{' — NEGATIVO' if s['real_cpi'] is not None and s['real_cpi'] < 0 else ''}**."
                if s['cpi'] is not None else ""))
    L.append(f"- Regra de Taylor (r* = {s['neutral_real']:.4f} derivado do dot de "
             f"longo prazo; hiato {_pp(s['output_gap'],1)}): i* ≈ "
             f"**{s['taylor_pce']:.2f}%** (PCE) / {s['taylor_core']:.2f}% (core). "
             f"O juro atual {s['midpoint']:.3f}% está **{_pp(s['taylor_gap_pce'])}pp "
             f"ABAIXO** da própria regra.\n")

    # 4. forward guidance removed
    L.append("## 4. O Fed largou o forward guidance")
    L.append(f"- Comunicado **{s['words']} palavras** vs ~{s['base_words']} do "
             f"template da era do guidance → ~{s['compression']*100:.0f}% mais curto.")
    L.append(f"- Frases de orientação futura: **{s['fg_score']}** no comunicado de "
             f"{snap.meeting_date} vs {s['fg_base']} no template "
             f"({s['fg_removed']} removidas). Fecha em \"The Committee will deliver "
             f"price stability.\"\n")

    # 5. implied path
    L.append("## 5. O caminho implícito (mediana precisa)")
    L.append("- " + " · ".join(f"{h}: {_pp(s['implied_bp'][h],1)}bp"
                               for h in snap.horizons) +
             f" vs o nível atual ({s['midpoint']:.3f}%).")
    L.append("\n---")
    L.append("*Gerado por [fomc-quant](https://github.com/sauloduttra/fomc-quant) — "
             "sinais quant/CFA sobre a decisão do FOMC. CPI realizado, DXY e "
             "precificação de mercado são observações de mesa (Bloomberg), não "
             "oficiais do Fed. Não é recomendação de investimento.*")
    return "\n".join(L)
