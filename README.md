# TimeTrack

A web app for companies that run several retail stores. Staff clock in and out, stores track inventory and submit end-of-day reports, and owners see every location in one place. The app's screens use the product name Pramaan.

## Features

- **Separate data per company:** every request is limited to the company in the login token
- **Time clock:** employees clock in and out, with optional face recognition
- **Store hours:** logins open 30 minutes before a store opens and end 45 minutes after it closes, including stores that close after midnight
- **Inventory:** stock per store, with saved snapshots over time
- **End-of-day reports:** cash and card totals for each store
- **Roles:** super admin, admin, manager and store logins
- **Subscriptions:** plans and billing through Stripe

## Built with

- **Backend:** Python 3.11, Flask, SQLAlchemy
- **Database:** PostgreSQL, or SQLite for local use
- **Frontend:** HTML, JavaScript, Tailwind CSS, face-api.js
- **Security:** JWT logins, bcrypt password hashing, rate limiting
- **Hosting setup:** Vercel

## How it is organized

| Folder | What is in it |
|---|---|
| `backend/routes` | API endpoints, one file per feature |
| `backend/models.py` | 10 database tables and their queries |
| `backend/services` | Face matching |
| `backend/utils` | Store hours, time zones, storage limits |
| `backend/migrations` | Database schema changes |
| `frontend` | Pages, styles and scripts |
| `tests` | Automated tests |

## Run it locally

You need Python 3.11.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the main folder:

```
SECRET_KEY=any-long-random-text
FLASK_ENV=development
```

Start the app and open http://localhost:5000:

```bash
flask --app backend.app run
```

It uses a local SQLite file unless you set `DATABASE_URL`. Creating a company account goes through Stripe, so sign-up also needs `STRIPE_SECRET_KEY`, the `STRIPE_PRICE_ID_*` values and a webhook secret from a Stripe test account.

## Try it without signing up

Add `DEMO_PASSWORD` to `.env` (8 or more characters, with an uppercase letter, a lowercase letter, a number and a symbol) and restart. The app creates a demo company with made-up staff. Log in as `demoadmin` or `demostore` with that password.

## Run the tests

```bash
pip install pytest
python -m pytest tests
```
