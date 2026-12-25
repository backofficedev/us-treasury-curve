"""
This module contains functions to load the zero coupon yield curve from the Federal Reserve.
It saves the pulled raw data to a parquet file for future use.
Functions to load the raw/clean data from the parquet file are also provided for future use.

"""

from io import BytesIO
from pathlib import Path

import pandas as pd
from chartbook.env import get_project_root

import download

DATA_DIR = get_project_root() / "_data"
# The data window is committed here, not read from .env: two people with
# different .env files who build the same commit must get the same bytes.
START_DATE = "1961-01-01"
END_DATE = "2025-12-31"


def pull_fed_yield_curve():
    """
    Download the latest yield curve from the Federal Reserve

    This is the published data using Gurkaynak, Sack, and Wright (2007) model
    """

    url = "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv"
    csv = BytesIO(download.fetch(url).content)
    cols = ["SVENY" + str(i).zfill(2) for i in range(1, 31)]
    try:
        # The Fed publishes the whole history in one file; keep the committed window.
        df = pd.read_csv(csv, skiprows=9, index_col=0, parse_dates=True)[cols]
        df = df.sort_index().loc[START_DATE:END_DATE]
        if df.empty:
            raise ValueError("no rows")
        return df
    except (KeyError, TypeError, ValueError) as error:
        raise download.DownloadError(f"{url} sent something unreadable") from error


def load_fed_yield_curve(data_dir=DATA_DIR):
    path = data_dir / "fed_yield_curve.parquet"
    _df = pd.read_parquet(path)
    return _df


if __name__ == "__main__":
    df = download.or_builtin(pull_fed_yield_curve, "fed_yield_curve.parquet")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(DATA_DIR / "fed_yield_curve.parquet")
    print(f"Saved Fed yield curve data to {DATA_DIR / 'fed_yield_curve.parquet'}")
