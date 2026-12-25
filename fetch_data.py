"""
fetch_data.py - get the data for both domains and save it as CSV files.

  Data Science:   asteroid flybys from NASA            -> DATA/raw.csv
  Cybersecurity:  security flaws in space software     -> DATA/cybersecurity.csv

Run it:  python fetch_data.py     
"""

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

# ---- Settings: asteroids -------------------------------------------------------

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

# ---- Settings: cybersecurity ----------------------------------------------------

FLAW_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"    # the National Vulnerability Database

SPACE_SOFTWARE = {                # what to search for -> the software it belongs to
    "NASA CryptoLib": "CryptoLib",
    "CryptoLib CCSDS": "CryptoLib",
    "NASA cFS": "Core Flight System",
    "NASA Core Flight System": "Core Flight System",
    "Yamcs": "Yamcs",
    "OpenC3": "OpenC3 COSMOS",
    "AIT-Core": "AIT-Core",
    "AMMOS Instrument Toolkit": "AIT-Core",
    "NASA Fprime": "F Prime",
    "F Prime spaceflight": "F Prime",
    "NASA F Prime": "F Prime",
    "openmct": "Open MCT",
    "CFITSIO": "CFITSIO",
    "libcsp": "libCSP",
    "NASA Trick": "Trick",
    "ION-DTN": "ION-DTN",
}
NOT_SPACE = "GIMP"                # an image editor that shows up in the CFITSIO search
WAIT_SECONDS = 6                  # the site only allows a few searches every 30 seconds

FLAW_FILE = Path(__file__).parent / "DATA" / "cybersecurity.csv"

# ---- Functions for both ---------------------------------------------------------


def get_data(url, params):
    """Ask the API for data. Returns the JSON reply, or None if something went wrong."""
    try:
        response = requests.get(url, params=params, timeout=60)
        response.raise_for_status()          # turns 404, 500 ... into an error
        return response.json()
    except requests.RequestException as error:
        print("Could not get the data:", error)
        return None


def save_data(df, path):
    """Save the table as a CSV file."""
    path.parent.mkdir(exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Saved {len(df)} rows to {path}")


# ---- Asteroid functions ---------------------------------------------------------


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


def fetch_asteroids():
    """Download, tidy and save the asteroid flybys."""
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


# ---- Cybersecurity functions ----------------------------------------------------


def get_flaws():
    """Search for each piece of space software. Returns a table, or None if a search failed."""
    rows = []
    for words, software in SPACE_SOFTWARE.items():
        print("Searching for", words)
        data = get_data(FLAW_URL, {"keywordSearch": words})
        if data is None:
            return None
        for item in data["vulnerabilities"]:
            flaw = item["cve"]
            scores = flaw["metrics"].get("cvssMetricV31") or flaw["metrics"].get("cvssMetricV30")
            if not scores:                   # nobody has scored this flaw yet, so skip it
                continue
            rows.append({
                "date": flaw["published"][:10],
                "cve_id": flaw["id"],
                "software": software,
                "severity": scores[0]["cvssData"]["baseSeverity"].title(),      # "HIGH" -> "High"
                "score": scores[0]["cvssData"]["baseScore"],
                "description": " ".join(flaw["descriptions"][0]["value"].split()),
            })
        time.sleep(WAIT_SECONDS)
    return pd.DataFrame(rows)


def tidy_flaws(df):
    """Remove repeats and lookalikes, and add the critical column."""
    df = df.drop_duplicates("cve_id")                      # some flaws match two searches
    df = df[~df["description"].str.contains(NOT_SPACE)]
    df = df[df["score"] > 0]
    df["critical"] = (df["severity"] == "Critical").astype(int)
    df = df.sort_values(["date", "cve_id"], ascending=False)
    return df[["date", "cve_id", "software", "severity", "score", "critical", "description"]]


def fetch_flaws():
    """Download, tidy and save the security flaws."""
    flaws = get_flaws()
    if flaws is not None:
        save_data(tidy_flaws(flaws), FLAW_FILE)


if __name__ == "__main__":
    fetch_asteroids()
    fetch_flaws()
