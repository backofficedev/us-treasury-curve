# US Treasury Yield Curve

Zero-coupon US Treasury yield curve, short-term funding rates, and term-premium spreads from the Federal Reserve Board and the Office of Financial Research (OFR).

## What it builds

- **Dataframes:** `fed_yield_curve`, `repo_public`, `term_premium`, and `yield_slopes` (a DuckDB SQL view over `fed_yield_curve`).
- **Model:** `term_premium_ar1` — AR(1) on the 10-year minus 2-year spread.
- **Charts:** `repo_rates`, `yield_curve_current`, `term_premium_10y_1y`, `term_premium_10y_2y`, and `term_premium_10y_3y`.
- **Notebooks:** `01_repo_market_summary` and `02_term_premium_analysis`.
- **Claim:** `curve_at_end` (`claims/curve_at_end.toml`) — end-of-sample 10-year and 2-year yields and slope.

## Quick Start

This project uses [uv](https://docs.astral.sh/uv/) (`uv run` automatically creates and syncs `.venv`). On the first run, `chartbook run` prompts once to trust the folder:

```bash
uv run chartbook run
uv run chartbook snapshot
```

If `chartbook` is already installed in your shell, you can omit `uv run` (`chartbook run` runs `uv run doit` under the hood).
