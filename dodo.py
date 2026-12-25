"""Run or update the project. This file uses the `doit` Python package. It works
like a Makefile, but is Python-based

"""

#######################################
## Configuration and Helpers for PyDoit
#######################################
## Make sure the src folder is in the path
import sys

sys.path.insert(1, "./src/")

import shutil
from os import environ, getcwd, path
from pathlib import Path

from colorama import Fore, Style, init

## Custom reporter: Print PyDoit Text in Green
# This is helpful because some tasks write to sterr and pollute the output in
# the console. I don't want to mute this output, because this can sometimes
# cause issues when, for example, LaTeX hangs on an error and requires
# presses on the keyboard before continuing. However, I want to be able
# to easily see the task lines printed by PyDoit. I want them to stand out
# from among all the other lines printed to the console.
from doit.reporter import ConsoleReporter
from chartbook import assets, data
from chartbook.env import get_project_root

try:
    in_slurm = environ["SLURM_JOB_ID"] is not None
except:
    in_slurm = False


class GreenReporter(ConsoleReporter):
    def write(self, stuff, **kwargs):
        doit_mark = stuff.split(" ")[0].ljust(2)
        task = " ".join(stuff.split(" ")[1:]).strip() + "\n"
        output = (
            Fore.GREEN
            + doit_mark
            + f" {path.basename(getcwd())}: "
            + task
            + Style.RESET_ALL
        )
        self.outstream.write(output)


if not in_slurm:
    DOIT_CONFIG = {
        "reporter": GreenReporter,
        # other config here...
        # "cleanforget": True, # Doit will forget about tasks that have been cleaned.
        "backend": "sqlite3",
        "dep_file": "./.doit-db.sqlite",
    }
else:
    DOIT_CONFIG = {"backend": "sqlite3", "dep_file": "./.doit-db.sqlite"}
init(autoreset=True)


BASE_DIR = get_project_root()
DATA_DIR = BASE_DIR / "_data"
BUILTIN_DIR = BASE_DIR / "builtin_data"  # what a pull uses when its download fails
OUTPUT_DIR = BASE_DIR / "_output"

# Where a declared dataframe or chart lives is stated once, in chartbook.toml.
# data.path("name") reads a dataframe's path from there, and
# assets.path("chart/name") a chart's (they are the Python forms of the
# `chartbook path dataframe/name` and `chartbook path chart/name` commands), so the
# targets below cannot drift from the manifest. Files the manifest does not
# declare are still spelled out by hand.

## Helpers for handling Jupyter Notebook tasks
environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"
# Write each Plotly chart as HTML too: without it, the notebook's HTML page has no charts
environ["PLOTLY_RENDERER"] = "plotly_mimetype+notebook_connected"


# fmt: off
## Helper functions for automatic execution of Jupyter notebooks
def jupyter_execute_notebook(notebook_path):
    return f'jupyter nbconvert --log-level=ERROR --ExecutePreprocessor.extra_arguments=--log-level=ERROR --execute --to notebook --ClearMetadataPreprocessor.enabled=True --inplace "{notebook_path}"'
def jupyter_to_html(notebook_path, output_dir=OUTPUT_DIR):
    return f'jupyter nbconvert --log-level=ERROR --to html --output-dir="{output_dir}" "{notebook_path}"'
# fmt: on


def copy_file(origin_path, destination_path, mkdir=True):
    """Create a Python action for copying a file."""

    def _copy_file():
        origin = Path(origin_path)
        dest = Path(destination_path)
        if mkdir:
            dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, dest)

    return _copy_file


def delete_file(file_path):
    """Create a Python action for deleting a file."""

    def _delete_file():
        path = Path(file_path)
        if path.exists():
            path.unlink()

    return _delete_file


##################################
## Begin rest of PyDoit tasks here
##################################


def _make_folders():
    """The data and output folders, made in Python: Windows has no `mkdir -p`."""
    for folder in (DATA_DIR, OUTPUT_DIR):
        Path(folder).mkdir(parents=True, exist_ok=True)


