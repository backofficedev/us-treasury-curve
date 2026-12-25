"""Compare what this repository builds with numbers printed in two papers.

GSW: Gurkaynak, Sack and Wright (2006), "The U.S. Treasury Yield Curve: 1961 to the
Present", FEDS 2006-28.
https://www.federalreserve.gov/pubs/feds/2006/200628/200628pap.pdf

OFR: Paddrik, Young, Kahn, McCormick and Nguyen (2023), "Anatomy of the Repo Rate Spikes
in September 2019", OFR Working Paper 23-04.
https://www.financialresearch.gov/working-papers/files/OFRwp-23-04_anatomy-of-the-repo-rate-spikes-in-september-2019.pdf

These tests read what the build wrote and download nothing.
"""

import pandas as pd
import pytest
from chartbook import data


def built(name):
    path = data.path(name)
    if not path.exists():
        pytest.fail(f"{path} is missing. Build it first: uv run chartbook run")
    return pd.read_parquet(path)


@pytest.fixture(scope="module")
def curve():
    return built("fed_yield_curve")


@pytest.fixture(scope="module")
def repo():
    return built("repo_public")


# GSW, Figure 4 (page 37 of the PDF): zero-coupon yields on May 9, 2006, in percent. The paper
# prints no table of them. These are READ OFF THE FIGURE, by measuring the height of the
# plotted line against the axis, and rounded to two decimals.
FIGURE_4 = {
    1: 4.98,
    2: 4.94,
    5: 4.94,
    10: 5.16,
    15: 5.34,
    20: 5.35,
    25: 5.23,
    30: 5.01,
}


@pytest.mark.parametrize("years, published", FIGURE_4.items())
def test_zero_coupon_yields_of_may_9_2006(curve, years, published):
    ours = curve.loc["2006-05-09", f"SVENY{years:02d}"]
    # 0.01 is the rounding (0.005) and about as much again for reading a line. The Fed uses the same
    # method and has not revised this day. The curves of the days before and after fail this.
    assert ours == pytest.approx(published, abs=0.01)


def test_shape_of_the_curve_on_may_9_2006(curve):
    """GSW, page 21: yields first decline slightly, then turn up, and eventually turn down."""
    day = curve.loc["2006-05-09"].to_numpy()
    low, high = day[:10].argmin(), day.argmax()
    assert 0 < low < high < len(day) - 1


# GSW, page 19: how far out the estimates go, and from which day. Page 24: the data start on
# June 14, 1961. Dates, so they have to match exactly.
@pytest.mark.parametrize(
    "years, first_day",
    [
        (7, "1961-06-14"),
        (10, "1971-08-16"),
        (15, "1971-11-15"),
        (20, "1981-07-02"),
        (30, "1985-11-25"),
    ],
)
def test_first_day_of_each_maturity(curve, years, first_day):
    assert curve[f"SVENY{years:02d}"].first_valid_index() == pd.Timestamp(first_day)


def test_repo_spike_of_september_17_2019(repo):
    """OFR, Figure 1 (page 1): the label of the spike, "Sept. 17, 2019: 3.06%"."""
    day = repo.loc["2019-09-17"]
    ours = day["Tri_Party_Overnight_Average_Rate"] - day["target_midpoint"]
    # The paper averages new overnight repos backed by Treasuries, from confidential data. The public
    # series has overnight and open repos with any collateral, so allow 0.2 points. The target range
    # was 2.00 to 2.25 that day, so check the midpoint by itself: 0.2 is too wide to catch it.
    assert day["target_midpoint"] == pytest.approx(2.125)
    assert ours == pytest.approx(3.06, abs=0.2)


def test_reserves_in_october_2014(repo):
    """OFR, page 7: "In October 2014, reserves stood at a high of roughly $2.8 trillion"."""
    ours = repo.loc["2014-10-01", "TOTRESNS"] / 1000  # billions to trillions
    assert ours == pytest.approx(2.8, abs=0.05)  # the published number has one decimal


@pytest.fixture(scope="module")
def volume_change(repo):
    """Daily change, in percent, of tri-party, DVP and GCF transaction volume together."""
    markets = ["REPO_TRI_TV_TOT_P", "REPO_DVP_TV_TOT_P", "REPO_GCF_TV_TOT_P"]
    return repo[markets].dropna().sum(axis=1).pct_change() * 100


# OFR, page 13, on the total volume of the three markets. The public volumes are close to the paper's
# confidential ones but not the same, and the OFR revises them.
def test_usual_change_in_repo_volume(volume_change):
    """The average (0.11%) and standard deviation (2.47%), December 2019 to July 2022."""
    usual = volume_change.loc["2019-12-01":"2022-07-31"]
    assert usual.mean() == pytest.approx(0.11, abs=0.05)
    assert usual.std() == pytest.approx(2.47, abs=0.05)
