"""Test the download of the Fed yield curve and its built-in copy. No network."""

from types import SimpleNamespace

import download
import load_fed_yield_curve as fed
import pandas as pd
import pytest

COLUMNS = [f"SVENY{years:02d}" for years in range(1, 31)]


def answer(monkeypatch, text):
    response = SimpleNamespace(ok=True, status_code=200, content=text.encode())
    monkeypatch.setattr(download.requests, "get", lambda url, **kwargs: response)


def feds200628(*days):
    """A file like the Fed's: nine lines of notes, then a table with more than the yields."""
    rows = [f"{day},9.9," + ",".join(["4.5"] * 29 + ["NA"]) for day in days]
    return "\n".join(["note"] * 9 + [",".join(["Date", "BETA0", *COLUMNS]), *rows]) + "\n"


def test_keeps_the_yields_of_the_committed_window(monkeypatch):
    answer(monkeypatch, feds200628("2026-01-02", "2025-12-31", "1961-06-14"))
    df = fed.pull_fed_yield_curve()
    assert list(df.columns) == COLUMNS
    assert list(df.index) == [pd.Timestamp("1961-06-14"), pd.Timestamp("2025-12-31")]
    assert df["SVENY30"].isna().all()


MISSING_YIELDS = "note\n" * 9 + "Date,SVENY01\n1961-06-14,3.0\n"


@pytest.mark.parametrize("text", ["<html>Down for maintenance</html>", MISSING_YIELDS, feds200628()])
def test_an_unreadable_file_gives_the_built_in_copy(monkeypatch, text):
    answer(monkeypatch, text)
    with pytest.warns(UserWarning, match="USING BUILT-IN DATA"):
        df = download.or_builtin(fed.pull_fed_yield_curve, "fed_yield_curve.parquet")
    # The copy has what the download has: the same columns, sorted dates, the same last day
    assert list(df.columns) == COLUMNS
    assert df.index.name == "Date"
    assert df.index.is_monotonic_increasing
    assert df.index.max() == pd.Timestamp(fed.END_DATE)
