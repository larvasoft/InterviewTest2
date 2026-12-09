# Implementation Plan: Simple Wallet

## Overview

Build a small wallet application with a browser UI, a FastAPI API, and PostgreSQL persistence. Keep the frontend on port 7000 and the API on port 7001.

## Architecture decisions

- Store money as integer cents to avoid floating-point arithmetic.
- Use SQLAlchemy with the PostgreSQL URL from `backend/app/.env`.
- Lock each account row while changing its balance and write the transaction in the same database transaction. Add a database check constraint as a final guard against negative balances.
- Use an isolated in-memory SQLite database for API tests so test cases never change the configured PostgreSQL database.
- Serve the plain frontend from its FastAPI service and call the backend API on port 7001 during local development. Nginx continues to expose both through one origin in deployment.

## Tasks and acceptance criteria

1. **Database foundation**
   - Add PostgreSQL driver and ORM dependencies.
   - Define account and transaction tables with nonnegative balance constraints.
   - Connect using `DATABASE_URL` without logging its value.

2. **Wallet API**
   - Add credit, debit, balance, and transaction-history endpoints.
   - Reject invalid amounts and overdrafts.
   - Persist each balance change and history row atomically.

3. **Frontend**
   - Build account selection, credit/debit forms, current balance, API status, and transaction history.
   - Show loading, empty, and error states.

4. **Tests and run**
   - Test credit, debit, balance/history, input validation, and insufficient-funds behavior against an isolated database.
   - Start frontend and API, demonstrate a credit and debit, capture screenshots, and leave the app running.

## Verification checklist

- `pytest` passes.
- PostgreSQL connection and schema startup succeed.
- The UI can credit and debit an account and show the resulting history.
- An overdraft is rejected and the balance remains nonnegative.
- Frontend and backend remain available on ports 7000 and 7001.
