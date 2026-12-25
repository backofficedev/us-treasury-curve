from chartbook.env import get_project_root

BASE_DIR = get_project_root()
OUTPUT_DIR = BASE_DIR / "_output"
DATA_DIR = BASE_DIR / "_data"
# The data window is committed here, not read from .env: two people with
# different .env files who build the same commit must get the same bytes.
START_DATE = "2000-01-01"
END_DATE = "2025-12-31"

import pandas as pd
import plotly.graph_objects as go
import pull_public_repo_data
from plotly.subplots import make_subplots

##################################
## Format series
##################################

df = pull_public_repo_data.load_all(data_dir=DATA_DIR)
df = df.loc[START_DATE:, :]

df["target_midpoint"] = (df["DFEDTARU"] + df["DFEDTARL"]) / 2
df["SOFR_less_IORB"] = df["SOFR"] - df["Gen_IORB"]

df["Fed Balance Sheet over GDP"] = df["WALCL"] / df["GDP"].ffill()
df["Tri-Party less Fed ON_RRP Rate"] = (
    df["REPO-TRI_AR_OO-P"] - df["RRPONTSYAWARD"]
) * 100
df["Tri-Party Rate Less Fed Funds Upper Limit"] = (
    df["REPO-TRI_AR_OO-P"] - df["DFEDTARU"]
) * 100
df["Tri-Party Rate Less Fed Funds Midpoint"] = (
    df["REPO-TRI_AR_OO-P"] - (df["DFEDTARU"] + df["DFEDTARL"]) / 2
) * 100

df["net_fed_repo"] = (
    df["RPONTSYD"] - df["RRPONTSYD"]
) / 1000  # Fed Repo minus reverse repo volume
df["Total Reserves over Currency"] = (
    df["TOTRESNS"] / df["CURRCIR"]
)  # total reserves among depository institutions vs currency in circulation
df["Total Reserves over GDP"] = df["TOTRESNS"] / df["GDP"].ffill()

df["SOFR_extended_with_Triparty"] = df["SOFR"].fillna(df["REPO-TRI_AR_OO-P"])

new_labels = {
    "REPO-TRI_AR_OO-P": "Tri-Party Overnight Average Rate",
    "RRPONTSYAWARD": "ON-RRP Facility Rate",
    "Gen_IORB": "Interest on Reserves",
    "DFEDTARU": "Fed Funds Target Upper",
    "DFEDTARL": "Fed Funds Target Lower",
}
df = df.rename(columns=new_labels)

## Rates Relative to Fed Funds Target Midpoint
df_norm = pd.DataFrame().reindex_like(df[["target_midpoint"]])
df_norm[["target_midpoint"]] = 0

for s in [
    "Fed Funds Target Upper",
    "Fed Funds Target Lower",
    "Tri-Party Overnight Average Rate",
    "EFFR",
    "target_midpoint",
    "Interest on Reserves",
    "ON-RRP Facility Rate",
    "SOFR",
    "SOFR_extended_with_Triparty",
    "FNYR-BGCR-A",
    "FNYR-TGCR-A",
]:
    df_norm[s] = df[s] - df["target_midpoint"]


## Other columns that need to be included
cols = [
    "Total Reserves over Currency",
    "Total Reserves over GDP",
    "Fed Balance Sheet over GDP",
]
for col in cols:
    df_norm[col] = df[col]

df_formatted = df.copy()
df_norm_formatted = df_norm.copy()
df_formatted.columns = df.columns.str.replace("-", "_").str.replace(" ", "_")
df_norm_formatted.columns = df_norm.columns.str.replace("-", "_").str.replace(" ", "_")

