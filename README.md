# PPC Ltd.

![PPC Ltd. logo](images/logo.png)

This is a Streamlit analytics dashboard for Pharmacy and Personal Care (PPC), which sources available BoschCard transaction data. It helps participating pharmacies explore aggregated student purchasing patterns and plan promotions and operating capacity.

## Features

- **Student Spending:** Explore student visits and spending over time, including age and gender breakdowns.
- **Promotions & Pricing:** Compare sales across discount brackets and date ranges.
- **Capacity Trends:** Explore demand by time period alongside calendar events.
- **Accounts and settings:** Sign in to access the dashboard and manage account settings. Managers can also create and edit user profiles.
- **Pharmacy-scoped data:** Dashboard data is scoped according to the signed-in user's role and pharmacy assignment.

## Requirements

- Python
- Access to the project's Supabase instance and required tables, views, and database functions

Python dependencies are pinned in [`requirements.txt`](requirements.txt).

## Getting started

From the project directory, create and activate a virtual environment, then install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

This submission uses a Supabase project containing provided synthetic data only. There is no personal information. The configuration contains the project's public Supabase URL and Supabase publishable key, facilitating the connection with the Supabase project.

Start the app:

```powershell
streamlit run app.py
```

Streamlit will print a local URL to open in your browser.

## Project layout

| Path | Purpose |
| --- | --- |
| `app.py` | Streamlit entry point and app-level account controls |
| `log_in.py` | Sign-in and sign-up page |
| `home.py` | Dashboard landing page |
| `pages/` | Student spending, promotions, capacity trends, and settings pages |
| `db.py` | Supabase access and data-fetching helpers |
| `ui.py` | Shared page setup, theme, and UI components |
| `assets/`, `images/` | Logos, backgrounds, and page imagery |

## Developers

Kyle Titus (2507492) Lead Developer

Rachel Parons (23732059) ITBA + QA

Jade van Reenen (27415465) Project Manager
