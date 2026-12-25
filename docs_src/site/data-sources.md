# Data Sources

Where the data comes from, and what happens when a download fails.

Each download is tried three times. If it still fails, the build warns
`USING BUILT-IN DATA` and reads the copy in `builtin_data/`, which may be out of
date. To try the downloads again later:

```console
uv run doit forget pull
uv run chartbook run
```

## Federal Reserve Board

The Federal Reserve provides the fitted yield curve parameters and zero-coupon
yields via the FEDS 200628 dataset, with yields for maturities from 1 to 30 years.
It needs no key.

- [FEDS 200628 Data](https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv)

## FRED

Selected macroeconomic and financial time series from FRED (Federal Reserve
Economic Data), maintained by the Federal Reserve Bank of St. Louis.

You can set a [free API key](https://fred.stlouisfed.org/docs/api/api_key.html) in
`FRED_API_KEY`, in your environment or in a `.env` file copied from `.env.example`,
but you do not need to. Without a key, or if the key does not work, the build uses
FRED's public download.

- [FRED Homepage](https://fred.stlouisfed.org/)

## Office of Financial Research

Short-term funding monitor data including repo rates, sourced from the Office
of Financial Research's public API. It needs no key.

- [OFR Short-Term Funding Monitor](https://www.financialresearch.gov/short-term-funding-monitor/)
