"""Test the download of the OFR series and their built-in copy. No network."""

from types import SimpleNamespace

import download
import pandas as pd
import pull_ofr_api_data as ofr
import pytest

SERIES = list(ofr.series_descriptions)


def answer(monkeypatch, text):
    asked = []

    def get(url, params, timeout):
        asked.append(params["mnemonic"])
        return SimpleNamespace(ok=True, status_code=200, text=text)

    monkeypatch.setattr(download.requests, "get", get)
    return asked


def test_one_column_per_series_up_to_the_committed_end(monkeypatch):
    asked = answer(monkeypatch, '[["2025-12-31", 3.7], ["2026-01-02", 3.6], ["2025-12-30", null]]')
    df = ofr.pull_series_list()
    assert asked == SERIES
    assert list(df.columns) == SERIES
    assert list(df.index) == [pd.Timestamp("2025-12-30"), pd.Timestamp("2025-12-31")]
    assert (df.loc["2025-12-31"] == 3.7).all()


@pytest.mark.parametrize("text", ["<html>Down for maintenance</html>", "[]", '{"error": "none"}'])
def test_an_unreadable_answer_gives_the_built_in_copy(monkeypatch, text):
    answer(monkeypatch, text)
    with pytest.warns(UserWarning, match="USING BUILT-IN DATA"):
        df = download.or_builtin(ofr.pull_series_list, "ofr_public_repo_data.parquet")
    # The copy has what the download has: the same columns, sorted dates, the same last day
    assert list(df.columns) == SERIES
    assert df.index.name == "Date"
    assert df.index.is_monotonic_increasing
    assert df.index.max() == pd.Timestamp(ofr.END_DATE)
