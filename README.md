# PPC Ltd.

![PPC Ltd. logo](images/logo.png)

This is a Streamlit analytics dashboard for Pharmacy and Personal Care (PPC), which sources available BoschCard transaction data. It helps participating pharmacies explore aggregated student purchasing patterns and plan promotions and operating capacity.

## Features

- **Student Spending:** Explore student visits and spending over time, including age and gender breakdowns.
- **Promotions & Pricing:** Compare sales across discount brackets and date ranges.
- **Capacity Trends:** Explore demand by time period alongside calendar events.
- **Accounts and settings:** Sign in with an email address or username to access the dashboard and manage account settings. Managers can also create and edit user profiles.
- **Pharmacy-scoped data:** Dashboard data is scoped according to the signed-in user's role and pharmacy assignment.

## Requirements

- Python 3.11 or newer
- Access to the project's Supabase instance and required tables, views, and database functions

Python dependencies are pinned in [`requirements.txt`](requirements.txt).

## Getting started

From the project directory, create and activate a virtual environment, then install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

This submission uses a Supabase project containing provided synthetic data only. There is no personal information. The submission includes `.streamlit/secrets.toml`, which contains the project's public Supabase URL and Supabase publishable key and facilitates the connection with the Supabase project.

After extracting the submission, confirm that `.streamlit/secrets.toml` is present before starting the app. No additional Supabase configuration is required.

Start the app:

```powershell
streamlit run app.py
```

Streamlit will print a local URL to open in your browser.

## Assessment access

The application requires authentication before the dashboard can be viewed. Four seeded assessor accounts are supplied with the submission. These accounts cover the general user experience of four different roles:

- **Superusers:** admin-level access, can view all data per organisation and add/edit manager or user accounts.
- **Managers:** (w/ franchise): managers tied to a franchise, which can view relevant franchise data, as well as add/manage users for their branch of the franchise
- **Managers:** managers tied to an individual organisation, which can view relevant branch data, as well as add/manage users for their organisation
- **Users:** user assigned to an organisation with limited capabilities, only capable of viewing data of their organisation.

These are synthetic assessment credentials and are included in this repository for assessors:

| Account | Email | Password |
| --- | --- | --- |
| Superuser | `admin@example.com` | `Password1!` |
| Manager with franchise | `franchisemanager@gmail.com` | `Password1!` |
| Manager without a franchise | `manager@gmail.com` | `Password1!` |
| Regular user | `exampleuser@gmail.com` | `Password1!` |

These credentials are for synthetic data only. Do not use real or reused passwords.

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

**Kyle Titus (2507492)** - Lead Developer

**Rachel Parsons (23732059)** - ITBA + QA

**Jade van Reenen (27415465)** - Project Manager
