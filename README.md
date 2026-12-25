# CST1510 Data App

A small web app with two dashboards: asteroids that flew past Earth (Data Science) and security flaws found in space software (Cybersecurity). A logged-in user can explore the charts, manage the data and ask an AI questions about it.
Made for CST1510.

**Data:**
- Data Science: asteroid flybys from two NASA JPL APIs, https://ssd-api.jpl.nasa.gov/cad.api and https://ssd-api.jpl.nasa.gov/sbdb_query.api
- Cybersecurity: security flaws from the National Vulnerability Database API, https://services.nvd.nist.gov/rest/json/cves/2.0

## Run it

```
python -m pip install -r requirements.txt
python fetch_data.py        # get the newest data for both dashboards (takes about 2 minutes)
python load_data.py         # put it in the database
streamlit run main.py       # start the app
```

To use the Ask AI tab, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your key in it
(never upload that file). Run the tests with `python -m pytest`.

## What is in it

| File | Job |
|---|---|
| `fetch_data.py` | gets the data and saves `DATA/raw.csv` (asteroids) and `DATA/cybersecurity.csv` |
| `load_data.py` | copies both CSV files into the database |
| `main.py` | the home page: register and log in |
| `pages/` | one page for each domain: Data Science and Cybersecurity |
| `app_model/db.py` | connects to the database |
| `app_model/schema.py` | creates the users table |
| `app_model/users.py` | password hashing, register, login, user SQL |
| `app_model/records.py` | load, read, search, add, edit and delete the data |
| `app_model/tabs.py` | the Data, Manage and Ask AI tabs, shared by both pages |
| `app_model/session.py` | remembers who is logged in |
| `app_model/ai.py` | asks the AI about the data |
| `tests/` | automatic checks |