col_name_to_short_name = {
    # "GDP": "",
    # "CPIAUCNS": "",
    # "GDPC1": "",
    # "DPCREDIT": "",
    # "EFFR": "",
    # "OBFR": "",
    # "SOFR": "",
    # "IORR": "",
    # "IOER": "",
    # "IORB": "",
    "Fed_Funds_Target_Upper": "Fed Funds Target Upper",
    "Fed_Funds_Target_Lower": "Fed Funds Target Lower",
    # "WALCL": "",
    # "TOTRESNS": "",
    # "TREAST": "",
    # "CURRCIR": "",
    # "GFDEBTN": "",
    # "WTREGEN": "",
    "ON_RRP_Facility_Rate": "ON-RRP Facility Rate",
    # "RRPONTSYD": "",
    # "RPONTSYD": "",
    # "WSDONTL": "",
    "Interest_on_Reserves": "Interest on Reserves",
    # "ONRRP_CTPY_LIMIT": "",
    # "ONRP_AGG_LIMIT": "",
    # "Tri_Party_Overnight_Average_Rate": "",
    # "REPO_TRI_TV_OO_P": "",
    # "REPO_TRI_TV_TOT_P": "",
    # "REPO_DVP_AR_OO_P": "",
    # "REPO_DVP_TV_OO_P": "",
    # "REPO_DVP_TV_TOT_P": "",
    # "REPO_DVP_OV_TOT_P": "",
    # "REPO_GCF_AR_OO_P": "",
    # "REPO_GCF_TV_OO_P": "",
    # "REPO_GCF_TV_TOT_P": "",
    # "FNYR_BGCR_A": "",
    # "FNYR_TGCR_A": "",
    # "target_midpoint": "",
    # "SOFR_less_IORB": "",
    "Fed_Balance_Sheet_over_GDP": "Fed Balance Sheet / GDP",
    # "Tri_Party_less_Fed_ON_RRP_Rate": "",
    # "Tri_Party_Rate_Less_Fed_Funds_Upper_Limit": "",
    # "Tri_Party_Rate_Less_Fed_Funds_Midpoint": "",
    # "net_fed_repo": "",
    # "Total_Reserves_over_Currency": "",
    "Total_Reserves_over_GDP": "Total Reserves / GDP",
    "SOFR_extended_with_Triparty": "SOFR (extended with Tri-Party)",
}
df_formatted.index.name = "date"
df_norm_formatted.index.name = "date"

filepath = DATA_DIR / "repo_public.parquet"
df_formatted.to_parquet(filepath)
filepath = DATA_DIR / "repo_public.xlsx"
df_formatted.to_excel(filepath)

filepath = DATA_DIR / "repo_public_relative_fed.parquet"
df_norm_formatted.to_parquet(filepath)

filepath = DATA_DIR / "repo_public_relative_fed.xlsx"
df_norm_formatted.to_excel(filepath)

df = df_formatted.rename(columns=col_name_to_short_name)
df_norm = df_norm_formatted.rename(columns=col_name_to_short_name)

##################################
## Chart Unnormalized spikes
##################################

fig = make_subplots()
fig.add_trace(
    go.Scatter(
        x=df.index,
        y=df["Fed Funds Target Lower"],
        name="Fed Funds Target Lower",
        mode="lines",
        line=dict(color="rgba(0, 0, 255, 0.08)"),
    )
)
fig.add_trace(
    go.Scatter(
        x=df.index,
        y=df["Fed Funds Target Upper"],
        name="Fed Funds Target Upper",
        mode="lines",
        fill="tonexty",
        fillcolor="rgba(0, 0, 255, 0.08)",
        line=dict(color="rgba(0, 0, 255, 0.08)"),
    )
)
fig.add_trace(
    go.Scatter(
        x=df.index,
        y=df["SOFR (extended with Tri-Party)"],
        name="SOFR (extended with Tri-Party)",
        mode="lines",
    )
)
fig.add_trace(
    go.Scatter(
        x=df.index,
        y=df["EFFR"],
        name="EFFR",
        mode="lines",
    )
)
# # Add range slider
# fig.update_layout(
#     xaxis=dict(
#         rangeselector=dict(
#             buttons=list([
#                 dict(count=1,
#                      label="1m",
#                      step="month",
#                      stepmode="backward"),
#                 dict(count=6,
#                      label="6m",
#                      step="month",
#                      stepmode="backward"),
#                 dict(count=1,
#                      label="YTD",
#                      step="year",
#                      stepmode="todate"),
#                 dict(count=1,
#                      label="1y",
#                      step="year",
#                      stepmode="backward"),
#                 dict(step="all")
#             ])
#         ),
#         rangeslider=dict(
#             visible=True
#         ),
#         type="date"
#     )
# )

