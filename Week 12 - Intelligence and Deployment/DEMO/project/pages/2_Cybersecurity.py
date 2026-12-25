"""
pages/2_Cybersecurity.py - the Cybersecurity domain: security flaws found in space software.
"""

import altair as alt
import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.records import get_all_records
from app_model.session import require_login
from app_model.tabs import show_ai_tab, show_data_tab, show_manage_tab

st.set_page_config(page_title="Cybersecurity", layout="wide")
require_login()

# ---- Settings ------------------------------------------------------------------

TABLE = "cybersecurity"         # the database table with the security flaws
MAIN_COLOR = "#6C8CF5"
SEVERITY_COLORS = {"Low": "#1FA37F", "Medium": "#6C8CF5", "High": "#D98A1F", "Critical": "#E5484D"}


# ---- The Dashboard tab -----------------------------------------------------------

def show_dashboard(df):
    st.caption("Security flaws found in software used for space missions. A flaw is a weakness someone found, "
               "not an attack. Source: National Vulnerability Database (NVD).")

    # prepare the columns the charts need
    df["date"] = pd.to_datetime(df["date"], errors="coerce")       # text -> real dates (bad dates become empty)
    df = df.dropna(subset=["date", "score"])
    df = df[df["severity"].isin(SEVERITY_COLORS)]

    if df.empty:
        st.info("The database is empty. Run `python load_data.py` in the terminal first.")
        return

    # filters
    levels = [name for name in SEVERITY_COLORS if name in set(df["severity"])]
    first_day, last_day = df["date"].min().date(), df["date"].max().date()

    f1, f2, f3 = st.columns([1, 2, 1], vertical_alignment="bottom")
    dates = f1.date_input("Dates", (first_day, last_day), min_value=first_day, max_value=last_day)
    chosen_levels = f2.multiselect("Severity", levels, default=levels)
    only_critical = f3.checkbox("Critical only")

    if len(dates) < 2:                 # the user has picked the first date but not the second yet
        st.info("Pick an end date.")
        return

    df = df[df["date"].dt.date.between(dates[0], dates[1])]
    df = df[df["severity"].isin(chosen_levels)]
    if only_critical:
        df = df[df["critical"] == 1]

    if df.empty:
        st.warning("No flaws match these filters.")
        return

    # headline numbers
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Flaws found", len(df), border=True)
    c2.metric("Worst score", f"{df['score'].max():.1f} / 10", border=True)
    c3.metric("Average score", f"{df['score'].mean():.1f} / 10", border=True)
    c4.metric("Critical", int((df["critical"] == 1).sum()), border=True)

    # charts: every severity keeps the same colour in every chart
    severity_color = alt.Color("severity:N", title="Severity",
                               scale=alt.Scale(domain=levels, range=[SEVERITY_COLORS[name] for name in levels]))

    left, right = st.columns([2, 1])

    with left.container(border=True):
        st.subheader("When was it found, and how bad is it?")
        st.caption("Each dot is one flaw. Further right is newer, higher up is more serious.")
        scatter = alt.Chart(df).mark_circle(size=70, opacity=0.75).encode(
            x=alt.X("date:T", title="Date published"),
            y=alt.Y("score:Q", title="Severity score (0 to 10)", scale=alt.Scale(domain=[0, 10])),
            color=severity_color.legend(orient="top"),
            tooltip=[
                alt.Tooltip("software:N", title="Software"),
                alt.Tooltip("cve_id:N", title="ID"),
                alt.Tooltip("date:T", title="Published", format="%d %b %Y"),
                alt.Tooltip("score:Q", title="Score"),
                alt.Tooltip("severity:N", title="Severity"),
            ],
        )
        st.altair_chart(scatter.properties(height=360))

    with right.container(border=True):
        st.subheader("How serious are they?")
        st.caption("Medium starts at a score of 4, High at 7, Critical at 9.")
        counts = df["severity"].value_counts().rename_axis("severity").reset_index(name="flaws")
        base = alt.Chart(counts).encode(
            x=alt.X("severity:N", title=None, sort=levels, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("flaws:Q", title="Flaws", axis=alt.Axis(tickMinStep=1, format="d")),
            tooltip=[alt.Tooltip("severity:N", title="Severity"), alt.Tooltip("flaws:Q", title="Flaws")],
        )
        bars = base.mark_bar(size=48, cornerRadiusEnd=4).encode(color=severity_color.legend(None))
        labels = base.mark_text(dy=-10, color="#E8ECF8", fontSize=14).encode(text="flaws:Q")
        st.altair_chart((bars + labels).properties(height=360))

    left, right = st.columns(2)

    with left.container(border=True):
        st.subheader("Are more being found?")
        st.caption("Flaws published per year. More flaws can also mean more people are looking for them.")
        years = df["date"].dt.year
        all_years = range(years.min(), years.max() + 1)             # so years with no flaws show as 0
        yearly = years.value_counts().reindex(all_years, fill_value=0).rename_axis("year").reset_index(name="flaws")
        chart = alt.Chart(yearly).mark_bar(color=MAIN_COLOR, cornerRadiusEnd=4).encode(
            x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("flaws:Q", title="Flaws", axis=alt.Axis(tickMinStep=1, format="d")),
            tooltip=[alt.Tooltip("year:O", title="Year"), alt.Tooltip("flaws:Q", title="Flaws")],
        )
        st.altair_chart(chart.properties(height=340))

    with right.container(border=True):
        st.subheader("Which software has the most?")
        st.caption("The 10 programs with the most flaws in this data.")
        top10 = df["software"].value_counts().head(10).rename_axis("software").reset_index(name="flaws")
        base = alt.Chart(top10).encode(
            x=alt.X("flaws:Q", title="Flaws", axis=alt.Axis(tickMinStep=1, format="d")),
            y=alt.Y("software:N", title=None, sort=None),
            tooltip=[alt.Tooltip("software:N", title="Software"), alt.Tooltip("flaws:Q", title="Flaws")],
        )
        bars = base.mark_bar(color=MAIN_COLOR, cornerRadiusEnd=4)
        labels = base.mark_text(align="left", dx=6, color="#E8ECF8").encode(text="flaws:Q")
        st.altair_chart((bars + labels).properties(height=340))


# ---- The page: one tab for each job ------------------------------------------------

st.title("Cybersecurity")
conn = connect_database()

dashboard_tab, data_tab, manage_tab, ai_tab = st.tabs(["Dashboard", "Data", "Manage", "Ask AI"])

with dashboard_tab:
    show_dashboard(get_all_records(conn, TABLE))
with data_tab:
    show_data_tab(conn, TABLE)
with manage_tab:
    show_manage_tab(conn, TABLE)
with ai_tab:
    show_ai_tab(conn, TABLE)

conn.close()
