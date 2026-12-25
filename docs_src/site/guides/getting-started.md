# Getting Started

You need git and [uv](https://docs.astral.sh/uv/).

```console
git clone https://github.com/backofficedev/us-treasury-curve.git
cd us-treasury-curve
uv run chartbook run
```

This downloads the data, draws the charts, runs the notebooks and builds this site.
Open `docs/index.html` in a browser to see it.

`uv run pytest` compares the result with published numbers, and
`uv run chartbook snapshot` saves it for other pipelines, such as
[treasury-rate-forecasts](https://github.com/backofficedev/treasury-rate-forecasts).

You do not need an API key. See [Data Sources](../data-sources.md).