def task_config():
    """Create empty directories for data and output if they don't exist"""
    return {
        "actions": [_make_folders],
        "targets": [DATA_DIR, OUTPUT_DIR],
        "uptodate": [True],
        "clean": [],
    }


def task_pull():
    """Pull data from external sources"""
    yield {
        "name": "fred",
        "doc": "Pull data from FRED",
        "actions": [
            "ipython ./src/pull_fred.py",
        ],
        "targets": [DATA_DIR / "fred.parquet"],
        "file_dep": [
            "./src/pull_fred.py",
            "./src/download.py",
            BUILTIN_DIR / "fred.parquet",
        ],
        "clean": [],
    }
    yield {
        "name": "ofr",
        "doc": "Pull data from OFR API",
        "actions": [
            "ipython ./src/pull_ofr_api_data.py",
        ],
        "targets": [DATA_DIR / "ofr_public_repo_data.parquet"],
        "file_dep": [
            "./src/pull_ofr_api_data.py",
            "./src/download.py",
            BUILTIN_DIR / "ofr_public_repo_data.parquet",
        ],
        "clean": [],
    }
    yield {
        "name": "fed_yield_curve",
        "doc": "Pull Fed yield curve data",
        "actions": [
            "ipython ./src/load_fed_yield_curve.py",
        ],
        "targets": [data.path("fed_yield_curve")],
        "file_dep": [
            "./src/load_fed_yield_curve.py",
            "./src/download.py",
            BUILTIN_DIR / "fed_yield_curve.parquet",
        ],
        "clean": [],
    }


def task_build_duckdb():
    """Put the Fed yield curve into a DuckDB file, for the query-backed dataframe"""
    return {
        "actions": ["ipython ./src/build_duckdb.py"],
        "file_dep": ["./src/build_duckdb.py", data.path("fed_yield_curve")],
        "targets": [DATA_DIR / "yield_curve.duckdb"],
        "clean": True,
    }


def task_claim_curve_at_end():
    """Write the numbers of the claim curve_at_end, from the Fed yield curve"""
    return {
        "actions": ["ipython ./src/claim_curve_at_end.py"],
        "file_dep": ["./src/claim_curve_at_end.py", data.path("fed_yield_curve")],
        # A claim's numbers are committed: a new build that moves them shows in git
        "targets": ["./claims/curve_at_end.toml"],
    }


# What src/pull_public_repo_data.py reads, and the scripts it reads it with
REPO_DATA = [
    "./src/pull_public_repo_data.py",
    "./src/pull_fred.py",
    "./src/pull_ofr_api_data.py",
    DATA_DIR / "fred.parquet",
    DATA_DIR / "ofr_public_repo_data.parquet",
]


def task_chart_repo_rates():
    """Chart repo rates against the federal funds target range"""
    file_dep = ["./src/chart_relative_repo_rates.py", *REPO_DATA]
    targets = [
        data.path("repo_public"),
        DATA_DIR / "repo_public.xlsx",
        DATA_DIR / "repo_public_relative_fed.parquet",
        DATA_DIR / "repo_public_relative_fed.xlsx",
        assets.path("chart/repo_rates"),
        OUTPUT_DIR / "repo_rates_normalized.html",
        OUTPUT_DIR / "repo_rates_normalized_w_balance_sheet.html",
    ]

    return {
        "actions": [
            "ipython ./src/chart_relative_repo_rates.py",
        ],
        "targets": targets,
        "file_dep": file_dep,
        "clean": True,
    }


def task_chart_yield_curve():
    """Chart the current yield curve"""
    file_dep = [
        "./src/load_fed_yield_curve.py",
        "./src/chart_yield_curve.py",
        data.path("fed_yield_curve"),
    ]
    targets = [
        DATA_DIR / "fed_yield_curve_current.parquet",
        DATA_DIR / "fed_yield_curve_current.xlsx",
        assets.path("chart/yield_curve_current"),
    ]

    return {
        "actions": [
            "ipython ./src/chart_yield_curve.py",
        ],
        "targets": targets,
        "file_dep": file_dep,
        "clean": True,
    }


