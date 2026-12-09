#!/usr/bin/env bash
set -Eeuo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
domain="${DOMAIN:-dripcapital.divyastrasolutions.com}"
email="${LE_EMAIL:-}"
app_user="${APP_USER:-${SUDO_USER:-}}"

if [[ "${EUID}" -ne 0 ]]; then
    echo "Run as root, for example: sudo env LE_EMAIL=you@example.com bash $0" >&2
    exit 1
fi

if [[ ! "${domain}" =~ ^[A-Za-z0-9.-]+$ ]]; then
    echo "DOMAIN must be a valid DNS name." >&2
    exit 1
fi

if [[ -z "${email}" || ! "${email}" =~ ^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$ ]]; then
    echo "Set LE_EMAIL to the email address Certbot should use." >&2
    exit 1
fi

if [[ -z "${app_user}" ]] || ! id "${app_user}" >/dev/null 2>&1; then
    echo "Set APP_USER to an existing non-root account (or run via sudo)." >&2
    exit 1
fi

if [[ "${app_user}" == "root" ]]; then
    echo "APP_USER must be a non-root account." >&2
    exit 1
fi

if ! command -v apt-get >/dev/null 2>&1; then
    echo "This deployment script currently supports Debian and Ubuntu (apt-get)." >&2
    exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y nginx certbot python3-certbot-nginx python3-venv

python3 -m venv "${project_dir}/.venv"
"${project_dir}/.venv/bin/python" -m pip install --disable-pip-version-check -r "${project_dir}/requirements.txt"

cat > /etc/systemd/system/test2-backend.service <<EOF
[Unit]
Description=Test2 FastAPI backend
After=network.target

[Service]
Type=simple
User=${app_user}
WorkingDirectory=${project_dir}/backend
EnvironmentFile=${project_dir}/backend/app/.env
Environment=PYTHONUNBUFFERED=1
ExecStart=${project_dir}/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 9001
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

cat > /etc/systemd/system/test2-frontend.service <<EOF
[Unit]
Description=Test2 FastAPI frontend
After=network.target test2-backend.service

[Service]
Type=simple
User=${app_user}
WorkingDirectory=${project_dir}/frontend
Environment=PYTHONUNBUFFERED=1
ExecStart=${project_dir}/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

install -d -m 0755 /etc/nginx/sites-available /etc/nginx/sites-enabled
sed -E "s/^[[:space:]]*server_name [^;]+;/    server_name ${domain};/" \
    "${project_dir}/test2.conf" > /etc/nginx/sites-available/test2.conf
ln -sfn /etc/nginx/sites-available/test2.conf /etc/nginx/sites-enabled/test2.conf

systemctl daemon-reload
systemctl enable --now test2-backend.service test2-frontend.service
nginx -t
systemctl enable --now nginx
systemctl reload nginx

certbot --nginx --non-interactive --agree-tos --email "${email}" \
    --domains "${domain}" --redirect

echo "Deployment complete. HTTPS is configured for ${domain}."
