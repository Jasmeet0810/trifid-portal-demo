from pathlib import Path

import altair as alt
import streamlit as st

from answers import answer, by_platform, load, show, summary, trend

st.set_page_config(page_title="Campaign Dashboard", layout="wide")
st.title("Campaign Dashboard")
st.caption("Sample data from a ten-day campaign on four platforms.")

everything = load(Path(__file__).parent / "Trifid_Campaign_Demo.csv")
options = sorted(everything["Platform"].unique())
chosen = st.sidebar.multiselect("Platforms", options, default=options)
data = everything[everything["Platform"].isin(chosen)]
if data.empty:
    st.info("Pick at least one platform.")
    st.stop()

totals = summary(data)
labels = {
    "impressions": "Impressions",
    "clicks": "Clicks",
    "ctr": "Click rate",
    "cpc": "Cost per click",
    "conversion_rate": "Conversion rate",
}
for column, (metric, label) in zip(st.columns(len(labels)), labels.items()):
    big = totals[metric] >= 100_000
    column.metric(label, f"{totals[metric] / 1000:,.1f}K" if big else show(metric, totals[metric]))

st.subheader("Ask about the campaign")
question = st.text_input(
    "Your question", placeholder="Which platform had the best conversion rate?"
)
if question.strip():
    st.success(answer(question, data))

st.subheader("Over time")
st.write(trend(data, "impressions"))
daily = data.groupby("Date", as_index=False)[["Impressions", "Clicks"]].sum()
for column, name in zip(st.columns(2), ("Impressions", "Clicks")):
    column.altair_chart(
        alt.Chart(daily)
        .mark_line(point=True, strokeWidth=3)
        .encode(x=alt.X("Date:T", title=None), y=alt.Y(f"{name}:Q"), tooltip=["Date:T", name])
        .properties(height=280),
        width="stretch",
    )

st.subheader("By platform")
platforms = by_platform(data)
metric = st.selectbox("Compare", list(labels), format_func=labels.get, index=1)
st.altair_chart(
    alt.Chart(platforms)
    .mark_bar(cornerRadiusEnd=4)
    .encode(
        x=alt.X(f"{metric}:Q", title=labels[metric]),
        y=alt.Y("Platform:N", sort="-x", title=None),
        tooltip=["Platform", alt.Tooltip(f"{metric}:Q", format=",.2f")],
    )
    .properties(height=220),
    width="stretch",
)

with st.expander("See the data"):
    st.dataframe(data, hide_index=True)
st.caption("Built by [Jasmeet Kaur](https://jasmeet08.vercel.app)")