start_date = "2015-01-01"
end_date = pd.Timestamp(END_DATE).strftime("%Y-%m-%d")
fig.update_xaxes(type="date", range=[start_date, end_date])
fig.update_layout(title_text="Repo Rates and the Fed Funds Rate")
fig.update_yaxes(title_text="Percent")
fig.write_html(OUTPUT_DIR / "repo_rates.html", div_id="chart")

##################################
## Normalized repo rates plot
##################################

_df = df_norm.loc["2014-Aug":, :].copy()

fig = make_subplots()
# Add traces
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["Fed Funds Target Lower"],
        name="Fed Funds Target Lower",
        mode="lines",
        line=dict(color="rgba(0, 0, 255, 0.08)"),
    )
)
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["Fed Funds Target Upper"],
        name="Fed Funds Target Upper",
        mode="lines",
        fill="tonexty",
        fillcolor="rgba(0, 0, 255, 0.08)",
        line=dict(color="rgba(0, 0, 255, 0.08)"),
    )
)
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["SOFR (extended with Tri-Party)"],
        name="SOFR (extended with Tri-Party)",
        mode="lines",
    )
)
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["EFFR"],
        name="EFFR",
        mode="lines",
    )
)

# layout = go.Layout(
#     yaxis=dict(
#         range=[date_start, date_end]
#     ),
#     xaxis=dict(
#         range=[-0.2, 0.3]
#     )
# )
start_date = "2015-01-01"
end_date = pd.Timestamp(END_DATE).strftime("%Y-%m-%d")
fig.update_xaxes(type="date", range=[start_date, end_date])
fig.update_yaxes(range=[-0.2, 0.2])
fig.update_layout(title_text="Rates Relative to Fed Funds Target Midpoint")
fig.update_yaxes(title_text="Percent Less Midpoint")
fig.write_html(OUTPUT_DIR / "repo_rates_normalized.html", div_id="chart")


##################################
## Normalized plot with GDP line
##################################

_df = df_norm.loc["2016-Jan":, :]

fig = make_subplots(specs=[[{"secondary_y": True}]])
# Add traces
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["Fed Funds Target Lower"],
        name="Fed Funds Target Lower (left)",
        mode="lines",
        line=dict(color="rgba(0, 0, 255, 0.08)"),
    ),
    secondary_y=False,
)
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["Fed Funds Target Upper"],
        name="Fed Funds Target Upper (left)",
        mode="lines",
        fill="tonexty",
        fillcolor="rgba(0, 0, 255, 0.08)",
        line=dict(color="rgba(0, 0, 255, 0.08)"),
    ),
    secondary_y=False,
)
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["SOFR (extended with Tri-Party)"],
        name="SOFR (extended with Tri-Party) (left)",
        mode="lines",
    ),
    secondary_y=False,
)
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["Interest on Reserves"],
        name="Interest on Reserves (left)",
        mode="lines",
    ),
    secondary_y=False,
)
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["ON-RRP Facility Rate"],
        name="ON-RRP Facility Rate (left)",
        mode="lines",
    ),
    secondary_y=False,
)
# fig.update_yaxes(range=[0.2, 0.2])
fig.add_trace(
    go.Scatter(
        x=_df.index,
        y=_df["Fed Balance Sheet / GDP"],
        name="Fed Balance Sheet / GDP (right)",
        mode="lines",
    ),
    secondary_y=True,
)
# layout = go.Layout(
#     yaxis=dict(
#         range=[date_start, date_end]
#     ),
#     xaxis=dict(
#         range=[-0.2, 0.3]
#     )
# )
start_date = "2016-01-01"
end_date = pd.Timestamp(END_DATE).strftime("%Y-%m-%d")
fig.update_xaxes(type="date", range=[start_date, end_date])
# fig.update_yaxes(range=[0.2, 0.2])
fig.update_layout(
    title_text="Rates Relative to Fed Funds Target Midpoint against Fed Balance Sheet"
)
fig.update_yaxes(title_text="Percent Less Midpoint", secondary_y=False)
fig.update_yaxes(title_text="Ratio", secondary_y=True)
fig.write_html(
    OUTPUT_DIR / "repo_rates_normalized_w_balance_sheet.html", div_id="chart"
)
