# US Treasury Yield Curve

A small ChartBook pipeline that downloads the US Treasury yield curve and short-term funding rates, and draws them.

## Quickstart

You need git and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/backofficedev/us-treasury-curve.git
cd us-treasury-curve
uv run chartbook run
uv run pytest
uv run chartbook snapshot
```

The first run asks once whether to trust the folder, and takes a few minutes, mostly downloads. To see what was built, open `docs/index.html` in a browser.

## What it builds

| | |
|---|---|
| Dataframes | `fed_yield_curve` (zero-coupon yields, 1961 to 2025), `repo_public` (repo rates and volumes), `term_premium` (10-year yield less the 1-, 2- and 3-year), `yield_slopes` (the same spreads as a SQL query in DuckDB) |
| Charts | Repo rates, the latest yield curve, the three spreads |
| Notebooks | `01_repo_market_summary` and `02_term_premium_analysis` |
| Model | `term_premium_ar1`: predicts the next day's 10-year less 2-year spread |
| Claim | `curve_at_end`: the 10-year and 2-year yields on the last day, kept in git for others to cite |

## Compared with published numbers

| Number | Date | Published | This repo (Dec 2026) | Source |
|---|---|---|---|---|
| 2-year zero-coupon yield, % | May 9, 2006 | 4.94 | 4.94 | GSW, read off Figure 4 |
| 10-year zero-coupon yield, % | May 9, 2006 | 5.16 | 5.16 | GSW, read off Figure 4 |
| 30-year zero-coupon yield, % | May 9, 2006 | 5.01 | 5.01 | GSW, read off Figure 4 |
| First day with a 30-year yield | | Nov 25, 1985 | Nov 25, 1985 | GSW, page 19 |
| Tri-party repo rate less the middle of the Fed's target range, % | Sep 17, 2019 | 3.06 | 2.92 | OFR, Figure 1 |
| Bank reserves, trillions of dollars | Oct 2014 | 2.8 | 2.76 | OFR, page 7 |
| Average daily change in repo volume, % | Dec 2019 to Jul 2022 | 0.11 | 0.14 | OFR, page 13 |
| Standard deviation of the daily change in repo volume, % | Dec 2019 to Jul 2022 | 2.47 | 2.47 | OFR, page 13 |

- **GSW:** Gurkaynak, Sack and Wright (2006), [The U.S. Treasury Yield Curve: 1961 to the Present](https://www.federalreserve.gov/pubs/feds/2006/200628/200628pap.pdf), FEDS 2006-28. It prints no table of yields, so these were measured on its chart.
- **OFR:** Paddrik, Young, Kahn, McCormick and Nguyen (2023), [Anatomy of the Repo Rate Spikes in September 2019](https://www.financialresearch.gov/working-papers/2023/04/25/anatomy-of-the-repo-rate-spikes-in-september-2019/), OFR Working Paper 23-04. It uses confidential data. This repo uses the public series, so some numbers differ.

[`src/test_published_numbers.py`](src/test_published_numbers.py) checks every row, and a few more.

## Where the data comes from

The yield curve comes from the [Federal Reserve Board](https://www.federalreserve.gov/data/nominal-yield-curve.htm), repo rates and volumes from the [Office of Financial Research](https://www.financialresearch.gov/short-term-funding-monitor/) (OFR), and the other series from [FRED](https://fred.stlouisfed.org/). For FRED, the build tries, in order:

1. **Your FRED API key, if you set one.** You can, but you do not need to. Get a [free key](https://fred.stlouisfed.org/docs/api/api_key.html), then set `FRED_API_KEY` in your environment, or copy `.env.example` to `.env` and put it there.
2. **FRED's public download,** which needs no key. A failed download is tried three times.
3. **Built-in data.** If the download still fails, the build warns `USING BUILT-IN DATA` and reads the copy in `builtin_data/`. It may be out of date, but the tutorial always works.

The Federal Reserve and OFR downloads need no key. They are tried three times too, and have a built-in copy.

To try the downloads again later:

```bash
uv run doit forget pull
uv run chartbook run
uv run chartbook lock outputs --update
```

The last command accepts numbers that were revised since the first build. If `chartbook snapshot` then says that `claims/` has changes that are not committed, the revision reached the claim: commit the change and run it again.

## The tutorial

Four small repositories that show how ChartBook projects fit together:

- [us-macro-indicators](https://github.com/backofficedev/us-macro-indicators): charts and notebooks from FRED. It stands alone.
- [us-treasury-curve](https://github.com/backofficedev/us-treasury-curve) (this repo): the Treasury yield curve and short-term funding rates.
- [treasury-rate-forecasts](https://github.com/backofficedev/treasury-rate-forecasts): forecasts of the 10-year yield, made from the snapshot of `us-treasury-curve`.
- [us-rates-outlook](https://github.com/backofficedev/us-rates-outlook): a paper that cites the committed results of `us-treasury-curve` and `treasury-rate-forecasts`.

To go through all four, see [Explore a Catalog](https://backofficedev.github.io/chartbook/tutorials/explore-a-catalog.html).
