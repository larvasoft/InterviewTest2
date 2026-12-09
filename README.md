# Test2 FastAPI setup

This project has two small FastAPI applications:

- `frontend/` serves the home page on `127.0.0.1:7000`.
- `backend/` serves the API under `/api/` on `127.0.0.1:7001`.
- The backend loads `DATABASE_URL` from `backend/app/.env`, connects to MongoDB database `db` at startup, and reports the connection in `/api/health`.
- `nginx.conf` and `test2.conf` contain the Nginx reverse-proxy site configuration. The deploy script installs `test2.conf` as `/etc/nginx/sites-available/test2.conf` and enables it with a symlink in `sites-enabled`.

## Deploy on Ubuntu or Debian

The Nginx configuration and deploy script default to `dripcapital.divyastrasolutions.com`. Point that domain's DNS record at the server and allow inbound ports 80 and 443. Run the script in an interactive terminal:

```bash
sudo bash scripts/deploy.sh
```

The script resolves the project directory from its own location, validates that the required app files exist, and shows the resolved absolute path before deployment. Set `PROJECT_DIR` to override it if needed; use the real path with no braces or whitespace. It prompts for the domain and Certbot email, then asks you to confirm before deployment. It selects the service account from the invoking `sudo` user, then the project owner, with `www-data` as a fallback; set `APP_USER` to override it. The script installs Nginx, Certbot, and Python venv support if needed; creates `.venv`; installs `requirements.txt`; enables separate frontend and backend systemd services at boot; installs the Nginx site; and asks Certbot to issue and install the HTTPS certificate. Press Enter to accept the configured domain and email defaults, or set `DOMAIN` and `LE_EMAIL` to use different prompt defaults.

For local development, install the requirements in a virtual environment and run each service from its own directory:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

```bash
cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 7001
```

In a second terminal:

```bash
cd frontend && ../.venv/bin/uvicorn app.main:app --reload --port 7000
```
