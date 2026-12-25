"""Tests of the download order: your key, the public download, the built-in copy. No network."""

import download
import pandas as pd
import pytest
import requests

CSV = "observation_date,{0}\n2020-01-01,1.5\n2020-02-01,\n2020-03-01,2.5\n"
KEY = "not-a-real-key"


class Response:
    def __init__(self, status_code=200, text="", json=None):
        self.status_code, self.text, self._json = status_code, text, json
        self.ok = status_code < 400

    def json(self):
        return self._json


@pytest.fixture
def web(monkeypatch):
    """Answer requests from `web.answer`, and record the addresses asked."""

    class Web:
        asked = []
        answer = None

    web = Web()
    web.asked = []

    def get(url, params=None, timeout=None):
        assert timeout, "a request without a timeout can hang the build"
        web.asked.append(url)
        result = web.answer(url, params or {})
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(download.requests, "get", get)
    monkeypatch.setattr(download.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(download, "get", lambda name, default=None: None)
    return web


def use_key(monkeypatch):
    monkeypatch.setattr(download, "get", lambda name, default=None: KEY)


def public(url, params):
    return Response(text=CSV.format(params["id"]))


def api(url, params):
    if url == download.FRED_PUBLIC:
        return public(url, params)
    rows = [("2020-01-01", "1.5"), ("2020-02-01", "."), ("2020-03-01", "2.5")]
    return Response(json={"observations": [{"date": d, "value": v} for d, v in rows]})


def test_no_key_uses_the_public_download(web):
    web.answer = public
    frame = download.fred(["GDP", "UNRATE"], "2020-01-01", "2020-12-31")
    assert set(web.asked) == {download.FRED_PUBLIC}
    assert list(frame.columns) == ["GDP", "UNRATE"]
    assert frame.index.name == "DATE"
    assert frame["GDP"].isna().tolist() == [False, True, False]


def test_a_key_uses_the_api_and_gives_the_same_table(web, monkeypatch):
    web.answer = public
    expected = download.fred(["GDP"], "2020-01-01", "2020-12-31")
    web.asked.clear()
    use_key(monkeypatch)
    web.answer = api
    pd.testing.assert_frame_equal(download.fred(["GDP"], "2020-01-01", "2020-12-31"), expected)
    assert set(web.asked) == {download.FRED_API}


def test_a_refused_key_falls_back_to_the_public_download_without_showing_the_key(web, monkeypatch):
    use_key(monkeypatch)
    web.answer = lambda url, params: Response(400) if url == download.FRED_API else public(url, params)
    with pytest.warns(UserWarning, match="FRED_API_KEY did not work") as caught:
        frame = download.fred(["GDP"], "2020-01-01", "2020-12-31")
    assert len(frame) == 3
    assert web.asked == [download.FRED_API, download.FRED_PUBLIC], "a refused key is not retried"
    assert KEY not in str(caught[0].message)


def test_a_brief_failure_is_retried(web):
    answers = iter([requests.ConnectionError("down"), Response(503), Response(text=CSV.format("GDP"))])
    web.answer = lambda url, params: next(answers)
    assert len(download.fred(["GDP"], "2020-01-01", "2020-12-31")) == 3
    assert len(web.asked) == 3


@pytest.mark.parametrize(
    "answer",
    [
        requests.ConnectionError("down"),
        requests.Timeout("slow"),
        Response(503),
        Response(text="<!DOCTYPE html><html>Down for maintenance</html>"),
        Response(text="observation_date,GDP\n"),
    ],
    ids=["offline", "timeout", "server error", "a web page", "no rows"],
)
def test_the_built_in_copy_is_the_last_resort_and_says_so(web, monkeypatch, tmp_path, answer):
    monkeypatch.setattr(download, "BUILTIN_DIR", tmp_path / "builtin_data")
    copy = pd.DataFrame({"GDP": [1.0]}, index=pd.DatetimeIndex(["2020-01-01"], name="DATE"))
    download.save_builtin(copy, "fred.parquet")
    web.answer = lambda url, params: answer
    with pytest.warns(UserWarning, match="USING BUILT-IN DATA"):
        frame = download.or_builtin(
            lambda: download.fred(["GDP"], "2020-01-01", "2020-12-31"), "fred.parquet"
        )
    pd.testing.assert_frame_equal(frame, copy)


def test_a_build_says_where_the_data_came_from(web, capsys):
    web.answer = public
    download.fred(["GDP"], "2020-01-01", "2020-12-31")
    assert "from FRED's public download" in capsys.readouterr().err
