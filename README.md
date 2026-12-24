# CST1510 Data App

A small web app that shows real asteroids that flew past Earth, charts them, and lets a logged-in user ask an AI questions about them.
Made for CST1510.

**Data:** asteroid flybys from two NASA JPL APIs, https://ssd-api.jpl.nasa.gov/cad.api and https://ssd-api.jpl.nasa.gov/sbdb_query.api

## Run it

```
python -m pip install -r requirements.txt
python fetch_data.py        # get the newest data from NASA
python load_data.py         # put it in the database
streamlit run main.py       # start the app
```

To use the Ask AI page, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your key in it
(never upload that file). Run the tests with `python -m pytest`.

## What is in it

| File | Job |
|---|---|
| `fetch_data.py` | gets the data from NASA and saves `DATA/raw.csv` |
| `load_data.py` | copies the CSV into the database |
| `main.py`, `pages/` | the Streamlit app: login, Data, Dashboard, Manage, Ask AI |
| `app_model/db.py` | connects to the database |
| `app_model/schema.py` | creates the users table |
| `app_model/users.py` | password hashing, register, login, user SQL |
| `app_model/records.py` | load, read, search, add, edit and delete the data |
| `app_model/session.py` | remembers who is logged in |
| `app_model/ai.py` | asks the AI about the data |
| `tests/` | automatic checks |
