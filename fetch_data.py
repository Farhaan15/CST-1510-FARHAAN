"""
fetch_data.py - get asteroid flybys of Earth from NASA and save them as DATA/raw.csv.

Run it:  python fetch_data.py
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

# ---- Settings ------------------------------------------------------------------

FLYBY_URL = "https://ssd-api.jpl.nasa.gov/cad.api"             # when, how close, how fast
ASTEROID_URL = "https://ssd-api.jpl.nasa.gov/sbdb_query.api"   # orbit type and hazard flag

DAYS_BACK = 150                   # how far back to look
MAX_ROWS = 500                    # keep only the newest 500
KM_PER_AU = 149597870.7           # NASA gives distance in AU, we want km

RENAME = {                        # NASA's column name -> our column name
    "fullname": "name",
    "h": "mag",
    "class": "orbit_class",
}
KEEP = ["time", "name", "mag", "orbit_class", "distance_km", "velocity_km_s", "hazardous"]
MUST_HAVE = ["mag", "orbit_class"]     # drop any row that is empty in these columns

RAW_FILE = Path(__file__).parent / "DATA" / "raw.csv"

# ---- The functions ------------------------------------------------------------


def get_data(url, params):
    """Ask the API for data. Returns the JSON reply, or None if something went wrong."""
    try:
        response = requests.get(url, params=params, timeout=60)
        response.raise_for_status()          # turns 404, 500 ... into an error
        return response.json()
    except requests.RequestException as error:
        print("Could not get the data:", error)
        return None


def make_table(data):
    """NASA sends the column names in 'fields' and the rows in 'data'."""
    return pd.DataFrame(data["data"], columns=data["fields"])


def tidy_data(flybys, asteroids):
    """Join the two tables, then rename, convert and keep the columns we want."""
    # 'des' and 'pdes' are both the asteroid's ID, so we can match the tables on them
    df = flybys.merge(asteroids, left_on="des", right_on="pdes")
    df = df.rename(columns=RENAME)

    df["time"] = pd.to_datetime(df["cd"], format="%Y-%b-%d %H:%M").dt.strftime("%Y-%m-%d %H:%M")
    df["name"] = df["name"].str.strip().str.replace(r"^\((.*)\)$", r"\1", regex=True)   # "(2026 YO)" -> "2026 YO"
    df["mag"] = df["mag"].astype(float)
    df["distance_km"] = (df["dist"].astype(float) * KM_PER_AU).round().astype(int)
    df["velocity_km_s"] = df["v_rel"].astype(float).round(2)
    df["hazardous"] = (df["pha"] == "Y").astype(int)            # Y -> 1, anything else -> 0

    df = df.dropna(subset=MUST_HAVE)
    return df[KEEP].head(MAX_ROWS)


def save_data(df, path):
    """Save the table as a CSV file."""
    path.parent.mkdir(exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Saved {len(df)} rows to {path}")


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    flyby_params = {
        "date-min": (now - timedelta(days=DAYS_BACK)).strftime("%Y-%m-%d"),
        "date-max": now.strftime("%Y-%m-%dT%H:%M:%S"),
        "dist-max": "0.05",            # only flybys closer than 0.05 AU (about 7.5 million km)
        "sort": "-date",               # newest first
        "fullname": "true",
    }
    asteroid_params = {"fields": "pdes,class,pha", "sb-group": "neo", "sb-kind": "a"}

    flyby_data = get_data(FLYBY_URL, flyby_params)
    asteroid_data = get_data(ASTEROID_URL, asteroid_params)

    if flyby_data is not None and asteroid_data is not None:
        table = tidy_data(make_table(flyby_data), make_table(asteroid_data))
        print(table.head())
        save_data(table, RAW_FILE)
