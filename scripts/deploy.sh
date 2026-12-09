#!/usr/bin/env bash
set -Eeuo pipefail

script_path="$(readlink -f -- "${BASH_SOURCE[0]}")"
script_dir="$(cd -- "$(dirname -- "${script_path}")" && pwd -P)"
default_project_dir="$(cd -- "${script_dir}/.." && pwd -P)"
requested_project_dir="${PROJECT_DIR:-${default_project_dir}}"
if [[ "${requested_project_dir}" == *'{'* || "${requested_project_dir}" == *'}'* ]]; then
    echo "PROJECT_DIR contains an unresolved placeholder: ${requested_project_dir}" >&2
    echo "Unset PROJECT_DIR or set it to the real absolute project path." >&2
    exit 1
fi
if [[ ! -d "${requested_project_dir}" ]]; then
    echo "Project directory does not exist: ${requested_project_dir}" >&2
    exit 1
fi
project_dir="$(cd -- "${requested_project_dir}" && pwd -P)"
if [[ "${project_dir}" =~ [[:space:]] ]]; then
    echo "Project path must not contain whitespace for the generated systemd units: ${project_dir}" >&2
    exit 1
fi
domain="${DOMAIN:-dripcapital.divyastrasolutions.com}"
email="${LE_EMAIL:-amitengineer.patel@gmail.com}"
app_user="${APP_USER:-}"

for required_file in \
    "${project_dir}/requirements.txt" \
    "${project_dir}/backend/app/main.py" \
    "${project_dir}/frontend/app/main.py" \
    "${project_dir}/test2.conf"; do
    if [[ ! -f "${required_file}" ]]; then
        echo "Project directory is invalid or incomplete: ${project_dir}" >&2
        echo "Missing required file: ${required_file}" >&2
        exit 1
    fi
done

if [[ ! -t 0 ]]; then
    echo "Run this script from an interactive terminal." >&2
    exit 1
fi

if [[ "${EUID}" -ne 0 ]]; then
    echo "Run as root, for example: sudo bash $0" >&2
    exit 1
fi

is_valid_service_user() {
    local candidate="$1"
    [[ "${candidate}" =~ ^[a-z_][a-z0-9_-]*[$]?$ ]] &&
        [[ "${candidate}" != "root" ]] && id "${candidate}" >/dev/null 2>&1
}

if [[ -z "${app_user}" ]]; then
    if is_valid_service_user "${SUDO_USER:-}"; then
        app_user="${SUDO_USER}"
    else
        project_owner="$(stat -c '%U' "${project_dir}" 2>/dev/null || true)"
        if is_valid_service_user "${project_owner}"; then
            app_user="${project_owner}"
        elif is_valid_service_user "www-data"; then
            app_user="www-data"
        else
            echo "Could not find a valid non-root service account. Set APP_USER and rerun." >&2
            exit 1
        fi
    fi
fi

if ! is_valid_service_user "${app_user}"; then
    echo "APP_USER must name an existing non-root Linux account." >&2
    exit 1
fi

while true; do
    read -r -p "Domain [${domain}]: " input_domain || exit 1
    domain="${input_domain:-${domain}}"
    if [[ "${domain}" =~ ^[A-Za-z0-9.-]+$ ]]; then
        break
    fi
    echo "Enter a valid DNS name." >&2
done

while true; do
    read -r -p "Certbot email [${email}]: " input_email || exit 1
    email="${input_email:-${email}}"
    if [[ "${email}" =~ ^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$ ]]; then
        break
    fi
    echo "Enter a valid email address." >&2
done

printf '\nDeployment settings:\n  Project directory: %s\n  Domain: %s\n  Certbot email: %s\n  Service account: %s\n' \
    "${project_dir}" "${domain}" "${email}" "${app_user}"
read -r -p "Proceed with deployment? [Y/n]: " confirmation || exit 1
case "${confirmation,,}" in
    n|no)
        echo "Deployment cancelled."
        exit 0
        ;;
    ""|y|yes)
        ;;
    *)
        echo "Enter y or n." >&2
        exit 1
        ;;
esac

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
ExecStart=${project_dir}/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7001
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
ExecStart=${project_dir}/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7000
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