notebook_tasks = {
    "01_repo_market_summary_ipynb": {
        "path": "./src/01_repo_market_summary_ipynb.py",
        "file_dep": REPO_DATA,
        "targets": [
            OUTPUT_DIR / "rates_relative_to_midpoint.png",
            OUTPUT_DIR / "repo_rate_spikes_and_relative_reserves_levels.png",
            OUTPUT_DIR / "is_spike.csv",
            DATA_DIR / "AR2024_SEC_4_2_Fed_Balance_Sheet_Repo.xlsx",
        ],
    },
    "02_term_premium_analysis_ipynb": {
        "path": "./src/02_term_premium_analysis_ipynb.py",
        "file_dep": ["./src/load_fed_yield_curve.py", data.path("fed_yield_curve")],
        "targets": [
            assets.path("chart/term_premium_10y_1y"),
            assets.path("chart/term_premium_10y_2y"),
            assets.path("chart/term_premium_10y_3y"),
            data.path("term_premium"),
            DATA_DIR / "term_premium.xlsx",
        ],
    },
}


# fmt: off
def task_run_notebooks():
    """Preps the notebooks for presentation format.
    Execute notebooks if the script version of it has been changed.
    """
    for notebook in notebook_tasks.keys():
        pyfile_path = Path(notebook_tasks[notebook]["path"])
        notebook_path = pyfile_path.with_suffix(".ipynb")
        task_config = {
            "name": notebook,
            "actions": [
                """python -c "import sys; from datetime import datetime; print(f'Start """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
                f'jupytext --to notebook --output "{notebook_path}" "{pyfile_path}"',
                jupyter_execute_notebook(notebook_path),
                jupyter_to_html(notebook_path),
                copy_file(notebook_path, OUTPUT_DIR / notebook_path.name),
                delete_file(notebook_path),
                """python -c "import sys; from datetime import datetime; print(f'End """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
            ],
            "file_dep": [
                pyfile_path,
                *notebook_tasks[notebook]["file_dep"],
            ],
            "targets": [
                OUTPUT_DIR / f"{notebook}.html",
                OUTPUT_DIR / notebook_path.name,
                *notebook_tasks[notebook]["targets"],
            ],
            "clean": True,
        }
        yield task_config
# fmt: on

sphinx_targets = [
    "./docs/index.html",
]


def task_train_term_premium_ar1():
    """Train the example model on the term premium dataframe"""
    return {
        "actions": [
            "ipython ./src/train_term_premium_ar1.py",
        ],
        # The dataframe it is trained on and the model it writes are both
        # declared in chartbook.toml, so both paths are asked for, not typed
        "file_dep": [
            "./src/train_term_premium_ar1.py",
            data.path("term_premium"),
        ],
        "targets": [
            assets.path("model/term_premium_ar1"),
            OUTPUT_DIR / "term_premium_ar1_metrics.json",
        ],
        "clean": True,
    }


def task_compile_sphinx_docs():
    """Compile Sphinx Docs"""
    file_dep = [
        "./README.md",
        "./chartbook.toml",
        "./claims/curve_at_end.toml",
        # What the site shows: dataframes, charts, notebooks and the model's scores
        data.path("fed_yield_curve"),
        data.path("repo_public"),
        data.path("term_premium"),
        DATA_DIR / "yield_curve.duckdb",  # the page of `yield_slopes` reads it
        assets.path("chart/repo_rates"),
        assets.path("chart/yield_curve_current"),
        assets.path("chart/term_premium_10y_1y"),
        assets.path("chart/term_premium_10y_2y"),
        assets.path("chart/term_premium_10y_3y"),
        *(OUTPUT_DIR / f"{notebook}.ipynb" for notebook in notebook_tasks),
        assets.path("model/term_premium_ar1"),
        OUTPUT_DIR / "term_premium_ar1_metrics.json",
        # The write-ups the site shows
        *sorted(path for path in Path("./docs_src").rglob("*") if path.is_file()),
    ]

    return {
        "actions": [
            "chartbook docs build -f",
        ],  # Use docs as build destination
        "targets": sphinx_targets,
        "file_dep": file_dep,
        "clean": True,
    }
