"""
pages/1_Data_Science.py - the Data Science domain: asteroids passing Earth.
"""

import altair as alt
import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.records import get_all_records
from app_model.session import require_login
from app_model.tabs import show_ai_tab, show_data_tab, show_manage_tab

st.set_page_config(page_title="Data Science", layout="wide")
require_login()

# ---- Settings ------------------------------------------------------------------

TABLE = "records"         # the database table with the asteroids
MOON_KM = 384400          # average distance from Earth to the Moon
MAIN_COLOR = "#6C8CF5"
ORBIT_NAMES = {"APO": "Apollo", "ATE": "Aten", "AMO": "Amor"}
ORBIT_COLORS = {"Apollo": "#6C8CF5", "Aten": "#D98A1F", "Amor": "#1FA37F", "Other": "#8A93AD"}


# ---- The Dashboard tab -----------------------------------------------------------

def show_dashboard(df):
    st.caption("Asteroids that passed within 7.5 million km of Earth. Source: NASA JPL.")

    # prepare the columns the charts need
    df["time"] = pd.to_datetime(df["time"], errors="coerce")       # text -> real dates (bad dates become empty)
    df = df.dropna(subset=["time", "distance_km", "velocity_km_s"])
    df["orbit"] = df["orbit_class"].map(ORBIT_NAMES).fillna("Other")
    df["moon_distances"] = df["distance_km"] / MOON_KM             # 1 = as far away as the Moon

    if df.empty:
        st.info("The database is empty. Run `python load_data.py` in the terminal first.")
        return

    # filters
    orbits = [name for name in ORBIT_COLORS if name in set(df["orbit"])]
    first_day, last_day = df["time"].min().date(), df["time"].max().date()

    f1, f2, f3 = st.columns([1, 2, 1], vertical_alignment="bottom")
    dates = f1.date_input("Dates", (first_day, last_day), min_value=first_day, max_value=last_day)
    chosen_orbits = f2.multiselect("Orbit type", orbits, default=orbits)
    only_hazardous = f3.checkbox("Hazardous only")

    if len(dates) < 2:                 # the user has picked the first date but not the second yet
        st.info("Pick an end date.")
        return

    df = df[df["time"].dt.date.between(dates[0], dates[1])]
    df = df[df["orbit"].isin(chosen_orbits)]
    if only_hazardous:
        df = df[df["hazardous"] == 1]

    if df.empty:
        st.warning("No asteroids match these filters.")
        return

    # headline numbers
    closest = df.loc[df["distance_km"].idxmin()]       # the whole row of the closest asteroid
    fastest = df.loc[df["velocity_km_s"].idxmax()]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Flybys", len(df), border=True)
    c2.metric(f"Closest: {closest['name']}", f"{closest['distance_km']:,.0f} km", border=True)
    c3.metric(f"Fastest: {fastest['name']}", f"{fastest['velocity_km_s']:.1f} km/s", border=True)
    c4.metric("Potentially hazardous", int((df["hazardous"] == 1).sum()), border=True)

    # charts: every orbit type keeps the same colour in every chart
    orbit_color = alt.Color("orbit:N", title="Orbit type",
                            scale=alt.Scale(domain=orbits, range=[ORBIT_COLORS[name] for name in orbits]))

    left, right = st.columns([2, 1])

    with left.container(border=True):
        st.subheader("How close and how fast?")
        st.caption("Each dot is one asteroid. Further left is closer to Earth, higher up is faster.")
        scatter = alt.Chart(df).mark_circle(size=70, opacity=0.75).encode(
            x=alt.X("moon_distances:Q", title="Distance from Earth (1 = distance to the Moon)"),
            y=alt.Y("velocity_km_s:Q", title="Speed (km/s)"),
            color=orbit_color.legend(orient="top"),
            tooltip=[
                alt.Tooltip("name:N", title="Name"),
                alt.Tooltip("time:T", title="Closest at", format="%d %b %Y %H:%M"),
                alt.Tooltip("distance_km:Q", title="Distance (km)", format=",.0f"),
                alt.Tooltip("velocity_km_s:Q", title="Speed (km/s)"),
                alt.Tooltip("orbit:N", title="Orbit type"),
            ],
        )
        st.altair_chart(scatter.properties(height=360))

    with right.container(border=True):
        st.subheader("What types are they?")
        st.caption("Apollo and Aten orbits cross Earth's path. Amor orbits only come near it.")
        counts = df["orbit"].value_counts().rename_axis("orbit").reset_index(name="flybys")
        base = alt.Chart(counts).encode(
            x=alt.X("orbit:N", title=None, sort=orbits, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("flybys:Q", title="Flybys", axis=alt.Axis(tickMinStep=1, format="d")),
            tooltip=[alt.Tooltip("orbit:N", title="Orbit type"), alt.Tooltip("flybys:Q", title="Flybys")],
        )
        bars = base.mark_bar(size=48, cornerRadiusEnd=4).encode(color=orbit_color.legend(None))
        labels = base.mark_text(dy=-10, color="#E8ECF8", fontSize=14).encode(text="flybys:Q")
        st.altair_chart((bars + labels).properties(height=360))

    left, right = st.columns(2)

    with left.container(border=True):
        st.subheader("When did they pass?")
        st.caption("Flybys per week, by the Monday it starts. The first and last weeks may be incomplete.")
        week_start = df["time"].dt.to_period("W").dt.start_time
        weekly = df.groupby(week_start).size().rename_axis("week").reset_index(name="flybys")
        weekly["label"] = weekly["week"].dt.strftime("%d %b")
        chart = alt.Chart(weekly).mark_bar(color=MAIN_COLOR, cornerRadiusEnd=4).encode(
            x=alt.X("label:N", title=None, sort=None, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("flybys:Q", title="Flybys", axis=alt.Axis(tickMinStep=1, format="d")),
            tooltip=[alt.Tooltip("label:N", title="Week of"), alt.Tooltip("flybys:Q", title="Flybys")],
        )
        st.altair_chart(chart.properties(height=340))

    with right.container(border=True):
        st.subheader("Which came closest?")
        st.caption("The 10 closest flybys. 1 = the distance to the Moon, so 0.5 is halfway there.")
        top10 = df.nsmallest(10, "distance_km")
        base = alt.Chart(top10).encode(
            x=alt.X("moon_distances:Q", title="Distance from Earth (1 = distance to the Moon)"),
            y=alt.Y("name:N", title=None, sort=None),
            tooltip=[
                alt.Tooltip("name:N", title="Name"),
                alt.Tooltip("time:T", title="Closest at", format="%d %b %Y %H:%M"),
                alt.Tooltip("distance_km:Q", title="Distance (km)", format=",.0f"),
            ],
        )
        bars = base.mark_bar(color=MAIN_COLOR, cornerRadiusEnd=4)
        labels = base.mark_text(align="left", dx=6, color="#E8ECF8").encode(
            text=alt.Text("moon_distances:Q", format=".2f"))
        st.altair_chart((bars + labels).properties(height=340))


# ---- The page: one tab for each job ------------------------------------------------

st.title("Data Science")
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
