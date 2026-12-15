# Phase 3 acceptance / proposed phase 4
Technical acceptance: GitHub Actions run 49545004283, success, commit 87430b343521d78656b46c5567a39728f748cf1b. 13 unit tests plus end-to-end report on 20 assets, 3360 hourly rows, 2026-12-08 through 2026-12-14 UTC.
No predictive validation. Regime thresholds remain provisional.
## Phase 4 proposal (not activated)
Require explicit authorization before simulation execution. Keep main, existing applications, portfolio and daily collector unchanged.
Proposed minimum initial sample: 90 contiguous validated days, chronological 60-day development and 30-day untouched evaluation. This is a preliminary engineering gate, not evidence of statistical sufficiency.
Use closed candles only, next-bar execution, explicit fee and slippage assumptions, no leverage, no real orders. Compare against cash and buy-and-hold; record drawdown, turnover, net return and sample size. Freeze parameters before evaluation; do not optimize on holdout. Reject incomplete data and report uncertainty.
No simulation or strategy activation by this document.
