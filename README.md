# Test2 FastAPI setup

This project has two small FastAPI applications:

- `frontend/` serves the home page on `127.0.0.1:8000`.
- `backend/` serves the API under `/api/` on `127.0.0.1:9001`.
- The backend loads `DATABASE_URL` from `backend/app/.env`, connects to MongoDB database `db` at startup, and reports the connection in `/api/health`.
- `nginx.conf` and `test2.conf` contain the Nginx reverse-proxy site configuration. The deploy script installs `test2.conf` as `/etc/nginx/sites-available/test2.conf` and enables it with a symlink in `sites-enabled`.

## Deploy on Ubuntu or Debian

The Nginx configuration and deploy script are set to `dripcapital.divyastrasolutions.com`. Point that domain's DNS record at the server and allow inbound ports 80 and 443. Then provide the email Certbot should use:

```bash
sudo env LE_EMAIL=you@example.com bash scripts/deploy.sh
```

The script installs Nginx, Certbot, and Python venv support if needed; creates `.venv`; installs `requirements.txt`; enables separate frontend and backend systemd services at boot; installs the Nginx site; and asks Certbot to issue and install the HTTPS certificate. Set `DOMAIN` to override the configured domain. When run with `sudo`, the services use the invoking account. You can set `APP_USER` explicitly if needed.

For local development, install the requirements in a virtual environment and run each service from its own directory:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

```bash
cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 9001
```

In a second terminal:

```bash
cd frontend && ../.venv/bin/uvicorn app.main:app --reload --port 8000
```
