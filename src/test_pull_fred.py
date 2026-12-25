"""Check the FRED table that the build wrote. No network."""

import pandas as pd
import pull_fred
import pytest


@pytest.fixture(scope="module")
def df():
    try:
        return pull_fred.load_fred()
    except FileNotFoundError:
        pytest.fail("_data/fred.parquet is missing. Build it first: uv run chartbook run")


def test_every_series_is_there(df):
    replaced = {"IORR", "IOER", "IORB"}  # by Gen_IORB
    for name in set(pull_fred.series_to_pull) - replaced | {"Gen_IORB"}:
        assert df[name].notna().any(), name


def test_dates_are_the_committed_window(df):
    assert df.index.min() == pd.Timestamp(pull_fred.START_DATE)
    assert df.index.max() == pd.Timestamp(pull_fred.END_DATE)


def test_balance_sheet_is_in_billions(df):
    # FRED sends millions. The Fed's total assets were between 6 and 10 trillion dollars in 2021-2025.
    assert df.loc["2021":"2025", "WALCL"].between(6_000, 10_000).all()


def test_average_growth_of_real_gdp(df):
    # About 3% a year since 1947; a revision of GDP moves this by a few hundredths
    growth = 4 * 100 * df.loc[:"2023-09-01", "GDPC1"].dropna().pct_change().mean()
    assert growth == pytest.approx(3.1, abs=0.1)
