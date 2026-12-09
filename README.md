# Simple Wallet

A small full-stack wallet demo with a FastAPI frontend, a FastAPI JSON API, and PostgreSQL persistence.

- Frontend: `http://127.0.0.1:7000`
- API: `http://127.0.0.1:7001`
- PostgreSQL connection: `DATABASE_URL` in `backend/app/.env`

The API creates `wallet_accounts` and `wallet_transactions` tables on startup. It stores amounts as integer cents, locks an account row during each operation, and enforces a nonnegative balance constraint in PostgreSQL. Transaction history returns the latest 100 entries.

## Wallet API

- `GET /api/accounts/{account_id}/balance`
- `POST /api/accounts/{account_id}/credit` with `{"amount":"25.00","description":"Pay-in"}`
- `POST /api/accounts/{account_id}/debit` with `{"amount":"5.00","description":"Purchase"}`
- `GET /api/accounts/{account_id}/transactions`
- `GET /api/health`

An overdraft returns HTTP 409 and does not create a transaction.

## Run locally

From the project root, install the runtime and test dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
```

Start the API in one terminal:

```bash
cd backend && ../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7001
```

Start the frontend in a second terminal:

```bash
cd frontend && ../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7000
```

Open `http://127.0.0.1:7000`. The default account ID is `demo`; account IDs are created when first credited.

## Tests

Tests use a separate in-memory SQLite database and do not write to the configured PostgreSQL database:

```bash
pytest
```

## Ubuntu deployment

Run `sudo bash scripts/deploy.sh` from the project checkout. The script installs dependencies, creates the venv, writes systemd services for both ports, configures Nginx, and obtains the TLS certificate for the configured domain.
