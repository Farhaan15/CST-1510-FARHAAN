<div align="center">

# CST1510 Data App

**A web app with two dashboards, one about asteroids passing Earth and one about security flaws in space software, made for anyone curious about space or cybersecurity.**

[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io/)

[Demo Video](https://link-to-video) (attached with the submission)

<img src="docs/screenshot-dashboard.png" alt="Dashboard screenshot" width="800">

</div>

---

## About

Data about asteroids and software security is free online, but it comes as long lists that are hard to read. This app turns that data into charts and simple numbers, so it is easier to see what is going on. The asteroid data comes from NASA JPL, and the security data comes from the National Vulnerability Database (NVD).

The app has two parts:

- **Data Science:** the 500 most recent asteroids that passed within 7.5 million km of Earth when the data was downloaded. It shows how close they came, how fast they were going and which ones NASA lists as potentially hazardous.
- **Cybersecurity:** 168 security flaws found in software used for space missions. It shows how serious they are, when they were published and which software has the most. A flaw is a weakness that someone found, not an attack.

## Features

- **Login** – users can register and log in, and passwords are hashed with bcrypt
- **SQLite database** – users can add, edit, delete and search the data
- **Dashboard tab** – filters, main numbers and four charts for each part
- **Data tab** – the full table, which can be searched and sorted
- **Ask AI tab** – ask questions about the data using an AI model on Groq
- **Real data** – downloaded from the NASA JPL and NVD APIs

## Tech Stack

| Area | Tools |
|---|---|
| Language | Python 3.12 |
| Web app | Streamlit |
| Charts | Altair (installed with Streamlit) |
| Database | SQLite |
| Security | bcrypt, Streamlit secrets |
| Data | pandas, requests |
| AI | Groq API, used through the `openai` library |
| Testing | pytest |

## Getting Started

**Prerequisites:** Python 3.12+ and Git.

```bash
git clone https://github.com/Farhaan15/CST-1510-FARHAAN.git
cd "CST-1510-FARHAAN/Week 12 - Intelligence and Deployment/DEMO/project"
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python fetch_data.py               # download the newest data (takes about 2 minutes)
python load_data.py                # load it into the database
streamlit run main.py
```

The data is already saved in the `DATA` folder, so you can skip `fetch_data.py` and `load_data.py` if you just want to try the app. The database is created the first time you open it.

### Configuration

The API key is stored in `.streamlit/secrets.toml`. **Never commit this file.**

Copy `.streamlit/secrets.toml.example`, name the copy `secrets.toml`, and put your own key in it. You can get a key from [console.groq.com](https://console.groq.com).

```toml
AI_API_KEY = "your-key-here"
```

Only the Ask AI tab needs a key. Everything else works without one.

## Usage

1. **Register** a new account and **log in**.
2. Choose **Data Science** or **Cybersecurity** from the menu on the left.
3. Open the **Dashboard** tab to see the charts and change the filters.
4. Open the **Data** tab to search and sort the full table.
5. Open the **Manage** tab to add, edit or delete rows.
6. Open the **Ask AI** tab to ask questions about the data.

<img src="docs/screenshot-login.png" alt="Login page" width="400"> <img src="docs/screenshot-chat.png" alt="Ask AI tab" width="400">

## Project Structure

```text
project/
├── main.py                  # Home page: register and log in
├── pages/
│   ├── 1_Data_Science.py    # Asteroid dashboard
│   └── 2_Cybersecurity.py   # Security flaws dashboard
├── app_model/
│   ├── db.py                # Connects to the database
│   ├── schema.py            # Creates the users table
│   ├── users.py             # Register, login and password hashing
│   ├── records.py           # Read, search, add, edit and delete rows
│   ├── tabs.py              # Data, Manage and Ask AI tabs, used by both pages
│   ├── session.py           # Remembers who is logged in
│   └── ai.py                # Sends questions to the AI
├── DATA/
│   ├── raw.csv              # Asteroid data
│   └── cybersecurity.csv    # Security flaws data
├── docs/                    # Screenshots for this README
├── tests/
│   └── test_project.py      # Tests, run with: python -m pytest
├── fetch_data.py            # Downloads both data sets
├── load_data.py             # Loads both CSV files into the database
├── .streamlit/
│   ├── config.toml          # Colours for the app
│   └── secrets.toml         # API key (not committed)
├── requirements.txt
├── .gitignore
└── README.md
```

## Security

- Passwords are hashed and salted with **bcrypt**, so the real password is never saved.
- Anything a user types goes into the SQL through `?` placeholders, which stops SQL injection. Column names are checked against the real list of columns first.
- The API key is kept in `.streamlit/secrets.toml`, which is listed in `.gitignore`. The database file is also listed there because it holds the user accounts.
- The dashboard pages check `st.session_state`. If nobody is logged in, the page stops and asks the user to log in first.

## Deployment

The app is deployed on **Streamlit Community Cloud**: [open the live app](https://cst-1510-farhaan-ai-cybersec-dashboard.streamlit.app). To deploy your own copy:

1. Push the repository to GitHub.
2. Create a new app at [share.streamlit.io](https://share.streamlit.io). Choose the `deploy` branch and select `main.py`.
3. Paste the contents of `secrets.toml` under *Advanced settings → Secrets*.

The `deploy` branch only has this project folder in it. It is needed because Streamlit could not install the libraries from a folder with spaces in its name.

On the live app, new accounts and changes to the data can be lost when the app restarts.

## Author

**Farhaan Ahmed** · M01144855 · [GitHub](https://github.com/Farhaan15)
Built for **CST1510**, Middlesex University.

## Acknowledgements

- **Data:** [NASA JPL Close Approach Data](https://ssd-api.jpl.nasa.gov/doc/cad.html), [NASA JPL Small-Body Database](https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html) and the [National Vulnerability Database](https://nvd.nist.gov/). This product uses the NVD API but is not endorsed or certified by the NVD.
- **Libraries:** [requests](https://docs.python-requests.org/en/latest/index.html),  [Streamlit](https://docs.streamlit.io/), [bcrypt](https://pypi.org/project/bcrypt/), [pandas](https://pandas.pydata.org/), [Altair](https://altair-viz.github.io/), [openai](https://pypi.org/project/openai/)
- **Generative AI:** - Used for debugging and structuring parts of the report (not copy-pasting any content), 
                     - Using it as a tester to look for errors or bugs when a visitor opens the site.
                     - To gain solutions for problems regarding layout and adding AI agents.
