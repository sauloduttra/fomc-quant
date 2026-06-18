# data/

Hand-verified snapshots — the source of truth the metrics layer reads.

| File | What it is | Provenance |
|---|---|---|
| `fomc_2026-06-17.json` | The June 2026 FOMC decision, SEP medians and the full dot plot. | Federal Reserve — FOMC statement, Implementation Note and Summary of Economic Projections (June 17 2026). `context.*` figures (realized CPI, market reaction) are desk-observed (Bloomberg), labelled in the file. |
| `statement_2026-06-17.txt` | Verbatim body of the June 2026 FOMC statement. | Federal Reserve press release `monetary20260617a.htm`. |
| `statement_baseline.txt` | A **representative** forward-guidance-era FOMC statement, assembled from the long-standing recurring FOMC template. Used as a *structural* baseline to quantify what the June 2026 statement removed — **not** a verbatim historical release. | Composed from the recurring FOMC statement boilerplate (2022–2025 era). |

The official **printed** funds-rate medians are one-decimal (3.8 / 3.6 / 3.4 / 3.1). The precise medians computed from the dot histograms are 3.75 / 3.625 / 3.375 / 3.0625 and round to the printed values — `tests/` pins exactly that.
