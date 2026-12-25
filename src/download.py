"""Download data over the web, and fall back to a copy kept in this repository.

A tutorial has to work for everyone, on every day, so each pull tries in order:

1. FRED's API, if you set FRED_API_KEY (in your environment or in `.env`).
2. The source's public download, which needs no key.
3. The copy in `builtin_data/`, with a warning that says so.

Each download is tried a few times first, because these servers are sometimes slow.
"""

import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from io import StringIO

import pandas as pd
import requests
from chartbook.env import get, get_project_root

BUILTIN_DIR = get_project_root() / "builtin_data"
FRED_API = "https://api.stlouisfed.org/fred/series/observations"
FRED_PUBLIC = "https://fred.stlouisfed.org/graph/fredgraph.csv"

TRIES = 3
WAIT = 1  # seconds before the second try; doubles each time
TIMEOUT = (5, 30)  # seconds to connect, and seconds without an answer after that
WORKERS = 4  # FRED series downloaded at once


class DownloadError(Exception):
    """A download that failed on every try."""


def warn(message):
    """Raise a warning that stands on its own lines, without the file and line it came from."""
    usual = warnings.formatwarning
    warnings.formatwarning = lambda text, *args, **kwargs: f"\n*** WARNING: {text}\n\n"
    try:
        warnings.warn(message, stacklevel=2)
    finally:
        warnings.formatwarning = usual


def say(message):
    """Print where the data came from. doit hides what a task prints, but not on stderr."""
    print(message, file=sys.stderr)


def fetch(url, params=None):
    """Return the response for `url`, trying again after a failure that may pass."""
    # The messages here name the address without its parameters: one of them may be an API key
    for attempt in range(TRIES):
        if attempt:
            time.sleep(WAIT * 2 ** (attempt - 1))
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT)
        except requests.RequestException as error:
            problem = type(error).__name__
            continue
        if response.ok:
            return response
        problem = f"HTTP {response.status_code}"
        if response.status_code < 500 and response.status_code not in (408, 429):
            break  # a bad key or a wrong name: asking again gives the same answer
    raise DownloadError(f"{url}: {problem}") from None


def _fred_api(series_id, start, end, api_key):
    params = {
        "series_id": series_id,
        "observation_start": start,
        "observation_end": end,
        "api_key": api_key,
        "file_type": "json",
    }
    rows = fetch(FRED_API, params).json()["observations"]
    return pd.DataFrame(rows, columns=["date", "value"])


def _fred_public(series_id, start, end):
    text = fetch(FRED_PUBLIC, {"id": series_id, "cosd": start, "coed": end}).text
    return pd.read_csv(StringIO(text), names=["date", "value"], header=0, dtype=str)


def _fred_frame(series_ids, read):
    """One column per series, on the union of their dates."""

    def one(series_id):
        try:
            rows = read(series_id)
            dates = pd.to_datetime(rows["date"], format="%Y-%m-%d")
            values = pd.to_numeric(rows["value"].replace(".", None)).astype("float64")
        except (KeyError, TypeError, ValueError) as error:
            raise DownloadError(f"FRED sent something unreadable for {series_id}") from error
        if values.notna().sum() == 0:
            raise DownloadError(f"FRED sent no values for {series_id}")
        return pd.Series(values.to_numpy(), index=pd.DatetimeIndex(dates), name=series_id)

    with ThreadPoolExecutor(WORKERS) as pool:
        futures = [pool.submit(one, series_id) for series_id in series_ids]
        try:
            columns = [future.result() for future in futures]
        except DownloadError:
            pool.shutdown(cancel_futures=True)  # one failure is enough: do not mix sources
            raise
    frame = pd.concat(columns, axis=1).sort_index()
    frame.index.name = "DATE"
    return frame


def fred(series_ids, start, end):
    """Download FRED series: with your key if you set one, else (or if that fails) without."""
    series_ids = list(series_ids)
    api_key = get("FRED_API_KEY", default=None)
    if api_key:
        try:
            frame = _fred_frame(series_ids, lambda s: _fred_api(s, start, end, api_key))
            say(f"Downloaded {len(series_ids)} FRED series with your FRED_API_KEY.")
            return frame
        except DownloadError as error:
            warn(f"FRED_API_KEY did not work ({error}).\n    Trying FRED's public download.")
    frame = _fred_frame(series_ids, lambda s: _fred_public(s, start, end))
    say(f"Downloaded {len(series_ids)} FRED series from FRED's public download.")
    return frame


def or_builtin(download, name):
    """Return `download()`, or `builtin_data/<name>` with a warning if it fails."""
    try:
        return download()
    except DownloadError as error:
        warn(
            f"USING BUILT-IN DATA from builtin_data/{name}\n"
            f"    The download failed ({error}).\n"
            "    This copy is fine for the tutorial, but it may be out of date.\n"
            '    To try again later, see "Where the data comes from" in README.md.'
        )
        return pd.read_parquet(BUILTIN_DIR / name)


def save_builtin(frame, name):
    """Replace the copy that `or_builtin` falls back to."""
    BUILTIN_DIR.mkdir(exist_ok=True)
    frame.to_parquet(BUILTIN_DIR / name, compression="zstd")
