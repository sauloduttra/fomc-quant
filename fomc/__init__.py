"""fomc-quant: a quant's lens on the FOMC decision and its dot plot."""
from fomc.data import (
    Decision,
    FOMCSnapshot,
    SEP,
    Vote,
    load_snapshot,
)
from fomc.dotplot import (
    central_tendency,
    dot_count,
    dot_mean,
    dot_mode,
    dot_quantile,
    dot_range,
    expand_dots,
    hawkish_skew,
    precise_median,
    printed_median,
    round_half_up,
    vote_split,
)
from fomc.metrics import (
    fisher_breakeven_inflation,
    fisher_real_rate,
    implied_move_bp,
    implied_path_bp,
    inflation_gap,
    naive_real_rate,
    neutral_real_rate,
    okun_unemployment_gap,
    output_gap_proxy,
    taylor_gap,
    taylor_rate,
)
from fomc.statement import (
    FORWARD_GUIDANCE,
    compression_ratio,
    forward_guidance_hits,
    forward_guidance_score,
    guidance_removed,
    has_forward_guidance,
    phrase_count,
    word_count,
)
from fomc.report import render_markdown, signals
from fomc.content import br_thread, en_post, render_all

__version__ = "0.1.0"
